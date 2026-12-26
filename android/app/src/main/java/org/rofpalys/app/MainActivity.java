package org.rofpalys.app;

import android.Manifest;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.SystemClock;
import android.webkit.CookieManager;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import org.json.JSONObject;

import java.net.URI;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

/**
 * Rofpalys for Android: a WebView that shows Rofpalys Web of YOUR server (the phone that runs  rofpalys server 1 --tunnel).
 * The first screen is the shell (assets/shell): it asks the server and opens its page, or tells that the server is not connected.
 * The only things this app keeps are the server address and the language of the shell (SharedPreferences). Login cookies live in the WebView.
 */
public class MainActivity extends Activity {
    static final String SHELL = "file:///android_asset/shell/index.html";
    static final String SHELL_DIR = "file:///android_asset/shell/";
    private static final int REQ_NOTIF = 71;

    /** the running activity (the notification buttons talk to the page through it) */
    static volatile MainActivity current;

    private WebView web;
    private SharedPreferences prefs;
    /** the address of the page that is shown now (kept from the UI thread; the JS bridge thread must not touch the WebView) */
    private volatile String pageUrl = "";
    volatile boolean playing = false;
    private volatile boolean visible = false;
    private boolean askedAgain = false;
    private long errAt = 0;
    private int errBurst = 0;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        current = this;
        prefs = getSharedPreferences("rofpalys", MODE_PRIVATE);

