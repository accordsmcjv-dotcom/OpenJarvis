package com.openjarvis.app;

import android.app.*;
import android.content.*;
import android.content.pm.PackageManager;
import android.content.pm.ServiceInfo;
import android.media.*;
import android.os.*;
import android.util.Log;

import com.k2fsa.sherpa.onnx.*;

public class ShivamWakeWordService extends Service {
    public static final String ACTION_START = "com.openjarvis.app.WAKE_START";
    private static final String TAG = "SHIVAM_KWS";
    private static final String CHANNEL = "shivam_wake_word";
    private static final int NOTIFICATION_ID = 7402;
    private static final int SAMPLE_RATE = 16000;
    private static final int FRAME_SIZE = 512;

    private volatile boolean active = false;
    private volatile boolean initializing = false;
    private volatile boolean shuttingDown = false;
    private volatile AudioRecord recorder;
    private Thread audioThread;
    private KeywordSpotter spotter;
    private OnlineStream stream;
    private PowerManager.WakeLock wakeLock;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private int audioRestartAttempts = 0;
    private boolean audioRestartScheduled = false;
    private static final int MAX_AUDIO_RESTART_ATTEMPTS = 5;

    @Override
    public void onCreate() {
        super.onCreate();
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel channel = new NotificationChannel(
                CHANNEL, "SHIVAM Wake Word", NotificationManager.IMPORTANCE_LOW
            );
            channel.setDescription("SHIVAM Offline Wake Word");
            // Keep the always-on wake-word service completely silent.
            channel.setSound(null, null);
            channel.enableVibration(false);
            channel.setVibrationPattern(new long[0]);
            channel.enableLights(false);
            channel.setShowBadge(false);
            NotificationManager manager = getSystemService(NotificationManager.class);
            manager.createNotificationChannel(channel);

            // Separate, silent high-importance channel for the one-shot lock-screen wake alert.
            NotificationChannel wakeAlert = new NotificationChannel(
                "shivam_wake_alert", "SHIVAM Wake Alert", NotificationManager.IMPORTANCE_HIGH
            );
            wakeAlert.setDescription("A silent alert shown when the SHIVAM wake word is detected");
            wakeAlert.setSound(null, null);
            wakeAlert.enableVibration(false);
            wakeAlert.setVibrationPattern(new long[0]);
            wakeAlert.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
            manager.createNotificationChannel(wakeAlert);
        }
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        boolean enabled = getSharedPreferences("shivam_wake_word", MODE_PRIVATE)
            .getBoolean("enabled", false);

        if (!enabled || checkSelfPermission(android.Manifest.permission.RECORD_AUDIO)
                != PackageManager.PERMISSION_GRANTED) {
            stopSelf();
            return START_NOT_STICKY;
        }

        if (active || initializing) return START_STICKY;

