package com.shivam.assistant.wake;

import android.Manifest;
import android.content.Context;
import android.content.pm.PackageManager;
import android.media.AudioFormat;
import android.media.AudioRecord;
import android.media.MediaRecorder;


/**
 * Fresh, silent PCM source for the new keyword engine.
 * This class does not decide whether a wake word was spoken. It must only be
 * started by the future, permission-checked foreground service.
 */
public final class WakeAudioSource implements AutoCloseable {
    public interface FrameListener {
        void onFrame(short[] samples, int count);
        void onFailure(String stage, String detail);
    }

    public static final int SAMPLE_RATE = 16000;
    public static final int FRAME_SAMPLES = 512;

    private final Context context;
    private final FrameListener listener;
    private volatile boolean running;
    private AudioRecord recorder;
    private Thread worker;

    public WakeAudioSource(Context context, FrameListener listener) {
        this.context = context.getApplicationContext();
        this.listener = listener;
    }

    public synchronized void start() {
        if (running) return;
        if (worker != null && worker.isAlive()) {
            listener.onFailure("audio_busy", "मागील ऑडिओ प्रक्रिया अजून बंद होत आहे.");
            return;
        }
        if (context.checkSelfPermission(Manifest.permission.RECORD_AUDIO)
                != PackageManager.PERMISSION_GRANTED) {
            listener.onFailure("permission", "मायक्रोफोनची परवानगी उपलब्ध नाही.");
            return;
        }
        int minBuffer = AudioRecord.getMinBufferSize(SAMPLE_RATE,
                AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT);
        if (minBuffer <= 0) {
            listener.onFailure("audio_config", "या उपकरणावर १६ kHz ऑडिओ उपलब्ध नाही.");
            return;
        }
        int bufferBytes = Math.max(minBuffer, FRAME_SAMPLES * 2 * 4);
        AudioRecord candidate = null;
        try {
            candidate = new AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION,
                    SAMPLE_RATE, AudioFormat.CHANNEL_IN_MONO,
                    AudioFormat.ENCODING_PCM_16BIT, bufferBytes);
            if (candidate.getState() != AudioRecord.STATE_INITIALIZED) {
                candidate.release();
                listener.onFailure("audio_init", "मायक्रोफोन सुरू करता आला नाही.");
                return;
            }
            candidate.startRecording();
            if (candidate.getRecordingState() != AudioRecord.RECORDSTATE_RECORDING) {
                candidate.release();
                listener.onFailure("audio_start", "ऑडिओ रेकॉर्डिंग सुरू झाले नाही.");
                return;
            }
            recorder = candidate;
            running = true;
            worker = new Thread(this::readLoop, "shivam-new-wake-audio");
            worker.start();
        } catch (SecurityException error) {
            running = false;
            worker = null;
            releaseCandidate(candidate);
            listener.onFailure("permission", "Android ने मायक्रोफोन प्रवेश नाकारला.");
        } catch (Exception error) {
            running = false;
            worker = null;
            releaseCandidate(candidate);
            listener.onFailure("audio_init", "ऑडिओ प्रणाली सुरू करता आली नाही.");
        }
    }

    private void readLoop() {
        short[] frame = new short[FRAME_SAMPLES];
        try {
            while (running) {
                AudioRecord active = recorder;
                if (active == null) break;
                int count;
                try {
                    count = active.read(frame, 0, frame.length, AudioRecord.READ_BLOCKING);
                } catch (Exception error) {
                    if (running) listener.onFailure("audio_read", "मायक्रोफोनमधून आवाज वाचता आला नाही.");
                    break;
                }
                if (count > 0 && running) {
                    short[] copy = new short[count];
                    System.arraycopy(frame, 0, copy, 0, count);
                    listener.onFrame(copy, count);
                } else if (count < 0) {
                    if (running) listener.onFailure("audio_read", "ऑडिओ वाचन त्रुटी: " + count);
                    break;
                }
            }
        } catch (RuntimeException error) {
            if (running) listener.onFailure("audio_callback", "ऑडिओ प्रक्रिया करताना त्रुटी आली.");
        } finally {
            running = false;
            releaseRecorder();
            synchronized (this) {
                if (worker == Thread.currentThread()) worker = null;
            }
        }
    }

    public void stop() {
        final Thread old;
        synchronized (this) {
            running = false;
            releaseRecorder();
            old = worker;
        }
        // Never hold this object's monitor while joining: readLoop's finally
        // block also needs it to clear the worker reference.
        if (old != null && old != Thread.currentThread()) {
            old.interrupt();
            try { old.join(1000); } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        }
        synchronized (this) {
            if (worker == old && (old == null || !old.isAlive())) worker = null;
        }
    }

    private static void releaseCandidate(AudioRecord candidate) {
        if (candidate == null) return;
        try {
            if (candidate.getRecordingState() == AudioRecord.RECORDSTATE_RECORDING) {
                candidate.stop();
            }
        } catch (Exception ignored) {}
        try { candidate.release(); } catch (Exception ignored) {}
    }

    private synchronized void releaseRecorder() {
        AudioRecord old = recorder;
        recorder = null;
        if (old != null) {
            try { if (old.getRecordingState() == AudioRecord.RECORDSTATE_RECORDING) old.stop(); }
            catch (Exception ignored) {}
            try { old.release(); } catch (Exception ignored) {}
        }
    }

    public boolean isRunning() { return running; }
    @Override public void close() { stop(); }
}
