package org.rofpalys.app;

import android.app.Application;

/** The process of the app: opens the notebook of problems (Problems) before anything else runs, also when only the music service is alive. */
public class App extends Application {
    @Override
    public void onCreate() {
        super.onCreate();
        Problems.init(this);
    }
}
