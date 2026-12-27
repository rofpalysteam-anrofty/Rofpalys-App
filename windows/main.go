// Rofpalys for Windows - a small launcher (Go, standard library only).
//
// What it does:
//  1. keeps the address of YOUR Rofpalys server (the phone that runs  rofpalys server 1 --tunnel)  in %APPDATA%\Rofpalys\config.json
//  2. serves the connect screen ("shell") on 127.0.0.1 and opens it in its own app window (Microsoft Edge / Chrome / Brave in --app mode, own profile)
//  3. the shell opens the Rofpalys Web page of the server in that same window, or shows "Sorry, the server is not connected." when the server is off
//
// The music, the library and the account stay on the phone. Nothing is installed on Windows except this exe and its settings folder.
//
// Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later
package main

import (
	"crypto/rand"
	"embed"
	"encoding/hex"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"io/fs"
	"net"
	"net/http"
	"net/url"
	"os"
	"os/exec"
	"os/signal"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"sync/atomic"
	"time"
)

//go:embed shell/*
var shellFiles embed.FS

// set by the build:  -ldflags "-X main.version=5.20.1"
var version = "dev"

var langs = map[string]bool{"en": true, "id": true, "zh": true, "de": true, "ja": true, "ru": true}

type config struct {
	Server  string   `json:"server"`
	Servers []string `json:"servers"` // two phones = two servers: the app uses the one that answers
	Lang    string   `json:"lang"`
	Custom  bool     `json:"custom"` // true: the person typed an address (it wins over the one built into the app)
}

// cleanServers: every address normalised, no duplicates, at most 4.
func cleanServers(in []string) []string {
	out := []string{}
	for _, s := range in {
		n := normalizeServer(s)
		dup := false
		for _, o := range out {
			if o == n {
				dup = true
			}
		}
		if n != "" && !dup && len(out) < 4 {
			out = append(out, n)
		}
	}
	return out
}

/* ------------------------------------------------------------------ the server address */

var hostRe = regexp.MustCompile(`^[A-Za-z0-9.\-]+$`)

// normalizeServer: "https://abc.trycloudflare.com/x?y" -> "https://abc.trycloudflare.com"; "" when it is not an http(s) address.
func normalizeServer(s string) string {
	s = strings.TrimSpace(s)
	if s == "" || len(s) > 300 || strings.ContainsAny(s, " \t\r\n") {
		return ""
	}
	if !strings.Contains(s, "://") {
		host := strings.Split(strings.Split(strings.Split(s, "/")[0], "?")[0], ":")[0]
		if isPrivateHost(host) {
			s = "http://" + s
		} else {
			s = "https://" + s
		}
	}
	u, err := url.Parse(s)
	if err != nil || (u.Scheme != "http" && u.Scheme != "https") || u.User != nil || u.Hostname() == "" {
		return ""
	}
	h := u.Hostname()
	if !(hostRe.MatchString(h) || strings.Contains(h, ":")) {
		return ""
	}
	if !strings.Contains(h, ".") && !strings.Contains(h, ":") && !strings.EqualFold(h, "localhost") {
		return ""
	}
	return u.Scheme + "://" + strings.ToLower(u.Host)
}

func isPrivateHost(h string) bool {
	h = strings.ToLower(h)
	if h == "localhost" || strings.HasSuffix(h, ".local") {
		return true
	}
	ip := net.ParseIP(h)
	if ip == nil {
		return false
	}
	if ip.IsLoopback() || ip.IsPrivate() || ip.IsLinkLocalUnicast() {
		return true
	}
	if v4 := ip.To4(); v4 != nil && v4[0] == 100 && v4[1] >= 64 && v4[1] <= 127 { // Tailscale / CGNAT
		return true
	}
	return false
}

/* ------------------------------------------------------------------ settings folder */

func configDir(override string) string {
	if override != "" {
		return override
	}
	base, err := os.UserConfigDir()
	if err != nil || base == "" {
		base = os.TempDir()
	}
	return filepath.Join(base, "Rofpalys")
}

func loadConfig(dir string) config {
	var c config
	if b, err := os.ReadFile(filepath.Join(dir, "config.json")); err == nil {
		_ = json.Unmarshal(b, &c)
	}
	c.Server = normalizeServer(c.Server)
	c.Servers = cleanServers(c.Servers)
	if !langs[c.Lang] {
		c.Lang = ""
	}
	return c
}

func saveConfig(dir string, c config) error {
	if err := os.MkdirAll(dir, 0o700); err != nil {
		return err
	}
	b, _ := json.MarshalIndent(c, "", "  ")
	tmp := filepath.Join(dir, "config.json.tmp")
	if err := os.WriteFile(tmp, b, 0o600); err != nil {
		return err
	}
	return os.Rename(tmp, filepath.Join(dir, "config.json"))
}

