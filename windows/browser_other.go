//go:build !windows

package main

import (
	"fmt"
	"os"
	"os/exec"
)

// Only for trying the launcher on Linux / macOS: the app is meant for Windows.
func findBrowser() string {
	for _, n := range []string{"microsoft-edge", "microsoft-edge-stable", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "brave-browser", "chrome"} {
		if p, err := exec.LookPath(n); err == nil {
			return p
		}
	}
	return ""
}

func openDefault(target string) error {
	for _, n := range []string{"xdg-open", "open"} {
		if p, err := exec.LookPath(n); err == nil {
			return exec.Command(p, target).Start()
		}
	}
	return fmt.Errorf("no way to open a browser")
}

func showError(title, text string) { fmt.Fprintln(os.Stderr, title+": "+text) }
