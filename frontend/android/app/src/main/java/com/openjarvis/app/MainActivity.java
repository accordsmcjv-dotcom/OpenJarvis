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
    // Diagnostic isolation: temporarily keep the native Sherpa KWS service from auto-starting.
    private static final boolean AUTO_START_WAKE_WORD = false;
    // A cold launch caused by a detected wake word must not restart AudioRecord:
    // InputArea needs exclusive microphone access for the spoken command.
    private boolean wakeTriggeredLaunch = false;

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
        wakeTriggeredLaunch = isWakeIntent(launchIntent);
        resetLegacyVoiceSettings();
        dispatchWakeIntent(launchIntent);
        requestShivamPermissions();
        // On a normal app launch, start the always-on listener. On a cold
        // wake launch, keep it stopped until the command has been captured
        // and SHIVAM finishes speaking; InputArea restarts it then.
        if (AUTO_START_WAKE_WORD && !wakeTriggeredLaunch
                && checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
            enableAndStartWakeWordService();
        }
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

    private boolean isWakeIntent(Intent intent) {
        return intent != null && "com.openjarvis.app.SHIVAM_WAKE".equals(intent.getAction());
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
        new Handler(Looper.getMainLooper()).postDelayed(() -> deliverWakeIntentToWebView(40), 300);
    }

    // A cold start can take longer than one fixed delay. Keep the wake event
    // pending until the Capacitor WebView exists; InputArea consumes the
    // localStorage flag even if React has not mounted its listener yet.
    private void deliverWakeIntentToWebView(int attemptsRemaining) {
        android.webkit.WebView webView = getBridge() != null ? getBridge().getWebView() : null;
        if (webView != null) {
            webView.post(() -> webView.evaluateJavascript(
                    "localStorage.setItem('shivam-wake-pending','1'); window.dispatchEvent(new Event('shivamWakeWord'))",
                    null));
            return;
        }
        if (attemptsRemaining > 0) {
            new Handler(Looper.getMainLooper()).postDelayed(
                    () -> deliverWakeIntentToWebView(attemptsRemaining - 1), 250);
        } else {
            android.util.Log.e("SHIVAM", "Wake event could not reach the WebView after cold start");
        }
    }

    private void resetLegacyVoiceSettings() {
        android.content.SharedPreferences reset = getSharedPreferences("shivam_voice_reset", MODE_PRIVATE);
        if (reset.getBoolean("legacy_voice_cleared_v1", false)) return;
        stopService(new Intent(this, ShivamWakeWordService.class));
        getSharedPreferences("shivam_wake_word", MODE_PRIVATE).edit().clear().apply();
        reset.edit().putBoolean("legacy_voice_cleared_v1", true).apply();
    }

    private void requestShivamPermissions() {
        java.util.ArrayList<String> missing = new java.util.ArrayList<>();
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            missing.add(Manifest.permission.RECORD_AUDIO);
        }
        if (Build.VERSION.SDK_INT >= 33
                && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            missing.add(Manifest.permission.POST_NOTIFICATIONS);
        }
        if (!missing.isEmpty()) requestPermissions(missing.toArray(new String[0]), SHIVAM_PERMISSION_REQUEST);
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (AUTO_START_WAKE_WORD && requestCode == SHIVAM_PERMISSION_REQUEST
                && !wakeTriggeredLaunch
                && checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
            enableAndStartWakeWordService();
        }
    }

    private void enableAndStartWakeWordService() {
        getSharedPreferences("shivam_wake_word", MODE_PRIVATE).edit().putBoolean("enabled", true).apply();
        Intent service = new Intent(this, ShivamWakeWordService.class);
        service.setAction(ShivamWakeWordService.ACTION_START);
        try {
            androidx.core.content.ContextCompat.startForegroundService(this, service);
        } catch (SecurityException | IllegalStateException error) {
            android.util.Log.e("SHIVAM", "Wake-word service could not start", error);
        }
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