// serverFromFile: the zip that the server gives out holds rofpalys-server.txt (its own address) next to Rofpalys.exe.
func serverFromFile() string {
	exe, err := os.Executable()
	if err != nil {
		return ""
	}
	b, err := os.ReadFile(filepath.Join(filepath.Dir(exe), "rofpalys-server.txt"))
	if err != nil || len(b) > 2048 {
		return ""
	}
	for _, line := range strings.Split(string(b), "\n") {
		line = strings.TrimSpace(line)
		if line != "" && !strings.HasPrefix(line, "#") {
			return normalizeServer(line)
		}
	}
	return ""
}

/* ------------------------------------------------------------------ the local server (the shell) */

type local struct {
	dir   string
	token string
	port  int
	last  atomic.Int64 // unix seconds of the last request
}

func randomHex(n int) string {
	b := make([]byte, n)
	if _, err := rand.Read(b); err != nil {
		return strconv.FormatInt(time.Now().UnixNano(), 16)
	}
	return hex.EncodeToString(b)
}

func (l *local) hostOK(r *http.Request) bool {
	h, p, err := net.SplitHostPort(r.Host)
	if err != nil {
		return false
	}
	return (h == "127.0.0.1" || strings.EqualFold(h, "localhost")) && p == strconv.Itoa(l.port)
}

