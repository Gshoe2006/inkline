// Inkline on Android: passes the results of activities Qt starts (the system's file chooser for Open image, Save PDF,
// projects, templates, word lists) on to Qt. python-for-android's PythonActivity, which the APK starts, takes
// onActivityResult itself and gives it only to its own listeners, never to Qt's (QtActivityBase passes it to
// QtNative.onActivityResult), so a file chosen to save or open never reached Inkline: Save PDF left an empty file and
// Inkline waiting for an answer that didn't come, its window no longer taking taps (7.1.0). This listener hands each
// result to Qt as QtActivityBase would. Installed from Python (inkapp/android_print.py) through pyjnius; packed into
// the APK by packaging/android/deploy.py.
package io.github.gshoe2006.inkline;

import android.app.Activity;
import android.content.Intent;
import android.util.Log;

import java.lang.reflect.Method;

import org.kivy.android.PythonActivity;

public class ActivityResults implements PythonActivity.ActivityResultListener {
    private static boolean installed = false;
    private static Method toQt = null;

    /** Pass the activity's results on to Qt from now on (once; nothing for an activity that isn't PythonActivity). */
    public static synchronized boolean install(Activity activity) {
        if (installed || !(activity instanceof PythonActivity)) {
            return installed;
        }
        ((PythonActivity) activity).registerActivityResultListener(new ActivityResults());
        installed = true;
        return true;
    }

    @Override
    public void onActivityResult(int requestCode, int resultCode, Intent data) {
        try {
            if (toQt == null) {
                // (package-private in Qt's own package: reached as QtActivityBase reaches it, from the app itself)
                toQt = Class.forName("org.qtproject.qt.android.QtNative")
                        .getDeclaredMethod("onActivityResult", int.class, int.class, Intent.class);
                toQt.setAccessible(true);
            }
            toQt.invoke(null, requestCode, resultCode, data);
        } catch (Exception e) {
            Log.w("inkline", "couldn't pass an activity result on to Qt", e);
        }
    }
}
