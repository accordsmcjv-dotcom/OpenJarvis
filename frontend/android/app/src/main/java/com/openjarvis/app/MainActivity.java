package com.openjarvis.app;

import android.Manifest;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.content.Intent;
import android.os.Handler;
import android.os.Looper;
import com.getcapacitor.BridgeActivity;

import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.IOException;

public class MainActivity extends BridgeActivity {
    private static final int SHIVAM_PERMISSION_REQUEST = 7401;

    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(ShivamWakeWordPlugin.class);
        registerPlugin(ScreenUnderstandingPlugin.class);
        registerPlugin(ContactsCallPlugin.class);
        registerPlugin(ShivamLocationPlugin.class);
        registerPlugin(ShivamNavigationPlugin.class);
        registerPlugin(ShivamDevicePlugin.class);
        registerPlugin(ShivamAppDrawerPlugin.class);
        registerPlugin(SiteReminderPlugin.class);
        super.onCreate(savedInstanceState);
        startEmbeddedBackend();
        Intent launchIntent = getIntent();
        resetLegacyVoiceSettings();
        dispatchWakeIntent(launchIntent);
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        dispatchWakeIntent(intent);
    }

    private void enableWakeScreenPresentation() {
        // Apply this on both cold launch and onNewIntent. When MainActivity
        // already exists in the background, Android delivers the wake event
        // through onNewIntent rather than calling onCreate again.
        if (Build.VERSION.SDK_INT >= 27) {
            setShowWhenLocked(true);
            setTurnScreenOn(true);
        } else {
            getWindow().addFlags(
                android.view.WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED
                    | android.view.WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON
            );
        }
    }

    private void dispatchWakeIntent(Intent intent) {
        if (intent == null || !"com.openjarvis.app.SHIVAM_WAKE".equals(intent.getAction())) return;
        enableWakeScreenPresentation();
        // Remove the lock-screen fallback notification once SHIVAM receives the wake event.
        android.app.NotificationManager notificationManager =
                getSystemService(android.app.NotificationManager.class);
        if (notificationManager != null) notificationManager.cancel(7403);
        // Show SHIVAM over the keyguard without bypassing the user's PIN,
        // pattern, password, or biometric authentication.
        intent.setAction(Intent.ACTION_MAIN);
        new Handler(Looper.getMainLooper()).postDelayed(() -> { if (getBridge()!=null && getBridge().getWebView()!=null) getBridge().getWebView().evaluateJavascript("localStorage.setItem('shivam-wake-pending','1'); window.dispatchEvent(new Event('shivamWakeWord'))", null); }, 1100);
    }

    private void resetLegacyVoiceSettings() {
        android.content.SharedPreferences reset = getSharedPreferences("shivam_voice_reset", MODE_PRIVATE);
        if (reset.getBoolean("legacy_voice_cleared_v1", false)) return;
        stopService(new Intent(this, ShivamWakeWordService.class));
        getSharedPreferences("shivam_wake_word", MODE_PRIVATE).edit().clear().apply();
        reset.edit().putBoolean("legacy_voice_cleared_v1", true).apply();
    }


    private void startEmbeddedBackend() {
        new Thread(() -> {
            try {
                File staticDir = new File(getFilesDir(), "shivam-static");
                File dataDir = new File(getFilesDir(), "shivam-data");

                int version = BuildConfig.VERSION_CODE;
                android.content.SharedPreferences prefs =
                    getSharedPreferences("shivam_backend", MODE_PRIVATE);

                if (prefs.getInt("static_version", -1) != version) {
                    copyAssetTree("shivam-static", staticDir);
                    prefs.edit().putInt("static_version", version).apply();
                }

                if (!Python.isStarted()) {
                    Python.start(new AndroidPlatform(getApplicationContext()));
                }

                Python.getInstance()
                    .getModule("shivam_server")
                    .callAttr("start_server",
                        dataDir.getAbsolutePath(),
                        staticDir.getAbsolutePath());

                android.util.Log.i("SHIVAM", "Embedded Python server started");
            } catch (Throwable error) {
                android.util.Log.e("SHIVAM", "Embedded backend startup failed", error);
            }
        }, "SHIVAM-Python-Startup").start();
    }

    private void copyAssetTree(String assetPath, File destination)
            throws IOException {
        String[] children = getAssets().list(assetPath);

        if (children != null && children.length > 0) {
            if (!destination.exists() && !destination.mkdirs()) {
                throw new IOException("Cannot create " + destination);
            }
            for (String child : children) {
                copyAssetTree(assetPath + "/" + child,
                    new File(destination, child));
            }
        } else {
            File parent = destination.getParentFile();
            if (parent != null && !parent.exists() && !parent.mkdirs()) {
                throw new IOException("Cannot create " + parent);
            }
            try (InputStream in = getAssets().open(assetPath);
                 FileOutputStream out = new FileOutputStream(destination)) {
                byte[] buffer = new byte[8192];
                int count;
                while ((count = in.read(buffer)) != -1) {
                    out.write(buffer, 0, count);
                }
            }
        }
    }

}
