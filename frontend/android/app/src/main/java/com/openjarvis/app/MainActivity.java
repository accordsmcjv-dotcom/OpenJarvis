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
    // A cold launch caused by a detected wake word must not restart AudioRecord:
    // InputArea needs exclusive microphone access for the spoken command.
    private boolean wakeTriggeredLaunch = false;
    private volatile boolean backendStartupFinished = false;
    private boolean wakeServiceStartRequested = false;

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
        reportPreviousProcessExit();
        recordLifecycle("onCreate");
        Intent launchIntent = getIntent();
        wakeTriggeredLaunch = isWakeIntent(launchIntent);
        startEmbeddedBackend();
        resetLegacyVoiceSettings();
        dispatchWakeIntent(launchIntent);
        requestShivamPermissions();
        // On a normal app launch, start the always-on listener. On a cold
        // wake launch, keep it stopped until the command has been captured
        // and SHIVAM finishes speaking; InputArea restarts it then.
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
        if (requestCode == SHIVAM_PERMISSION_REQUEST) {
            startWakeWordWhenBackendReady();
        }
    }

    private synchronized void startWakeWordWhenBackendReady() {
        if (!backendStartupFinished || wakeTriggeredLaunch || wakeServiceStartRequested
                || checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            return;
        }
        wakeServiceStartRequested = true;
        enableAndStartWakeWordService();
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



    private void recordLifecycle(String state) {
        getSharedPreferences("shivam_crash_diagnostics", MODE_PRIVATE).edit()
                .putString("last_activity_lifecycle", state)
                .putLong("last_activity_lifecycle_at", System.currentTimeMillis())
                .apply();
        android.util.Log.i("SHIVAM_LIFECYCLE", state + " pid=" + android.os.Process.myPid());
    }

    @Override public void onResume() {
        super.onResume();
        recordLifecycle("onResume");
    }

    @Override public void onPause() {
        recordLifecycle("onPause");
        super.onPause();
    }

    @Override public void onStop() {
        recordLifecycle("onStop");
        super.onStop();
    }

    @Override public void onDestroy() {
        recordLifecycle("onDestroy finishing=" + isFinishing() + " changingConfig=" + isChangingConfigurations());
        super.onDestroy();
    }

    private void startEmbeddedBackend() {
        getSharedPreferences("shivam_crash_diagnostics", MODE_PRIVATE).edit()
                .putString("backend_state", "starting").apply();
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

                getSharedPreferences("shivam_crash_diagnostics", MODE_PRIVATE).edit()
                        .putString("backend_state", "started").apply();
                android.util.Log.i("SHIVAM", "Embedded Python server started");
            } catch (Throwable error) {
                getSharedPreferences("shivam_crash_diagnostics", MODE_PRIVATE).edit()
                        .putString("backend_state", "error:" + error.getClass().getSimpleName()).apply();
                android.util.Log.e("SHIVAM", "Embedded backend startup failed", error);
            } finally {
                backendStartupFinished = true;
                new Handler(Looper.getMainLooper()).post(this::startWakeWordWhenBackendReady);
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

    // Report the previous process exit on the next launch. This helps distinguish
    // native Sherpa crashes, Java crashes, ANRs, and low-memory kills on-device.
    private void reportPreviousProcessExit() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.R) return;
        try {
            android.app.ActivityManager activityManager =
                    (android.app.ActivityManager) getSystemService(ACTIVITY_SERVICE);
            if (activityManager == null) return;
            java.util.List<android.app.ApplicationExitInfo> exits =
                    activityManager.getHistoricalProcessExitReasons(getPackageName(), 0, 5);
            if (exits == null || exits.isEmpty()) return;
            android.app.ApplicationExitInfo exit = exits.get(0);
            long timestamp = exit.getTimestamp();
            android.content.SharedPreferences prefs =
                    getSharedPreferences("shivam_crash_diagnostics", MODE_PRIVATE);
            if (prefs.getLong("reported_exit_timestamp", 0L) >= timestamp) return;

            String reason = exitReasonName(exit.getReason());
            String description = exit.getDescription();
            if (description == null || description.trim().isEmpty()) description = "अतिरिक्त तपशील उपलब्ध नाही";
            String lifecycle = prefs.getString("last_activity_lifecycle", "माहिती नाही");
            String backend = prefs.getString("backend_state", "माहिती नाही");
            android.content.SharedPreferences wakePrefs = getSharedPreferences("shivam_wake_word", MODE_PRIVATE);
            String wakeState = wakePrefs.getString("state", "माहिती नाही");
            String wakeError = wakePrefs.getString("last_error", "");
            String destroyedAfter = wakePrefs.getString("service_destroyed_after_state", "");
            long heapUsed = wakePrefs.getLong("heap_used_mb", -1L);
            long heapMax = wakePrefs.getLong("heap_max_mb", -1L);
            long pss = wakePrefs.getLong("process_pss_mb", -1L);
            String memory = " · Heap: " + heapUsed + "/" + heapMax + "MB · PSS: " + pss + "MB";
            String serviceEnd = destroyedAfter.isEmpty() ? "" : " · सेवा बंद होण्यापूर्वीची स्थिती: " + destroyedAfter;
            String report = "कारण: " + reason + " · " + description
                    + " · शेवटची Activity स्थिती: " + lifecycle
                    + " · Backend: " + backend
                    + " · Wake Word: " + wakeState
                    + serviceEnd + memory
                    + (wakeError.isEmpty() ? "" : " · Wake त्रुटी: " + wakeError);
            android.util.Log.e("SHIVAM_CRASH_DIAG", report);
            prefs.edit().putLong("reported_exit_timestamp", timestamp)
                    .putString("last_exit_report", report).apply();

            if (Build.VERSION.SDK_INT >= 26) {
                android.app.NotificationChannel channel = new android.app.NotificationChannel(
                        "shivam_crash_diagnostics", "SHIVAM Crash Diagnostics",
                        android.app.NotificationManager.IMPORTANCE_HIGH);
                channel.setSound(null, null);
                channel.enableVibration(false);
                getSystemService(android.app.NotificationManager.class).createNotificationChannel(channel);
            }
            if (Build.VERSION.SDK_INT < 33
                    || checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED) {
                android.app.Notification.Builder builder = Build.VERSION.SDK_INT >= 26
                        ? new android.app.Notification.Builder(this, "shivam_crash_diagnostics")
                        : new android.app.Notification.Builder(this);
                android.app.Notification notification = builder
                        .setSmallIcon(android.R.drawable.stat_notify_error)
                        .setContentTitle("SHIVAM बंद होण्याचे कारण")
                        .setContentText(report)
                        .setStyle(new android.app.Notification.BigTextStyle().bigText(report))
                        .setAutoCancel(true)
                        .build();
                android.app.NotificationManager manager =
                        (android.app.NotificationManager) getSystemService(NOTIFICATION_SERVICE);
                if (manager != null) manager.notify(7410, notification);
            }
        } catch (Throwable error) {
            android.util.Log.e("SHIVAM_CRASH_DIAG", "Previous process exit could not be read", error);
        }
    }

    private String exitReasonName(int reason) {
        switch (reason) {
            case android.app.ApplicationExitInfo.REASON_CRASH: return "JAVA_CRASH";
            case android.app.ApplicationExitInfo.REASON_CRASH_NATIVE: return "NATIVE_CRASH";
            case android.app.ApplicationExitInfo.REASON_ANR: return "ANR";
            case android.app.ApplicationExitInfo.REASON_LOW_MEMORY: return "LOW_MEMORY";
            case android.app.ApplicationExitInfo.REASON_EXCESSIVE_RESOURCE_USAGE: return "RESOURCE_LIMIT";
            case android.app.ApplicationExitInfo.REASON_USER_REQUESTED: return "USER_REQUESTED";
            case android.app.ApplicationExitInfo.REASON_EXIT_SELF: return "NORMAL_EXIT";
            case android.app.ApplicationExitInfo.REASON_SIGNALED: return "SIGNAL";
            case android.app.ApplicationExitInfo.REASON_DEPENDENCY_DIED: return "DEPENDENCY_DIED";
            case android.app.ApplicationExitInfo.REASON_INITIALIZATION_FAILURE: return "INITIALIZATION_FAILURE";
            default: return "UNKNOWN_" + reason;
        }
    }

}
