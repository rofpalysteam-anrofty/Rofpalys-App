package org.rofpalys.app;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.graphics.drawable.Icon;
import android.media.MediaMetadata;
import android.media.session.MediaSession;
import android.media.session.PlaybackState;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.PowerManager;

/**
 * The "now playing" notification of the app: title, artist and the buttons previous / play-pause / next (also on the lock screen and for headsets).
 * The music itself plays inside the WebView; this service only keeps the process alive while it plays (foreground service) and
 * forwards the buttons to the page (RofpalysNative.cmd in account.js).
 */
public class PlaybackService extends Service {
    static final String CH = "rofpalys_playback";
    static final int ID = 17;
    static final String A_PUSH = "org.rofpalys.app.PUSH";
    static final String A_PREV = "org.rofpalys.app.PREV";
    static final String A_TOGGLE = "org.rofpalys.app.TOGGLE";
    static final String A_NEXT = "org.rofpalys.app.NEXT";
    static final String A_STOP = "org.rofpalys.app.STOP";

    static volatile PlaybackService instance;
    private final Handler ui = new Handler(Looper.getMainLooper());

    private String title = "";
    private String artist = "";
    private boolean playing = false;
    private long durMs = 0;
    private boolean foreground = false;
    private MediaSession session;
    private PowerManager.WakeLock wake;

    /** called from the page (nowPlaying) */
    static void push(Context c, String title, String artist, boolean playing, long durMs) {
        PlaybackService s = instance;
        if (s != null) { s.update(title, artist, playing, durMs); return; }
        if (!playing || title.isEmpty()) return;                   // nothing to show before the first song plays
        Intent i = new Intent(c, PlaybackService.class).setAction(A_PUSH)
                .putExtra("title", title).putExtra("artist", artist).putExtra("playing", playing).putExtra("dur", durMs);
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
        });
        session.setActive(true);
        PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
        wake = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "Rofpalys:playback");
        wake.setReferenceCounted(false);
    }

    @Override
    public int onStartCommand(Intent i, int flags, int startId) {
        String a = i == null ? null : i.getAction();
        if (A_PUSH.equals(a)) {
            update(i.getStringExtra("title"), i.getStringExtra("artist"), i.getBooleanExtra("playing", false), i.getLongExtra("dur", 0));
        } else if (A_PREV.equals(a)) { cmd("prev"); }
        else if (A_TOGGLE.equals(a)) { cmd("toggle"); }
        else if (A_NEXT.equals(a)) { cmd("next"); }
        else if (A_STOP.equals(a)) { stopSelf(); return START_NOT_STICKY; }   // the notification was swiped away
        if (!foreground) show();                                   // startForegroundService() requires startForeground() soon
        return START_NOT_STICKY;
    }

    private void cmd(String c) {
        MainActivity m = MainActivity.current;
        if (m != null) m.exec("window.RofpalysNative&&RofpalysNative.cmd('" + c + "')");   // c is one of our own fixed words
    }

    void update(final String t, final String ar, final boolean p, final long d) {
        ui.post(new Runnable() {
            @Override
            public void run() {
                title = t == null ? "" : t;
                artist = ar == null ? "" : ar;
                playing = p;
                durMs = d;
                show();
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

    private void show() {
        long actions = PlaybackState.ACTION_PLAY | PlaybackState.ACTION_PAUSE | PlaybackState.ACTION_PLAY_PAUSE
                | PlaybackState.ACTION_SKIP_TO_NEXT | PlaybackState.ACTION_SKIP_TO_PREVIOUS;
        session.setPlaybackState(new PlaybackState.Builder().setActions(actions)
                .setState(playing ? PlaybackState.STATE_PLAYING : PlaybackState.STATE_PAUSED, PlaybackState.PLAYBACK_POSITION_UNKNOWN, 1f).build());
        MediaMetadata.Builder md = new MediaMetadata.Builder().putString(MediaMetadata.METADATA_KEY_TITLE, title).putString(MediaMetadata.METADATA_KEY_ARTIST, artist);
        if (durMs > 0) md.putLong(MediaMetadata.METADATA_KEY_DURATION, durMs);
        session.setMetadata(md.build());

        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, CH) : new Notification.Builder(this);
        Intent open = new Intent(this, MainActivity.class).setFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_REORDER_TO_FRONT);
        b.setSmallIcon(R.drawable.ic_stat_music)
                .setContentTitle(title.isEmpty() ? "Rofpalys" : title)
                .setContentText(artist)
                .setSubText("Rofpalys")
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
        Notification n = b.build();

        if (playing) {
            if (!wake.isHeld()) wake.acquire(6 * 60 * 60 * 1000L);
            if (Build.VERSION.SDK_INT >= 29) startForeground(ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);
            else startForeground(ID, n);
            foreground = true;
        } else {
            if (wake.isHeld()) wake.release();
            if (!foreground) {                                      // started as a foreground service but nothing plays: show it once, then let go
                if (Build.VERSION.SDK_INT >= 29) startForeground(ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);
                else startForeground(ID, n);
            }
            stopForeground(false);                                  // the notification stays (so Play works) and can be swiped away
            ((NotificationManager) getSystemService(NOTIFICATION_SERVICE)).notify(ID, n);
            foreground = false;
        }
    }

    @Override
    public void onTaskRemoved(Intent rootIntent) {
        stopSelf();
        super.onTaskRemoved(rootIntent);
    }

    @Override
    public void onDestroy() {
        instance = null;
        if (wake != null && wake.isHeld()) wake.release();
        if (session != null) { session.setActive(false); session.release(); session = null; }
        stopForeground(true);
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent i) { return null; }
}