        web = new WebView(this);
        web.setBackgroundColor(0xFF0A0B0D);
        setContentView(web);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);   // the next song must start by itself
        s.setAllowFileAccess(true);                     // only for the shell in assets
        s.setAllowFileAccessFromFileURLs(false);
        s.setAllowUniversalAccessFromFileURLs(false);
        s.setAllowContentAccess(false);
        s.setSupportZoom(false);
        s.setBuiltInZoomControls(false);
        s.setTextZoom(100);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_COMPATIBILITY_MODE);
        s.setUserAgentString(s.getUserAgentString() + " RofpalysApp/" + versionName() + " (android)");
        CookieManager cm = CookieManager.getInstance();
        cm.setAcceptCookie(true);
        cm.setAcceptThirdPartyCookies(web, false);

        web.addJavascriptInterface(new Bridge(), "RofpalysApp");
        web.setWebChromeClient(new WebChromeClient());
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                String u = r.getUrl().toString();
                if (isServer(u) && r.isForMainFrame() && "GET".equalsIgnoreCase(r.getMethod()) && isNgrok(r.getUrl()) && !r.getRequestHeaders().containsKey(NGROK_SKIP)) {
                    // the free ngrok plan shows a warning page to browsers: this header (any value) skips it, so the person never sees it
                    Map<String, String> h = new HashMap<>();
                    h.put(NGROK_SKIP, "1");
                    v.loadUrl(u, h);
                    return true;
                }
                if (isShell(u) || isServer(u)) return false;
                openOutside(r.getUrl());                // every other address opens in the browser, never inside the app
                return true;
            }

            @Override
            public void onPageStarted(WebView v, String u, Bitmap icon) { pageUrl = u == null ? "" : u; }

            @Override
            public void onPageFinished(WebView v, String u) { pageUrl = u == null ? "" : u; }

            @Override
            public void doUpdateVisitedHistory(WebView v, String u, boolean reload) { if (u != null) pageUrl = u; }

            @Override
            public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
                if (!r.isForMainFrame()) return;
                // the server page could not be loaded (the phone is off ...): the shell asks again and tells "server is not connected"
                long now = SystemClock.elapsedRealtime();
                errBurst = now - errAt < 20000 ? errBurst + 1 : 1;
                errAt = now;
                v.loadUrl(errBurst > 3 ? SHELL + "#change" : SHELL);
            }

            @Override
            public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) {
                if (v == web) { loadShell(""); return true; }
                return false;
            }
        });

        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQ_NOTIF);   // for the "now playing" notification
        }
        if (b != null) {
            web.restoreState(b);
            if (web.getUrl() != null) return;
        }
        handleIntent(getIntent());
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        if (web != null) web.saveState(out);
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        setIntent(i);
        handleIntent(i);
    }

    /** rofpalys://connect?u=<server address> opens the connect screen with that address */
    private void handleIntent(Intent i) {
        Uri d = i == null ? null : i.getData();
        if (d != null && "rofpalys".equalsIgnoreCase(d.getScheme())) {
            String u = d.getQueryParameter("u");
            if (u != null && !normalize(u).isEmpty()) { loadShell("#connect=" + Uri.encode(u)); return; }
        }
        if (web.getUrl() == null) loadShell("");
    }

    void loadShell(String hash) { web.loadUrl(SHELL + hash); }

    static final String NGROK_SKIP = "ngrok-skip-browser-warning";

    /** an address of the ngrok service (only the server the person chose gets here: isServer() was checked before) */
    static boolean isNgrok(Uri u) {
        String h = u == null ? null : u.getHost();
        return h != null && h.toLowerCase(Locale.ROOT).contains(".ngrok");
    }

    @Override
    protected void onStart() {
        super.onStart();
        visible = true;
        web.onResume();
        web.resumeTimers();
    }

    @Override
    protected void onStop() {
        super.onStop();
        visible = false;
        if (!playing) { web.onPause(); web.pauseTimers(); }     // keep playing in the background; stop the page when nothing plays (saves battery)
    }

    @Override
    public void onBackPressed() {
        if (web.canGoBack() && isServer(pageUrl)) web.goBack();
        else moveTaskToBack(true);                              // the music goes on
    }

    @Override
    protected void onDestroy() {
        if (current == this) current = null;
        PlaybackService.stopAll(this);
        if (web != null) { web.removeJavascriptInterface("RofpalysApp"); web.destroy(); web = null; }
        super.onDestroy();
    }

    /** run a command in the page (called by the notification buttons) */
    void exec(final String js) {
        runOnUiThread(new Runnable() {
            @Override
            public void run() { if (web != null) web.evaluateJavascript(js, null); }
        });
    }

    /* ---------------------------------------------------------------- what may be opened */

    String serverOrigin() { return normalize(prefs.getString("server", "")); }

    boolean isShell(String u) { return u != null && u.startsWith(SHELL_DIR); }

    boolean isServer(String u) {
        String s = serverOrigin();
        if (s.isEmpty() || u == null) return false;
        return u.equals(s) || u.startsWith(s + "/") || u.startsWith(s + "?") || u.startsWith(s + "#");
    }

    private void openOutside(Uri u) {
        String sc = u.getScheme() == null ? "" : u.getScheme().toLowerCase(Locale.ROOT);
        if (!(sc.equals("http") || sc.equals("https") || sc.equals("mailto") || sc.equals("tel"))) return;
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, u));
        } catch (ActivityNotFoundException ignored) {
            // no app for it
        }
    }

    /** "https://Abc.example.com:8443/x?y" -> "https://abc.example.com:8443"; "" when it is not an http(s) address */
    static String normalize(String s) {
        if (s == null) return "";
        try {
            URI u = new URI(s.trim());
            String sc = u.getScheme();
            String h = u.getHost();
            if (sc == null || h == null || u.getUserInfo() != null) return "";
            sc = sc.toLowerCase(Locale.ROOT);
            if (!sc.equals("http") && !sc.equals("https")) return "";
            return sc + "://" + h.toLowerCase(Locale.ROOT) + (u.getPort() > 0 ? ":" + u.getPort() : "");
        } catch (Exception e) {
            return "";
        }
    }

    String versionName() {
        try {
            return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
        } catch (Exception e) {
            return "0";
        }
    }

    private boolean notificationsOn() {
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) return false;
        android.app.NotificationManager nm = (android.app.NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        return nm == null || nm.areNotificationsEnabled();
    }

    /** music starts and the permission is missing: ask once more, now that the person is in the middle of listening (Android may refuse to show the question again: Settings > Media controls) */
    private void askNotifications() {
        if (askedAgain || !visible || Build.VERSION.SDK_INT < 33) return;
        if (checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED) return;
        askedAgain = true;
        requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQ_NOTIF);
    }

    /* ---------------------------------------------------------------- the page talks to the app through  window.RofpalysApp */

    private class Bridge {
        /** shell: {"server": "...", "lang": "...", "version": "..."} */
        @JavascriptInterface
        public String getConfig() {
            if (!isShell(pageUrl)) return "{}";
            try {
                JSONObject o = new JSONObject();
                o.put("server", prefs.getString("server", ""));
                try {
                    o.put("servers", new org.json.JSONArray(prefs.getString("servers", "[]")));     // the other phone's server too (two phones: the app uses the one that answers)
                } catch (Exception ignored) {
                    o.put("servers", new org.json.JSONArray());
                }
                o.put("lang", prefs.getString("lang", ""));
                o.put("custom", prefs.getBoolean("custom", false));          // true: the person typed an address (it wins over the one built into the app)
                o.put("version", versionName());
                return o.toString();
            } catch (Exception e) {
                return "{}";
            }
        }

        /** shell only: save the server address / language */
        @JavascriptInterface
        public void setConfig(String json) {
            if (!isShell(pageUrl) || json == null || json.length() > 4096) return;
            try {
                JSONObject o = new JSONObject(json);
                SharedPreferences.Editor e = prefs.edit();
                String s = normalize(o.optString("server", ""));
                if (!s.isEmpty()) e.putString("server", s);
                org.json.JSONArray in = o.optJSONArray("servers");
                if (in != null) {
                    org.json.JSONArray keep = new org.json.JSONArray();
                    for (int i = 0; i < in.length() && keep.length() < 4; i++) {
                        String u = normalize(in.optString(i, ""));
                        boolean dup = false;
                        for (int k = 0; k < keep.length(); k++) if (u.equals(keep.optString(k))) dup = true;
                        if (!u.isEmpty() && !dup) keep.put(u);
                    }
                    e.putString("servers", keep.toString());
                }
                if (o.has("custom")) e.putBoolean("custom", o.optBoolean("custom", false));
                String l = o.optString("lang", "");
                if (l.matches("en|id|zh|de|ja|ru")) e.putString("lang", l);
                e.apply();
            } catch (Exception ignored) {
                // bad json
            }
        }

        /** the page of the server: go back to the connect screen ("Change server") */
        @JavascriptInterface
        public void changeServer() {
            if (!isShell(pageUrl) && !isServer(pageUrl)) return;
            runOnUiThread(new Runnable() {
                @Override
                public void run() { loadShell("#change"); }
            });
        }

        /** the page of the server: it does not answer - the shell asks every known server again (phone A, phone B) */
        @JavascriptInterface
        public void reconnect() {
            if (!isShell(pageUrl) && !isServer(pageUrl)) return;
            runOnUiThread(new Runnable() {
                @Override
                public void run() { loadShell("#retry"); }
            });
        }

        /** the page of the server: {"id":"..","title":"..","artist":"..","playing":true,"dur":215,"pos":12.5,"art":"<base64 jpeg>"} -> notification (logo, cover, progress) + media buttons */
        @JavascriptInterface
        public void nowPlaying(String json) {
            if (!isServer(pageUrl) || json == null || json.length() > 300000) return;
            try {
                JSONObject o = new JSONObject(json);
                boolean p = o.optBoolean("playing", false);
                playing = p;
                if (p) runOnUiThread(new Runnable() { @Override public void run() { askNotifications(); } });   // no notification permission = no media card in the quick panel / "Output media"
                Bitmap art = null;
                String a = o.optString("art", "");
                if (!a.isEmpty() && a.length() < 250000) {
                    byte[] raw = android.util.Base64.decode(a, android.util.Base64.DEFAULT);
                    art = android.graphics.BitmapFactory.decodeByteArray(raw, 0, raw.length);
                }
                PlaybackService.push(MainActivity.this, o.optString("id", ""), o.optString("title", ""), o.optString("artist", ""), p,
                        (long) (o.optDouble("dur", 0) * 1000), (long) (o.optDouble("pos", 0) * 1000), art);
            } catch (Exception ignored) {
                // bad json / picture
            }
        }

        /** may Rofpalys show its media notification (the lock screen / quick panel / "Output media" card needs it)? */
        @JavascriptInterface
        public boolean notifyAllowed() { return notificationsOn(); }

        /** opens the notification settings of Rofpalys (Android asks only twice; after that only this page of the settings can turn it on) */
        @JavascriptInterface
        public void openNotifySettings() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    try {
                        Intent i = new Intent(android.provider.Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(android.provider.Settings.EXTRA_APP_PACKAGE, getPackageName());
                        startActivity(i);
                    } catch (RuntimeException e) {
                        startActivity(new Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName())));
                    }
                }
            });
        }

        @JavascriptInterface
        public String version() { return versionName(); }
    }
}
