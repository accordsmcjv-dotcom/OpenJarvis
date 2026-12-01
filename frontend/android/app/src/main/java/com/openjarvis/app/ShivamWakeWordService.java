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
    private volatile AudioRecord recorder;
    private Thread audioThread;
    private KeywordSpotter spotter;
    private OnlineStream stream;
    private PowerManager.WakeLock wakeLock;
    private final Handler handler = new Handler(Looper.getMainLooper());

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
            getSystemService(NotificationManager.class).createNotificationChannel(channel);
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

        if (active) return START_STICKY;

        try {
            startForegroundServiceNotification();

            PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
            wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "SHIVAM:WakeWord");
            wakeLock.acquire();

            initializeEngine();
            active = true;
            startAudioLoop();
            Log.i(TAG, "Offline KWS started");
        } catch (Exception e) {
            Log.e(TAG, "KWS initialization failed", e);
            active = false;
            stopAudio();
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
        String dir = "sherpa-kws/sherpa-onnx-kws-zipformer-zh-en-3M-2025-12-20/";

        FeatureConfig featureConfig = new FeatureConfig(SAMPLE_RATE, 80, 0.0f);

        OnlineTransducerModelConfig transducer =
            new OnlineTransducerModelConfig(
                dir + "encoder-epoch-13-avg-2-chunk-16-left-64.int8.onnx",
                dir + "decoder-epoch-13-avg-2-chunk-16-left-64.onnx",
                dir + "joiner-epoch-13-avg-2-chunk-16-left-64.int8.onnx",
                null
            );

        OnlineModelConfig modelConfig = new OnlineModelConfig();
        modelConfig.setTransducer(transducer);
        modelConfig.setTokens(dir + "tokens.txt");
        modelConfig.setNumThreads(2);
        modelConfig.setDebug(false);
        modelConfig.setProvider("cpu");
        modelConfig.setModelingUnit("cjkchar");

        KeywordSpotterConfig config = new KeywordSpotterConfig();
        config.setFeatConfig(featureConfig);
        config.setModelConfig(modelConfig);
        config.setMaxActivePaths(4);
        config.setNumTrailingBlanks(1);
        config.setKeywordsScore(1.0f);
        config.setKeywordsThreshold(0.25f);
        config.setKeywordsFile(dir + "keywords.txt");

        spotter = new KeywordSpotter(getAssets(), config);
        stream = spotter.createStream("");
    }

    private void startAudioLoop() {
        int minBuffer = AudioRecord.getMinBufferSize(
            SAMPLE_RATE,
            AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT
        );

        if (minBuffer <= 0) {
            throw new IllegalStateException("Unsupported AudioRecord configuration: " + minBuffer);
        }

        int bufferSize = Math.max(minBuffer, FRAME_SIZE * 4);

        recorder = new AudioRecord(
            MediaRecorder.AudioSource.VOICE_RECOGNITION,
            SAMPLE_RATE,
            AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT,
            bufferSize
        );

        if (recorder.getState() != AudioRecord.STATE_INITIALIZED) {
            throw new IllegalStateException("AudioRecord initialization failed");
        }

        final AudioRecord audioInput = recorder;
        audioThread = new Thread(() -> {
            short[] pcm = new short[FRAME_SIZE];
            float[] samples = new float[FRAME_SIZE];

            try {
                audioInput.startRecording();

                while (active && !Thread.currentThread().isInterrupted()) {
                    if (recorder != audioInput) break;

                    int count = audioInput.read(pcm, 0, pcm.length, AudioRecord.READ_BLOCKING);
                    if (count <= 0) continue;

                    // AudioRecord may return fewer than FRAME_SIZE samples.
                    // Pass only the fresh samples; never decode stale tail values.
                    float[] freshSamples = new float[count];
                    for (int i = 0; i < count; i++) {
                        freshSamples[i] = pcm[i] / 32768.0f;
                    }

                    stream.acceptWaveform(freshSamples, SAMPLE_RATE);

                    while (spotter.isReady(stream)) {
                        spotter.decode(stream);
                    }

                    KeywordSpotterResult result = spotter.getResult(stream);
                    String keyword = result.getKeyword();

                    if (keyword != null &&
                        keyword.replace("@", "").trim().equalsIgnoreCase("SHIVAM")) {
                        Log.i(TAG, "Wake word detected: " + keyword);
                        spotter.reset(stream);
                        handler.post(this::wake);
                        return;
                    }
                }
            } catch (Exception e) {
                if (active) Log.e(TAG, "Audio loop failed", e);
                handler.post(this::stopSelf);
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

        try {
            startActivity(intent);
        } catch (Exception e) {
            Log.e(TAG, "Could not open SHIVAM", e);
        }

        stopForeground(true);
        stopSelf();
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
        active = false;
        stopAudio();

        if (stream != null) {
            try { stream.release(); } catch (Exception ignored) {}
            stream = null;
        }
        if (spotter != null) {
            try { spotter.release(); } catch (Exception ignored) {}
            spotter = null;
        }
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
