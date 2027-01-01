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
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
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
import android.widget.FrameLayout;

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
    private FrameLayout holder;                 // the WebView lives in this box, so it can be replaced when its process dies
    private final Handler ui = new Handler(Looper.getMainLooper());
    private SharedPreferences prefs;
    private long goneAt = 0;                     // when the WebView process died last (two deaths in a minute: back to the start page)
    private int goneCount = 0;
    private long trimAt = 0;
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
        holder = new FrameLayout(this);
        holder.setBackgroundColor(0xFF0B2A30);
        setContentView(holder);
        buildWeb();

        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQ_NOTIF);   // for the "now playing" notification
        }
        if (b != null) {
            // Android made the screen again (it had closed it): go back to the page that was open. Only its address is kept - the WebView's own
            // saved state can be huge, and a state that is too big for Android makes the app crash when it goes to the background.
            String u = b.getString("url", "");
            if (isServer(u)) { loadServer(u); return; }
        }
        handleIntent(getIntent());
    }

    /** a new WebView with all its settings; the old one (if any) must have been removed before */
    private void buildWeb() {
        WebView w = new WebView(this);
        w.setBackgroundColor(0xFF0B2A30);
        WebSettings s = w.getSettings();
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
        cm.setAcceptThirdPartyCookies(w, false);
        w.addJavascriptInterface(new Bridge(), "RofpalysApp");
        w.setWebChromeClient(new WebChromeClient());
        w.setWebViewClient(client());
        holder.removeAllViews();
        holder.addView(w, new FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT));
        web = w;
        applyPriority();
    }

    /**
     * While music plays the page is the player: Android must not treat its process as "not visible, stop it first".
     * (The default lowers the priority of a WebView that is not on the screen - and the sound ends when Android stops that process.)
     */
    private void applyPriority() {
        if (web == null || Build.VERSION.SDK_INT < 26) return;
        try {
            web.setRendererPriorityPolicy(WebView.RENDERER_PRIORITY_IMPORTANT, !playing);
        } catch (RuntimeException ignored) {
            // an old WebView
        }
    }

    private WebViewClient client() {
        return new WebViewClient() {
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

            /**
             * Android stopped the process of the WebView (too little memory) or it crashed. That WebView is dead and must not be used again:
             * it is thrown away and a new one is made, which opens the page again. (Before, the dead one was used - a frozen or empty screen.)
             */
            @Override
            public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) {
                boolean crashed = Build.VERSION.SDK_INT >= 26 && d != null && d.didCrash();
                Problems.add("WebView process " + (crashed ? "crashed" : "was stopped by Android (memory)") + "; music was " + (playing ? "playing" : "not playing")
                        + "; screen " + (visible ? "open" : "in the background"));
                if (v != web) return true;                   // an old one that was already replaced
                final String back = isServer(pageUrl) ? pageUrl : "";
                playing = false;
                long now = SystemClock.elapsedRealtime();
                goneCount = now - goneAt < 60000 ? goneCount + 1 : 1;
                goneAt = now;
                prefs.edit().putLong("safeUntil", System.currentTimeMillis() + 30L * 60 * 1000).apply();     // the page runs light for half an hour (no effects, short lists)
                final boolean again = goneCount > 2;         // it died again and again with this page: start from the first screen
                ui.post(new Runnable() {
                    @Override
                    public void run() { rebuildWeb(again ? "" : back); }
                });
                return true;
            }
        };
    }

    /** throw the WebView away and make a new one (its process died); opens `back` (a page of the server) or the first screen */
    private void rebuildWeb(String back) {
        WebView old = web;
        web = null;
        if (old != null) {
            try {
                holder.removeView(old);
                old.removeJavascriptInterface("RofpalysApp");
                old.destroy();
            } catch (RuntimeException ignored) {
                // it is dead anyway
            }
        }
        PlaybackService.stopAll(this);                       // the sound went with the process: no notification that plays nothing
        buildWeb();
        if (visible) { web.onResume(); web.resumeTimers(); }
        if (back != null && !back.isEmpty()) loadServer(back); else loadShell("");
    }

    /** open a page of the server (the ngrok warning page is skipped, as in shouldOverrideUrlLoading) */
    private void loadServer(String u) {
        if (web == null) return;
        if (isNgrok(Uri.parse(u))) {
            Map<String, String> h = new HashMap<>();
            h.put(NGROK_SKIP, "1");
            web.loadUrl(u, h);
        } else {
            web.loadUrl(u);
        }
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        String u = pageUrl;
        if (u != null && u.length() < 2000 && isServer(u)) out.putString("url", u);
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
        if (web != null && web.getUrl() == null) loadShell("");
    }

    void loadShell(String hash) { if (web != null) web.loadUrl(SHELL + hash); }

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
        if (web != null) { web.onResume(); web.resumeTimers(); }
    }

    @Override
    protected void onStop() {
        super.onStop();
        visible = false;
        if (!playing && web != null) { web.onPause(); web.pauseTimers(); }     // keep playing in the background; stop the page when nothing plays (saves battery)
    }

    @Override
    public void onBackPressed() {
        if (web != null && web.canGoBack() && isServer(pageUrl)) web.goBack();
        else moveTaskToBack(true);                              // the music goes on
    }

    /** Android says it is short of memory: tell the page (it drops effects and caches); written in the notebook when it is serious */
    @Override
    public void onTrimMemory(int level) {
        super.onTrimMemory(level);
        if (level < 10) return;                                 // 10 = TRIM_MEMORY_RUNNING_LOW and higher
        long now = SystemClock.elapsedRealtime();
        if (now - trimAt < 30000) return;
        trimAt = now;
        if (level >= 15 || level >= 60) Problems.add("Android is short of memory (level " + level + "); music " + (playing ? "playing" : "not playing") + "; screen " + (visible ? "open" : "in the background"));
        exec("window.dispatchEvent(new Event('rofpalys-lowmem'))");
    }

    @Override
    protected void onDestroy() {
        if (current == this) current = null;
        if (!isFinishing()) Problems.add("Android closed the screen of the app (memory)" + (playing ? " while music was playing" : ""));
        PlaybackService.stopAll(this);
        if (web != null) {
            WebView w = web;
            web = null;
            try {
                w.removeJavascriptInterface("RofpalysApp");
                w.destroy();
            } catch (RuntimeException ignored) {
                // already gone
            }
        }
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
                boolean changed = p != playing;
                playing = p;
                if (changed) runOnUiThread(new Runnable() { @Override public void run() { applyPriority(); } });   // music playing: Android keeps the WebView process (the sound) alive in the background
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

        /** Settings: may Rofpalys run in the background without the battery saver stopping it? (Samsung: "Sleeping apps" / battery optimisation) */
        @JavascriptInterface
        public boolean batteryFree() {
            if (Build.VERSION.SDK_INT < 23) return true;
            try {
                PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
                return pm == null || pm.isIgnoringBatteryOptimizations(getPackageName());
            } catch (RuntimeException e) {
                return true;
            }
        }

        /** Settings: Android shows its own question "Allow Rofpalys to run in the background?" (only the person can say yes) */
        @JavascriptInterface
        public void batteryAsk() {
            if (!isServer(pageUrl)) return;
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    try {
                        startActivity(new Intent(android.provider.Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.parse("package:" + getPackageName())));
                    } catch (RuntimeException e) {
                        try {
                            startActivity(new Intent(android.provider.Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS));
                        } catch (RuntimeException ignored) {
                            // this phone has no such screen
                        }
                    }
                }
            });
        }

        /** the page runs light for a while after the WebView process died (no effects, short lists) */
        @JavascriptInterface
        public boolean safeMode() { return System.currentTimeMillis() < prefs.getLong("safeUntil", 0); }

        /** Settings: the notebook of problems (what Android or the app did wrong lately) */
        @JavascriptInterface
        public String problems() { return isServer(pageUrl) ? Problems.text() : ""; }

        @JavascriptInterface
        public void clearProblems() { if (isServer(pageUrl)) Problems.clear(); }

        /** the page tells about a problem of its own (a script error that came again and again); short, no personal data */
        @JavascriptInterface
        public void logProblem(String what) {
            if (!isServer(pageUrl) || what == null) return;
            Problems.add("page: " + (what.length() > 400 ? what.substring(0, 400) : what));
        }

        @JavascriptInterface
        public String version() { return versionName(); }
    }
}