func (l *local) handler() http.Handler {
	sub, _ := fs.Sub(shellFiles, "shell")
	files := http.FileServer(http.FS(sub))
	mux := http.NewServeMux()
	mux.HandleFunc("/local/config", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "no-store")
		switch r.Method {
		case http.MethodGet:
			c := loadConfig(l.dir)
			w.Header().Set("Content-Type", "application/json")
			_ = json.NewEncoder(w).Encode(map[string]interface{}{"server": c.Server, "servers": c.Servers, "lang": c.Lang, "custom": c.Custom, "token": l.token, "version": version, "platform": "windows"})
		case http.MethodPost:
			// only the shell page of this very launch may change the address: it knows the token, and other websites cannot send this header (no CORS)
			if r.Header.Get("X-Rofpalys-Shell") != l.token || !strings.HasPrefix(r.Header.Get("Content-Type"), "application/json") {
				http.Error(w, "forbidden", http.StatusForbidden)
				return
			}
			var in config
			if err := json.NewDecoder(io.LimitReader(r.Body, 4096)).Decode(&in); err != nil {
				http.Error(w, "bad request", http.StatusBadRequest)
				return
			}
			c := loadConfig(l.dir)
			if in.Server != "" {
				s := normalizeServer(in.Server)
				if s == "" {
					http.Error(w, "that is not a server address", http.StatusBadRequest)
					return
				}
				c.Server = s
			}
			if in.Servers != nil {
				c.Servers = cleanServers(in.Servers)
			}
			if langs[in.Lang] {
				c.Lang = in.Lang
			}
			c.Custom = in.Custom
			if err := saveConfig(l.dir, c); err != nil {
				http.Error(w, "cannot save", http.StatusInternalServerError)
				return
			}
			w.Header().Set("Content-Type", "application/json")
			_, _ = w.Write([]byte(`{"ok":true}`))
		default:
			http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
		}
	})
	mux.HandleFunc("/local/ping", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"app":"rofpalys-windows","version":"` + version + `"}`))
	})
	mux.HandleFunc("/local/", func(w http.ResponseWriter, r *http.Request) { http.NotFound(w, r) })
	mux.Handle("/", files)
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		l.last.Store(time.Now().Unix())
		if !l.hostOK(r) { // DNS rebinding: a web page cannot make this server answer under another host name
			http.Error(w, "forbidden", http.StatusForbidden)
			return
		}
		h := w.Header()
		h.Set("X-Content-Type-Options", "nosniff")
		h.Set("Referrer-Policy", "no-referrer")
		h.Set("Cache-Control", "no-store")
		h.Set("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self' http: https:; form-action 'none'; frame-ancestors 'none'; base-uri 'none'")
		mux.ServeHTTP(w, r)
	})
}

/* ------------------------------------------------------------------ one launcher at a time */

func runFile(dir string) string { return filepath.Join(dir, "running.json") }

// alreadyRunning: another launcher answers on the port written in running.json -> its port, else 0
func alreadyRunning(dir string) int {
	b, err := os.ReadFile(runFile(dir))
	if err != nil {
		return 0
	}
	var o struct {
		Port int `json:"port"`
	}
	if json.Unmarshal(b, &o) != nil || o.Port < 1024 || o.Port > 65535 {
		return 0
	}
	cl := http.Client{Timeout: 1500 * time.Millisecond}
	resp, err := cl.Get("http://127.0.0.1:" + strconv.Itoa(o.Port) + "/local/ping")
	if err != nil {
		return 0
	}
	defer resp.Body.Close()
	var p struct {
		App string `json:"app"`
	}
	if json.NewDecoder(io.LimitReader(resp.Body, 512)).Decode(&p) != nil || p.App != "rofpalys-windows" {
		return 0
	}
	return o.Port
}

/* ------------------------------------------------------------------ main */

func main() {
	fl := flag.NewFlagSet("Rofpalys", flag.ContinueOnError)
	fl.SetOutput(io.Discard)
	server := fl.String("server", "", "server address (https://...)")
	cfgDir := fl.String("data", "", "settings folder")
	noWindow := fl.Bool("no-window", false, "only run the local server (for tests)")
	showVer := fl.Bool("version", false, "print the version")
	reset := fl.Bool("reset", false, "forget the saved server address")
	help := fl.Bool("help", false, "")
	browserPath := fl.String("browser", "", "path of the browser to use")
	args := os.Args[1:]
	for i, a := range args { // rofpalys://connect?u=https%3A%2F%2F...  (a link opened with the exe)
		if strings.HasPrefix(strings.ToLower(a), "rofpalys://") {
			if u, err := url.Parse(a); err == nil && u.Query().Get("u") != "" {
				args[i] = "--server=" + u.Query().Get("u")
			}
		}
	}
	if err := fl.Parse(args); err != nil || *help {
		fmt.Println("Rofpalys " + version + "\n  Rofpalys.exe                 open the app\n  --server https://ADDRESS      use this server (saved)\n  --reset                      forget the saved server\n  --browser PATH               use this Chrome / Edge / Brave\n  --data FOLDER                settings folder\n  --version")
		return
	}
	if *showVer {
		fmt.Println(version)
		return
	}
	dir := configDir(*cfgDir)
	if *reset {
		_ = os.Remove(filepath.Join(dir, "config.json"))
	}
	cfg := loadConfig(dir)
	changed := false
	if s := normalizeServer(*server); s != "" {
		cfg.Server, changed = s, true
	} else if cfg.Server == "" {
		if s := serverFromFile(); s != "" { // first start of the zip that the server personalised
			cfg.Server, changed = s, true
		}
	}
	if changed {
		_ = saveConfig(dir, cfg)
	}

	if p := alreadyRunning(dir); p != 0 && !*noWindow { // a second start only opens another window of the one that runs
		if _, err := openWindow("http://127.0.0.1:"+strconv.Itoa(p)+"/#again", dir, *browserPath); err != nil {
			showError("Rofpalys", err.Error())
		}
		return
	}

	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		showError("Rofpalys", "Cannot start the local screen: "+err.Error())
		os.Exit(1)
	}
	l := &local{dir: dir, token: randomHex(16), port: ln.Addr().(*net.TCPAddr).Port}
	l.last.Store(time.Now().Unix())
	srv := &http.Server{Handler: l.handler(), ReadHeaderTimeout: 10 * time.Second, ReadTimeout: 30 * time.Second, WriteTimeout: 30 * time.Second}
	go func() { _ = srv.Serve(ln) }()
	_ = os.MkdirAll(dir, 0o700)
	rf, _ := json.Marshal(map[string]int{"port": l.port})
	_ = os.WriteFile(runFile(dir), rf, 0o600)
	defer os.Remove(runFile(dir))

	base := "http://127.0.0.1:" + strconv.Itoa(l.port) + "/"
	if *noWindow {
		fmt.Println(base)
		sig := make(chan os.Signal, 1)
		signal.Notify(sig, os.Interrupt)
		<-sig
		return
	}
	started := time.Now()
	cmd, err := openWindow(base, dir, *browserPath)
	if err != nil {
		showError("Rofpalys", err.Error())
		return
	}
	if cmd != nil {
		_ = cmd.Wait()
		if time.Since(started) > 5*time.Second {
			return // the window was closed: done
		}
	}
	// no app window to wait for (the browser handed the page to a running one, or the default browser opened): stay for the shell until it is not used for 30 minutes
	for time.Now().Unix()-l.last.Load() < 30*60 {
		time.Sleep(5 * time.Second)
	}
}

// openWindow opens url in its own window. It returns the browser process when there is one to wait for.
func openWindow(target, dir, browser string) (*exec.Cmd, error) {
	exe := browser
	if exe == "" {
		exe = findBrowser()
	}
	if exe == "" {
		if err := openDefault(target); err != nil {
			return nil, fmt.Errorf("no Edge / Chrome / Brave was found to open Rofpalys.\nOpen this address yourself:\n%s", target)
		}
		return nil, nil
	}
	cmd := exec.Command(exe,
		"--app="+target,
		"--user-data-dir="+filepath.Join(dir, "profile"),
		"--no-first-run", "--no-default-browser-check",
		"--window-size=1180,780",
		"--autoplay-policy=no-user-gesture-required",
		"--disable-background-timer-throttling", "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows", // the music goes on when the window is minimised
		"--disable-features=Translate,msEdgeShopping,msWebOOUI,msEdgeSidebarV2",
	)
	if err := cmd.Start(); err != nil {
		return nil, fmt.Errorf("cannot start the browser: %v", err)
	}
	return cmd, nil
}