        setWakeState("starting", "");
        try {
            // Publish the foreground notification immediately. ONNX model loading
            // is native/CPU-heavy and must not run on Android's main thread.
            startForegroundServiceNotification();
            setWakeState("foreground_started", "");
            PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
            wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "SHIVAM:WakeWord");
            wakeLock.acquire();
            setWakeState("wakelock_acquired", "");
            initializing = true;
            new Thread(() -> {
                try {
                    initializeEngine();
                    if (shuttingDown) {
                        releaseEngine();
                        return;
                    }
                    active = true;
                    startAudioLoop();
                    Log.i(TAG, "Offline KWS engine ready; waiting for AudioRecord");
                } catch (Throwable error) {
                    Log.e(TAG, "KWS initialization failed", error);
                    setWakeState("error", error.getClass().getSimpleName() + ": " + error.getMessage());
                    active = false;
                    stopAudio();
                    releaseEngine();
                    if (wakeLock != null && wakeLock.isHeld()) {
                        wakeLock.release();
                        wakeLock = null;
                    }
                    stopForeground(true);
                    stopSelf();
                } finally {
                    initializing = false;
                }
            }, "SHIVAM-KWS-Model-Init").start();
        } catch (Throwable error) {
            initializing = false;
            Log.e(TAG, "KWS service startup failed", error);
            setWakeState("error", error.getClass().getSimpleName() + ": " + error.getMessage());
            active = false;
            stopAudio();
            releaseEngine();
            if (wakeLock != null && wakeLock.isHeld()) {
                wakeLock.release();
                wakeLock = null;
            }
            stopForeground(true);
            stopSelf();
            return START_NOT_STICKY;
        }
        return START_STICKY;
    }

    private void startForegroundServiceNotification() {
        Intent open = new Intent(this, MainActivity.class);
        open.addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        PendingIntent pi = PendingIntent.getActivity(
            this, NOTIFICATION_ID, open,
            PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
        );

        Notification.Builder builder = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
            ? new Notification.Builder(this, CHANNEL)
            : new Notification.Builder(this);

        Notification notification = builder
            .setContentTitle("SHIVAM Offline Wake Word")
            .setContentText("“SHIVAM” म्हणा.")
            .setSmallIcon(android.R.drawable.ic_btn_speak_now)
            .setContentIntent(pi)
            .setOngoing(true)
            .build();

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            startForeground(NOTIFICATION_ID, notification,
                ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE);
        } else {
            startForeground(NOTIFICATION_ID, notification);
        }
    }

    private void initializeEngine() throws Exception {
        setWakeState("loading_model_config", "");
        String dir = "sherpa-kws/sherpa-onnx-kws-zipformer-zh-en-3M-2025-12-20/";

        FeatureConfig featureConfig = new FeatureConfig(SAMPLE_RATE, 80, 0.0f);

        OnlineTransducerModelConfig transducer =
            new OnlineTransducerModelConfig(
                dir + "encoder-epoch-13-avg-2-chunk-16-left-64.int8.onnx",
                dir + "decoder-epoch-13-avg-2-chunk-16-left-64.onnx",
                dir + "joiner-epoch-13-avg-2-chunk-16-left-64.int8.onnx",
                new QnnConfig()
            );

        OnlineModelConfig modelConfig = new OnlineModelConfig();
        modelConfig.setTransducer(transducer);
        modelConfig.setTokens(dir + "tokens.txt");
        modelConfig.setNumThreads(2);
        modelConfig.setDebug(false);
        modelConfig.setProvider("cpu");
        // SHIVAM is an English phonetic keyword. The model supports phone+ppinyin\n        // for CMU-style English phonemes; cjkchar is only for Chinese characters.\n        modelConfig.setModelingUnit("phone+ppinyin");

        KeywordSpotterConfig config = new KeywordSpotterConfig();
        config.setFeatConfig(featureConfig);
        config.setModelConfig(modelConfig);
        config.setMaxActivePaths(4);
        config.setNumTrailingBlanks(1);
        config.setKeywordsScore(1.0f);
        // Slightly more tolerant threshold for natural Marathi pronunciation on phone microphones.
        config.setKeywordsThreshold(0.15f);
        config.setKeywordsFile(dir + "keywords.txt");

        // Record native-process memory immediately around ONNX construction.
        // A native crash may bypass Java catch/finally, so the pre-construction
        // checkpoint must be durable before entering the Sherpa JNI call.
        setWakeState("creating_keyword_spotter", "");
        Log.i(TAG, "Before KeywordSpotter JNI: heap="
                + (Runtime.getRuntime().totalMemory() - Runtime.getRuntime().freeMemory()) / 1048576L
                + "MB PSS=" + android.os.Debug.getPss() / 1024L + "MB");
        spotter = new KeywordSpotter(getAssets(), config);
        Log.i(TAG, "After KeywordSpotter JNI: heap="
                + (Runtime.getRuntime().totalMemory() - Runtime.getRuntime().freeMemory()) / 1048576L
                + "MB PSS=" + android.os.Debug.getPss() / 1024L + "MB");
        setWakeState("keyword_spotter_created", "");
        stream = spotter.createStream("");
        setWakeState("stream_created", "");
    }

    private void startAudioLoop() {
        setWakeState("initializing_microphone", "");
        int minBuffer = AudioRecord.getMinBufferSize(
            SAMPLE_RATE,
            AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT
        );

        if (minBuffer <= 0) {
            throw new IllegalStateException("Unsupported AudioRecord configuration: " + minBuffer);
        }

        // Follow Sherpa's Android KWS sample: collect 100 ms at a time.
        // Small 32 ms reads can starve the online decoder on some devices.
        final int readSamples = SAMPLE_RATE / 10;
        int bufferSize = Math.max(minBuffer * 2, readSamples * 2 * 2);

        recorder = new AudioRecord(
            MediaRecorder.AudioSource.MIC,
            SAMPLE_RATE,
            AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT,
            bufferSize
        );

        if (recorder.getState() != AudioRecord.STATE_INITIALIZED) {
            throw new IllegalStateException("AudioRecord initialization failed");
        }
        setWakeState("microphone_initialized", "");

        final AudioRecord audioInput = recorder;
        audioThread = new Thread(() -> {
            short[] pcm = new short[readSamples];

            try {
                audioInput.startRecording();
                if (audioInput.getRecordingState() != AudioRecord.RECORDSTATE_RECORDING) {
                    throw new IllegalStateException("Microphone did not enter recording state");
                }
                setWakeState("listening", "");
                Log.i(TAG, "AudioRecord recording at " + SAMPLE_RATE + " Hz");

                while (active && !Thread.currentThread().isInterrupted()) {
                    if (recorder != audioInput) break;

                    int count = audioInput.read(pcm, 0, pcm.length, AudioRecord.READ_BLOCKING);
                    if (count == AudioRecord.ERROR_DEAD_OBJECT) {
                        throw new IllegalStateException("Microphone audio device was disconnected");
                    }
                    if (count == AudioRecord.ERROR_INVALID_OPERATION
                            || count == AudioRecord.ERROR_BAD_VALUE
                            || count == AudioRecord.ERROR) {
                        throw new IllegalStateException("AudioRecord read failed: " + count);
                    }
                    if (count <= 0) continue;

                    float[] samples = new float[count];
                    double energy = 0.0;
                    for (int i = 0; i < count; i++) {
                        samples[i] = pcm[i] / 32768.0f;
                        energy += samples[i] * samples[i];
                    }

                    stream.acceptWaveform(samples, SAMPLE_RATE);

                    while (spotter.isReady(stream)) {
                        spotter.decode(stream);
                        KeywordSpotterResult result = spotter.getResult(stream);
                        String keyword = result.getKeyword();

                        if (keyword != null && !keyword.trim().isEmpty()) {
                            Log.i(TAG, "KWS keyword result: " + keyword);
                            spotter.reset(stream);
                            if (keyword.replace("@", "").trim().equalsIgnoreCase("SHIVAM")) {
                                Log.i(TAG, "Wake word detected");
                                setWakeState("detected", "");
                                handler.post(this::wake);
                                return;
                            }
                        }
                    }

                    if (Log.isLoggable(TAG, Log.DEBUG)) {
                        double rms = Math.sqrt(energy / count);
                        Log.d(TAG, "Mic frame rms=" + rms);
                    }
                }
            } catch (Throwable error) {
                if (active) {
                    Log.e(TAG, "Audio loop failed; scheduling a bounded microphone restart", error);
                    scheduleAudioRestart(error);
                }
            }
        }, "SHIVAM-Offline-KWS");

        audioThread.start();
    }

    private void wake() {
        if (!active) return;
        active = false;

        stopAudio();

        Intent intent = new Intent(this, MainActivity.class);
        intent.setAction("com.openjarvis.app.SHIVAM_WAKE");
        intent.addFlags(
            Intent.FLAG_ACTIVITY_NEW_TASK |
            Intent.FLAG_ACTIVITY_SINGLE_TOP |
            Intent.FLAG_ACTIVITY_CLEAR_TOP
        );

        PendingIntent openShivam = PendingIntent.getActivity(
            this, 7403, intent,
            PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
        );

        // Always post a silent lock-screen notification. If Android blocks the
        // background launch, the user can open SHIVAM from this notification.
        showWakeFallbackNotification(openShivam);

        try {
            if (Build.VERSION.SDK_INT >= 34) {
                // Android 14+: explicitly opt this app's PendingIntent into
                // its permitted background-activity-launch privileges.
                ActivityOptions options = ActivityOptions.makeBasic();
                options.setPendingIntentBackgroundActivityStartMode(
                    ActivityOptions.MODE_BACKGROUND_ACTIVITY_START_ALLOWED
                );
                openShivam.send(this, 0, null, null, null, null, options.toBundle());
            } else {
                openShivam.send();
            }
        } catch (Exception e) {
            // The fallback notification remains available on the lock screen.
            Log.w(TAG, "Direct wake launch was blocked; fallback notification remains", e);
        }

        stopForeground(true);
        stopSelf();
    }

    private void showWakeFallbackNotification(PendingIntent openShivam) {
        if (Build.VERSION.SDK_INT >= 33
                && checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS)
                    != PackageManager.PERMISSION_GRANTED) {
            Log.w(TAG, "Notification permission unavailable; cannot show lock-screen fallback");
            return;
        }

        Notification.Builder builder = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
            ? new Notification.Builder(this, "shivam_wake_alert")
            : new Notification.Builder(this);

        Notification notification = builder
            .setContentTitle("SHIVAM जागा झाला")
            .setContentText("SHIVAM उघडण्यासाठी येथे स्पर्श करा.")
            .setSmallIcon(android.R.drawable.ic_btn_speak_now)
            .setCategory(Notification.CATEGORY_REMINDER)
            .setVisibility(Notification.VISIBILITY_PUBLIC)
            .setContentIntent(openShivam)
            .setAutoCancel(true)
            .setOngoing(false)
            .setPriority(Notification.PRIORITY_HIGH)
            .build();

        NotificationManager manager = getSystemService(NotificationManager.class);
        if (manager != null && manager.areNotificationsEnabled()) {
            manager.notify(7403, notification);
        }
    }

    private void scheduleAudioRestart(Throwable cause) {
        if (audioRestartScheduled) return;
        active = false;
        setWakeState("error", cause.getClass().getSimpleName() + ": " + cause.getMessage());
        stopAudio();
        releaseEngine();

        audioRestartAttempts++;
        if (audioRestartAttempts > MAX_AUDIO_RESTART_ATTEMPTS) {
            Log.e(TAG, "Microphone restart limit reached; leaving the diagnostic state visible");
            if (wakeLock != null && wakeLock.isHeld()) {
                wakeLock.release();
                wakeLock = null;
            }
            stopForeground(true);
            stopSelf();
            return;
        }

        audioRestartScheduled = true;
        long delayMs = 1500L * audioRestartAttempts;
        handler.postDelayed(() -> {
            audioRestartScheduled = false;
            boolean enabled = getSharedPreferences("shivam_wake_word", MODE_PRIVATE)
                    .getBoolean("enabled", false);
            if (!enabled || shuttingDown || checkSelfPermission(android.Manifest.permission.RECORD_AUDIO)
                    != PackageManager.PERMISSION_GRANTED) {
                stopSelf();
                return;
            }
            if (initializing) return;
            initializing = true;
            new Thread(() -> {
                try {
                    setWakeState("starting", "");
                    initializeEngine();
                    if (shuttingDown) {
                        releaseEngine();
                        return;
                    }
                    active = true;
                    startAudioLoop();
                    Log.i(TAG, "Microphone restart attempt " + audioRestartAttempts + " started");
                } catch (Throwable restartError) {
                    Log.e(TAG, "Microphone restart attempt failed", restartError);
                    scheduleAudioRestart(restartError);
                } finally {
                    initializing = false;
                }
            }, "SHIVAM-KWS-Restart").start();
        }, delayMs);
    }

    private void setWakeState(String state, String error) {
        // Persist each stage and process memory before native initialization continues.
        Runtime runtime = Runtime.getRuntime();
        long heapUsedMb = (runtime.totalMemory() - runtime.freeMemory()) / (1024L * 1024L);
        long heapMaxMb = runtime.maxMemory() / (1024L * 1024L);
        long pssMb = -1L;
        try { pssMb = android.os.Debug.getPss() / 1024L; } catch (Throwable ignored) {}
        getSharedPreferences("shivam_wake_word", MODE_PRIVATE).edit()
            .putString("state", state)
            .putString("last_error", error == null ? "" : error)
            .putLong("state_updated_at", System.currentTimeMillis())
            .putLong("heap_used_mb", heapUsedMb)
            .putLong("heap_max_mb", heapMaxMb)
            .putLong("process_pss_mb", pssMb)
            .commit();
        Log.i(TAG, "Wake state: " + state + " heap=" + heapUsedMb + "/" + heapMaxMb
                + "MB pss=" + pssMb + "MB"
                + (error == null || error.isEmpty() ? "" : " / " + error));
        // Main app and KWS now run in separate Android processes. SharedPreferences
        // caches are not cross-process synchronized; publish each state transition
        // so the app process can update its own cache before polling status.
        Intent stateIntent = new Intent("com.openjarvis.app.WAKE_STATE_CHANGED");
        stateIntent.setPackage(getPackageName());
        stateIntent.putExtra("state", state);
        stateIntent.putExtra("error", error == null ? "" : error);
        stateIntent.putExtra("updatedAt", System.currentTimeMillis());
        stateIntent.putExtra("heapUsedMb", heapUsedMb);
        stateIntent.putExtra("heapMaxMb", heapMaxMb);
        stateIntent.putExtra("pssMb", pssMb);
        sendBroadcast(stateIntent);
    }

    private void releaseEngine() {
        if (stream != null) {
            try { stream.release(); } catch (Throwable ignored) {}
            stream = null;
        }
        if (spotter != null) {
            try { spotter.release(); } catch (Throwable ignored) {}
            spotter = null;
        }
    }

    private void stopAudio() {
        AudioRecord current = recorder;
        recorder = null;

        Thread worker = audioThread;
        audioThread = null;

        if (worker != null && worker != Thread.currentThread()) {
            worker.interrupt();
        }

        if (current != null) {
            try {
                if (current.getRecordingState() == AudioRecord.RECORDSTATE_RECORDING) {
                    current.stop();
                }
            } catch (Exception ignored) {}
            try { current.release(); } catch (Exception ignored) {}
        }

        if (worker != null && worker != Thread.currentThread()) {
            try {
                worker.join(1000);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        }
    }

    @Override
    public void onDestroy() {
        handler.removeCallbacksAndMessages(null);
        audioRestartScheduled = false;
        shuttingDown = true;
        initializing = false;
        active = false;
        stopAudio();

        releaseEngine();
        android.content.SharedPreferences diagnostics =
                getSharedPreferences("shivam_wake_word", MODE_PRIVATE);
        String finalState = diagnostics.getString("state", "");
        // Preserve the last completed startup stage for native-crash diagnosis.
        diagnostics.edit()
                .putString("service_destroyed_after_state", finalState)
                .putLong("service_destroyed_at", System.currentTimeMillis())
                .commit();
        Log.w(TAG, "Wake service destroyed after state=" + finalState);
        if (wakeLock != null && wakeLock.isHeld()) {
            wakeLock.release();
            wakeLock = null;
        }

        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
