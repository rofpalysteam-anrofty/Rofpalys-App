package org.rofpalys.app;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.ServiceInfo;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.Icon;
import android.media.AudioAttributes;
import android.media.AudioManager;
import android.media.MediaMetadata;
import android.media.session.MediaSession;
import android.media.session.PlaybackState;
import android.net.wifi.WifiManager;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.PowerManager;
import android.os.SystemClock;

import java.util.Locale;

/**
 * The "now playing" notification of the app, made like the one of a music app:
 * the Rofpalys logo as the small icon, the cover of the song, title, artist, a progress bar you can drag, and the buttons previous / play-pause / next
 * (also on the lock screen and for headsets).
 * The music itself plays inside the WebView; this service keeps the process alive while it plays (foreground service + wake lock + Wi-Fi lock) and
 * forwards the buttons to the page (RofpalysNative.cmd in account.js).
 * When the app is removed from the list of recent apps the music stops and this service ends (onTaskRemoved).
 */
public class PlaybackService extends Service {
    static final String CH = "rofpalys_playback";
    static final int ID = 17;
    static final String A_PUSH = "org.rofpalys.app.PUSH";
    static final String A_PREV = "org.rofpalys.app.PREV";
    static final String A_TOGGLE = "org.rofpalys.app.TOGGLE";
    static final String A_NEXT = "org.rofpalys.app.NEXT";
    static final String A_STOP = "org.rofpalys.app.STOP";
    static final int ACCENT = 0xFF2AD18C;                           // the green of the Rofpalys logo

    static volatile PlaybackService instance;
    /** the cover of the song that plays (a small picture sent by the page) and the song it belongs to */
    static volatile Bitmap artBitmap;
    static volatile String artSong = "";

    private final Handler ui = new Handler(Looper.getMainLooper());

    private String songId = "";
    private String title = "";
    private String artist = "";
    private boolean playing = false;
    private long durMs = 0;
    private long posMs = 0;
    private boolean foreground = false;
    private MediaSession session;
    private PowerManager.WakeLock wake;
    private WifiManager.WifiLock wifi;
    private Bitmap fallbackArt;
    private boolean noisyOn = false;

    /** headphones pulled out / Bluetooth gone: pause, like every music app */
    private final BroadcastReceiver noisy = new BroadcastReceiver() {
        @Override
        public void onReceive(Context c, Intent i) {
            if (AudioManager.ACTION_AUDIO_BECOMING_NOISY.equals(i.getAction())) cmd("pause");
        }
    };

    /** called from the page (nowPlaying). art = the cover of this song (null: the page sends it a moment later, or the song has none) */
    static void push(Context c, String id, String title, String artist, boolean playing, long durMs, long posMs, Bitmap art) {
        if (id == null) id = "";
        if (art != null) { artBitmap = art; artSong = id; }
        else if (!id.equals(artSong)) { artBitmap = null; artSong = ""; }      // another song: the cover of the old one must not stay
        PlaybackService s = instance;
        if (s != null) { s.update(id, title, artist, playing, durMs, posMs); return; }
        if (!playing || title.isEmpty()) return;                               // nothing to show before the first song plays
        Intent i = new Intent(c, PlaybackService.class).setAction(A_PUSH)
                .putExtra("id", id).putExtra("title", title).putExtra("artist", artist).putExtra("playing", playing)
                .putExtra("dur", durMs).putExtra("pos", posMs);
        try {
            if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(i); else c.startService(i);
        } catch (RuntimeException ignored) {
            // the app is in the background and may not start a service: the music still plays, only the notification is missing
        }
    }

    static void stopAll(Context c) {
        PlaybackService s = instance;
        if (s != null) s.stopSelf();
        else c.stopService(new Intent(c, PlaybackService.class));
        artBitmap = null;
        artSong = "";
    }

