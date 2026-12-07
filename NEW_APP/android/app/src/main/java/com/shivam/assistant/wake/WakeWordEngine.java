package com.shivam.assistant.wake;

/**
 * Model-agnostic streaming coordinator for the fresh SHIVAM keyword detector.
 * It deliberately has no default threshold or bundled model: callers must
 * supply a calibrated model and threshold obtained from real validation.
 */
public final class WakeWordEngine implements AutoCloseable {
    public interface Listener {
        void onWakeDetected(float confidence);
        void onStateChanged(WakeState state);
        void onError(String detail);
    }

    private final KeywordModel model;
    private final Listener listener;
    private final float calibratedThreshold;
    private final long cooldownMs;
    private volatile boolean running;
    private boolean closed;
    private long lastDetectionAt;

    public WakeWordEngine(KeywordModel model, Listener listener,
                          float calibratedThreshold, long cooldownMs) {
        if (model == null || listener == null) throw new IllegalArgumentException("Model and listener required");
        if (!Float.isFinite(calibratedThreshold) || calibratedThreshold <= 0f || calibratedThreshold > 1f) {
            throw new IllegalArgumentException("A validated threshold between 0 and 1 is required");
        }
        if (cooldownMs < 0) throw new IllegalArgumentException("Cooldown cannot be negative");
        this.model = model;
        this.listener = listener;
        this.calibratedThreshold = calibratedThreshold;
        this.cooldownMs = cooldownMs;
    }

    public synchronized boolean start() {
        if (closed) {
            listener.onStateChanged(WakeState.ERROR);
            listener.onError("बंद केलेली शब्द-ओळख प्रक्रिया पुन्हा सुरू करता येत नाही.");
            return false;
        }
        if (running) return true;
        if (!model.isReady()) {
            listener.onStateChanged(WakeState.MODEL_REQUIRED);
            listener.onError("नवीन SHIVAM शब्द-ओळख मॉडेल अद्याप तयार नाही.");
            return false;
        }
        running = true;
        listener.onStateChanged(WakeState.LISTENING);
        return true;
    }

    /** Called with successive 16 kHz mono PCM frames from WakeAudioSource. */
    public synchronized void accept(short[] pcm, int validSamples) {
        if (!running || closed || pcm == null || validSamples <= 0 || validSamples > pcm.length) return;
        try {
            float confidence = model.score(pcm, validSamples);
            if (!Float.isFinite(confidence)) return;
            long now = System.currentTimeMillis();
            if (confidence >= calibratedThreshold && now - lastDetectionAt >= cooldownMs) {
                lastDetectionAt = now;
                listener.onWakeDetected(confidence);
            }
        } catch (RuntimeException error) {
            running = false;
            listener.onStateChanged(WakeState.ERROR);
            listener.onError("शब्द-ओळख प्रक्रियेत त्रुटी आली.");
        }
    }

    public synchronized void stop() {
        running = false;
        listener.onStateChanged(WakeState.OFF);
    }

    public boolean isRunning() { return running; }

    @Override public synchronized void close() {
        if (closed) return;
        stop();
        closed = true;
        try { model.close(); } catch (Exception ignored) {}
    }
}
