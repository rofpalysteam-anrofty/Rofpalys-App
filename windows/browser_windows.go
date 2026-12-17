//go:build windows

package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"syscall"
	"unsafe"
)

// Chromium based browsers that can open a page as an app window (--app=...). Edge ships with Windows 10 / 11.
func findBrowser() string {
	pf, pf86, local := os.Getenv("ProgramFiles"), os.Getenv("ProgramFiles(x86)"), os.Getenv("LocalAppData")
	var c []string
	for _, root := range []string{pf86, pf} {
		if root != "" {
			c = append(c, filepath.Join(root, `Microsoft\Edge\Application\msedge.exe`))
		}
	}
	for _, root := range []string{pf, pf86, local} {
		if root != "" {
			c = append(c, filepath.Join(root, `Google\Chrome\Application\chrome.exe`))
		}
	}
	for _, root := range []string{pf, pf86, local} {
		if root != "" {
			c = append(c, filepath.Join(root, `BraveSoftware\Brave-Browser\Application\brave.exe`))
		}
	}
	if local != "" {
		c = append(c, filepath.Join(local, `Vivaldi\Application\vivaldi.exe`), filepath.Join(local, `Chromium\Application\chrome.exe`))
	}
	for _, p := range c {
		if st, err := os.Stat(p); err == nil && !st.IsDir() {
			return p
		}
	}
	for _, n := range []string{"msedge.exe", "chrome.exe", "brave.exe"} {
		if p, err := exec.LookPath(n); err == nil {
			return p
		}
	}
	return ""
}

func openDefault(target string) error {
	cmd := exec.Command("rundll32", "url.dll,FileProtocolHandler", target)
	cmd.SysProcAttr = &syscall.SysProcAttr{HideWindow: true}
	return cmd.Start()
}

// showError: the exe has no console window (-H=windowsgui), so a message box tells what is wrong.
func showError(title, text string) {
	user32 := syscall.NewLazyDLL("user32.dll")
	mb := user32.NewProc("MessageBoxW")
	t, _ := syscall.UTF16PtrFromString(title)
	m, _ := syscall.UTF16PtrFromString(text)
	mb.Call(0, uintptr(unsafe.Pointer(m)), uintptr(unsafe.Pointer(t)), 0x10)
}