    @Override
    public void onCreate() {
        super.onCreate();
        instance = this;
        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationChannel ch = new NotificationChannel(CH, getString(R.string.channel_playback), NotificationManager.IMPORTANCE_LOW);
            ch.setShowBadge(false);
            ch.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
            nm.createNotificationChannel(ch);
        }
        session = new MediaSession(this, "Rofpalys");
        session.setFlags(MediaSession.FLAG_HANDLES_MEDIA_BUTTONS | MediaSession.FLAG_HANDLES_TRANSPORT_CONTROLS);
        session.setCallback(new MediaSession.Callback() {
            @Override public void onPlay() { cmd("play"); }
            @Override public void onPause() { cmd("pause"); }
            @Override public void onSkipToNext() { cmd("next"); }
            @Override public void onSkipToPrevious() { cmd("prev"); }
            @Override public void onStop() { cmd("pause"); }
            @Override
            public void onSeekTo(long pos) {
                if (pos < 0) pos = 0;
                posMs = pos;                                                   // show the new place at once; the page seeks and tells us again
                cmd(String.format(Locale.US, "seek:%.1f", pos / 1000.0));
                ui.post(new Runnable() { @Override public void run() { if (session != null) showSafe(); } });
            }
        });
        // a real media player for Android: the system lists the session in the lock screen, the quick panel and the "Output media" switcher (Samsung, Pixel, Xiaomi ...)
        try {
            session.setPlaybackToLocal(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build());
        } catch (RuntimeException ignored) {
            // the default (local music) is the same
        }
        Intent openApp = new Intent(this, MainActivity.class).setFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_REORDER_TO_FRONT);
        session.setSessionActivity(PendingIntent.getActivity(this, 0, openApp, PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 23 ? PendingIntent.FLAG_IMMUTABLE : 0)));   // a tap on the card opens Rofpalys
        session.setActive(true);
        PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
        wake = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "Rofpalys:playback");
        wake.setReferenceCounted(false);
    }

    @Override
    public int onStartCommand(Intent i, int flags, int startId) {
        String a = i == null ? null : i.getAction();
        if (A_PUSH.equals(a)) {
            update(i.getStringExtra("id"), i.getStringExtra("title"), i.getStringExtra("artist"), i.getBooleanExtra("playing", false),
                    i.getLongExtra("dur", 0), i.getLongExtra("pos", 0));
        } else if (A_PREV.equals(a)) { cmd("prev"); }
        else if (A_TOGGLE.equals(a)) { cmd("toggle"); }
        else if (A_NEXT.equals(a)) { cmd("next"); }
        else if (A_STOP.equals(a)) { stopSelf(); return START_NOT_STICKY; }   // the notification was swiped away
        if (!foreground) showSafe();                               // startForegroundService() requires startForeground() soon
        return START_NOT_STICKY;
    }

    private void cmd(String c) {
        MainActivity m = MainActivity.current;
        if (m != null) m.exec("window.RofpalysNative&&RofpalysNative.cmd('" + c + "')");   // c is one of our own fixed words (or seek:<number>)
    }

    void update(final String id, final String t, final String ar, final boolean p, final long d, final long pos) {
        ui.post(new Runnable() {
            @Override
            public void run() {
                if (session == null) return;                                // the service is already gone
                songId = id == null ? "" : id;
                title = t == null ? "" : t;
                artist = ar == null ? "" : ar;
                playing = p;
                durMs = d;
                posMs = pos < 0 ? 0 : pos;
                showSafe();
            }
        });
    }

    private PendingIntent act(String action, int code) {
        Intent i = new Intent(this, PlaybackService.class).setAction(action);
        int f = PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 23 ? PendingIntent.FLAG_IMMUTABLE : 0);
        // the buttons may start the service again, so they count as a foreground start; "swiped away" only stops it
        return Build.VERSION.SDK_INT >= 26 && !A_STOP.equals(action) ? PendingIntent.getForegroundService(this, code, i, f) : PendingIntent.getService(this, code, i, f);
    }

    private Notification.Action button(int icon, int label, String action, int code) {
        return new Notification.Action.Builder(Icon.createWithResource(this, icon), getString(label), act(action, code)).build();
    }

    /** the cover of the song, or the Rofpalys logo when the song has none */
    private Bitmap art() {
        Bitmap a = artBitmap;
        if (a != null && songId.equals(artSong)) return a;
        if (fallbackArt == null) {
            try {
                Drawable d = getResources().getDrawable(R.mipmap.ic_launcher, getTheme());
                Bitmap b = Bitmap.createBitmap(256, 256, Bitmap.Config.ARGB_8888);
                d.setBounds(0, 0, 256, 256);
                d.draw(new Canvas(b));
                fallbackArt = b;
            } catch (RuntimeException e) {
                fallbackArt = null;
            }
        }
        return fallbackArt;
    }

    private void hold(boolean on) {
        if (on) {
            if (!wake.isHeld()) wake.acquire(6 * 60 * 60 * 1000L);
            try {
                if (wifi == null) {
                    WifiManager wm = (WifiManager) getApplicationContext().getSystemService(WIFI_SERVICE);
                    if (wm != null) {
                        wifi = wm.createWifiLock(WifiManager.WIFI_MODE_FULL_HIGH_PERF, "Rofpalys:wifi");   // the songs come over Wi-Fi even when the screen is off
                        wifi.setReferenceCounted(false);
                    }
                }
                if (wifi != null && !wifi.isHeld()) wifi.acquire();
            } catch (RuntimeException ignored) {
                // no Wi-Fi lock: the music still plays
            }
            if (!noisyOn) {
                try {
                    IntentFilter f = new IntentFilter(AudioManager.ACTION_AUDIO_BECOMING_NOISY);
                    if (Build.VERSION.SDK_INT >= 33) registerReceiver(noisy, f, Context.RECEIVER_NOT_EXPORTED); else registerReceiver(noisy, f);
                    noisyOn = true;
                } catch (RuntimeException ignored) {
                    // no auto-pause when the headphones come out
                }
            }
        } else {
            if (wake.isHeld()) wake.release();
            try {
                if (wifi != null && wifi.isHeld()) wifi.release();
            } catch (RuntimeException ignored) {
                // already released
            }
            if (noisyOn) {
                try { unregisterReceiver(noisy); } catch (RuntimeException ignored) { /* not registered */ }
                noisyOn = false;
            }
        }
    }

    /**
     * show() may fail (Android 12+ does not let an app in the background start a foreground service, a bad picture, no permission ...).
     * A failure here used to end the whole app; now it is written down, the music goes on, and the service makes sure it never stays
     * "started as foreground without startForeground()" (that is a crash by itself, 5 seconds later).
     */
    private void showSafe() {
        try {
            show();
        } catch (RuntimeException e) {
            Problems.add("notification: " + Problems.describe(e));
            if (!foreground) {
                try {
                    Notification.Builder nb = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, CH) : new Notification.Builder(this);
                    nb.setSmallIcon(R.drawable.ic_stat_rofpalys).setContentTitle(title.isEmpty() ? "Rofpalys" : title).setOngoing(playing);
                    if (Build.VERSION.SDK_INT >= 29) startForeground(ID, nb.build(), ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);
                    else startForeground(ID, nb.build());
                    foreground = true;
                } catch (RuntimeException e2) {
                    Problems.add("service stopped, it may not run now: " + Problems.describe(e2));
                    stopSelf();                                       // the music still plays in the page; only the notification is missing
                }
            }
        }
    }

    private void show() {
        long actions = PlaybackState.ACTION_PLAY | PlaybackState.ACTION_PAUSE | PlaybackState.ACTION_PLAY_PAUSE
                | PlaybackState.ACTION_SKIP_TO_NEXT | PlaybackState.ACTION_SKIP_TO_PREVIOUS | PlaybackState.ACTION_SEEK_TO | PlaybackState.ACTION_STOP;
        // position + speed + the time it was true: Android moves the progress bar by itself while it plays
        session.setPlaybackState(new PlaybackState.Builder().setActions(actions)
                .setState(playing ? PlaybackState.STATE_PLAYING : PlaybackState.STATE_PAUSED, durMs > 0 ? posMs : PlaybackState.PLAYBACK_POSITION_UNKNOWN,
                        playing ? 1f : 0f, SystemClock.elapsedRealtime()).build());
        Bitmap cover = art();
        MediaMetadata.Builder md = new MediaMetadata.Builder().putString(MediaMetadata.METADATA_KEY_TITLE, title).putString(MediaMetadata.METADATA_KEY_ARTIST, artist)
                .putString(MediaMetadata.METADATA_KEY_ALBUM, "Rofpalys").putString(MediaMetadata.METADATA_KEY_ALBUM_ARTIST, artist)
                .putString(MediaMetadata.METADATA_KEY_MEDIA_ID, songId.isEmpty() ? "rofpalys" : songId)
                .putString(MediaMetadata.METADATA_KEY_DISPLAY_TITLE, title).putString(MediaMetadata.METADATA_KEY_DISPLAY_SUBTITLE, artist);
        if (durMs > 0) md.putLong(MediaMetadata.METADATA_KEY_DURATION, durMs);
        if (cover != null) { md.putBitmap(MediaMetadata.METADATA_KEY_ALBUM_ART, cover); md.putBitmap(MediaMetadata.METADATA_KEY_ART, cover); }
        session.setMetadata(md.build());

        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, CH) : new Notification.Builder(this);
        Intent open = new Intent(this, MainActivity.class).setFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_REORDER_TO_FRONT);
        b.setSmallIcon(R.drawable.ic_stat_rofpalys)
                .setColor(ACCENT)
                .setContentTitle(title.isEmpty() ? "Rofpalys" : title)
                .setContentText(artist)
                .setSubText("Rofpalys")
                .setCategory(Notification.CATEGORY_TRANSPORT)
                .setContentIntent(PendingIntent.getActivity(this, 0, open, PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 23 ? PendingIntent.FLAG_IMMUTABLE : 0)))
                .setVisibility(Notification.VISIBILITY_PUBLIC)
                .setOnlyAlertOnce(true)
                .setShowWhen(false)
                .setOngoing(playing)
                .setDeleteIntent(act(A_STOP, 4))
                .addAction(button(R.drawable.ic_prev, R.string.act_prev, A_PREV, 1))
                .addAction(button(playing ? R.drawable.ic_pause : R.drawable.ic_play, playing ? R.string.act_pause : R.string.act_play, A_TOGGLE, 2))
                .addAction(button(R.drawable.ic_next, R.string.act_next, A_NEXT, 3))
                .setStyle(new Notification.MediaStyle().setMediaSession(session.getSessionToken()).setShowActionsInCompactView(0, 1, 2));
        if (cover != null && !cover.isRecycled()) b.setLargeIcon(cover);
        Notification n = b.build();

        if (playing) {
            hold(true);
            if (Build.VERSION.SDK_INT >= 29) startForeground(ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);
            else startForeground(ID, n);
            foreground = true;
        } else {
            hold(false);
            if (!foreground) {                                      // started as a foreground service but nothing plays: show it once, then let go
                if (Build.VERSION.SDK_INT >= 29) startForeground(ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);
                else startForeground(ID, n);
            }
            stopForeground(false);                                  // the notification stays (so Play works) and can be swiped away
            ((NotificationManager) getSystemService(NOTIFICATION_SERVICE)).notify(ID, n);
            foreground = false;
        }
    }

    /** the app was swiped away from the list of recent apps: the music stops, nothing keeps running (like a music app) */
    @Override
    public void onTaskRemoved(Intent rootIntent) {
        stopSelf();
        super.onTaskRemoved(rootIntent);
        ui.postDelayed(new Runnable() {
            @Override
            public void run() { android.os.Process.killProcess(android.os.Process.myPid()); }   // the WebView (and so the sound) ends with the process
        }, 400);
    }

    @Override
    public void onDestroy() {
        instance = null;
        hold(false);
        if (session != null) { session.setActive(false); session.release(); session = null; }
        stopForeground(true);
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent i) { return null; }
}
