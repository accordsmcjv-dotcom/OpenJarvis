package com.shivam.assistant.wake;

/**
 * Contract for the newly trained SHIVAM keyword model.
 * A real model adapter must be supplied before the microphone loop can be enabled.
 * The legacy Sherpa/KWS model and its assets are intentionally not referenced.
 */
public interface KeywordModel extends AutoCloseable {
    /** Return a calibrated confidence score for the current PCM frame (16 kHz mono). */
    float score(short[] pcm, int validSamples);
    /** Explicitly reports whether the new model/runtime has been loaded and calibrated. */
    boolean isReady();
    @Override void close();
}
