package org.rofpalys.app;

import android.content.Context;
import android.content.SharedPreferences;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

/**
 * A small notebook of what went wrong, kept on the phone (never sent anywhere): a crash of the app, the WebView process that Android stopped
 * (memory), the screen that Android closed while music played, a notification that could not be shown ...
 * The person can read it in Rofpalys > Settings (Android app), so "it hangs" becomes a reason that can be fixed.
 * It holds the last ~6000 characters; the newest entry is first. No song names, no addresses, no passwords.
 */
final class Problems {
    private static final String PREF = "rofpalys_problems";
    private static final String KEY = "log";
    private static final int MAX = 6000;
    private static SharedPreferences sp;
    private static boolean installed;

    private Problems() { }

    /** call once per process (Application.onCreate): opens the notebook and writes down a crash before the process dies */
    static synchronized void init(Context c) {
        if (sp == null) sp = c.getApplicationContext().getSharedPreferences(PREF, Context.MODE_PRIVATE);
        if (installed) return;
        installed = true;
        final Thread.UncaughtExceptionHandler old = Thread.getDefaultUncaughtExceptionHandler();
        Thread.setDefaultUncaughtExceptionHandler(new Thread.UncaughtExceptionHandler() {
            @Override
            public void uncaughtException(Thread t, Throwable e) {
                try {
                    add("CRASH (" + t.getName() + "): " + describe(e));
                } catch (Throwable ignored) {
                    // the notebook must never be the reason for a second crash
                }
                if (old != null) old.uncaughtException(t, e);
            }
        });
    }

    /** "IllegalStateException: text  <- Class.method(File.java:12) <- ..." (short) */
    static String describe(Throwable e) {
        if (e == null) return "";
        StringBuilder b = new StringBuilder();
        int depth = 0;
        for (Throwable t = e; t != null && depth < 3; t = t.getCause(), depth++) {
            if (depth > 0) b.append("  caused by ");
            b.append(t.getClass().getSimpleName());
            String m = t.getMessage();
            if (m != null && !m.isEmpty()) b.append(": ").append(m.length() > 160 ? m.substring(0, 160) : m);
            StackTraceElement[] st = t.getStackTrace();
            for (int i = 0; i < st.length && i < 5; i++) b.append("  <- ").append(st[i].toString());
        }
        return b.toString();
    }

    static synchronized void add(String what) {
        if (sp == null || what == null) return;
        try {
            String line = new SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.US).format(new Date()) + "  " + (what.length() > 900 ? what.substring(0, 900) : what);
            String all = line + "\n" + sp.getString(KEY, "");
            if (all.length() > MAX) all = all.substring(0, MAX);
            sp.edit().putString(KEY, all).commit();       // commit, not apply: a crash may end the process right after
        } catch (RuntimeException ignored) {
            // no notebook, no problem
        }
    }

    static synchronized String text() {
        try {
            return sp == null ? "" : sp.getString(KEY, "");
        } catch (RuntimeException e) {
            return "";
        }
    }

    static synchronized void clear() {
        try {
            if (sp != null) sp.edit().remove(KEY).commit();
        } catch (RuntimeException ignored) {
            // nothing to clear
        }
    }
}
