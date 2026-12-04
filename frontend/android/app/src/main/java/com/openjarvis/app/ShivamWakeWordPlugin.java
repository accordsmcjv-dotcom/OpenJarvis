package com.openjarvis.app;

import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;

import androidx.core.content.ContextCompat;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

import java.util.ArrayList;
import java.util.Locale;

@CapacitorPlugin(name = "ShivamWakeWord")
public class ShivamWakeWordPlugin extends Plugin {
    private SpeechRecognizer commandRecognizer;
    private final Handler commandHandler = new Handler(Looper.getMainLooper());
    private PluginCall activeCommandCall;
    private final Runnable commandTimeout = () -> {
        PluginCall pending = activeCommandCall;
        releaseCommandRecognizer();
        if (pending != null) pending.reject("आवाज ओळखण्यासाठी वेळ संपला. पुन्हा प्रयत्न करा.");
    };

    @PluginMethod
    public void startListening(PluginCall call) {
        if (getContext().checkSelfPermission(android.Manifest.permission.RECORD_AUDIO)
                != PackageManager.PERMISSION_GRANTED) {
            call.reject("मायक्रोफोनची परवानगी उपलब्ध नाही.");
            return;
        }

        android.content.SharedPreferences prefs = getContext()
                .getSharedPreferences("shivam_wake_word", android.content.Context.MODE_PRIVATE);
        prefs.edit().putBoolean("enabled", true).apply();

        // Do not report success merely because Android accepted the service intent.
        // Wait until AudioRecord is actually recording, or return the startup error.
        String currentState = prefs.getString("state", "");
        if (!"listening".equals(currentState)) {
            prefs.edit().putString("state", "starting").putString("last_error", "").apply();
        }

        Intent intent = new Intent(getContext(), ShivamWakeWordService.class);
        intent.setAction(ShivamWakeWordService.ACTION_START);
        try {
            ContextCompat.startForegroundService(getContext(), intent);
            call.setKeepAlive(true);
            waitForWakeService(call, prefs, System.currentTimeMillis() + 12000L);
        } catch (Exception e) {
            prefs.edit().putBoolean("enabled", false)
                    .putString("state", "error")
                    .putString("last_error", e.getClass().getSimpleName() + ": " + e.getMessage())
                    .apply();
            call.reject("SHIVAM ची ऐकण्याची सेवा सुरू झाली नाही: " + e.getMessage());
        }
    }

    private void waitForWakeService(PluginCall call,
            android.content.SharedPreferences prefs, long deadline) {
        commandHandler.postDelayed(new Runnable() {
            @Override public void run() {
                if (!call.isKeptAlive()) {
                    // PluginCall may be resolved/rejected by the host already.
                    return;
                }
                String state = prefs.getString("state", "");
                if ("listening".equals(state)) {
                    JSObject result = new JSObject();
                    result.put("state", state);
                    call.setKeepAlive(false);
                    call.resolve(result);
                    return;
                }
                if ("error".equals(state)) {
                    call.setKeepAlive(false);
                    call.reject("SHIVAM ची ऐकण्याची सेवा सुरू झाली नाही: "
                            + prefs.getString("last_error", "अज्ञात त्रुटी"));
                    return;
                }
                if (System.currentTimeMillis() >= deadline) {
                    call.setKeepAlive(false);
                    call.reject("SHIVAM ची मायक्रोफोन सेवा सुरू होण्यास वेळ लागला. स्थिती: " + state);
                    return;
                }
                commandHandler.postDelayed(this, 150L);
            }
        }, 150L);
    }

    @PluginMethod
    public void getWakeWordStatus(PluginCall call) {
        android.content.SharedPreferences prefs = getContext()
                .getSharedPreferences("shivam_wake_word", android.content.Context.MODE_PRIVATE);
        JSObject result = new JSObject();
        result.put("enabled", prefs.getBoolean("enabled", true));
        result.put("state", prefs.getString("state", "unknown"));
        result.put("error", prefs.getString("last_error", ""));
        result.put("updatedAt", prefs.getLong("state_updated_at", 0L));
        call.resolve(result);
    }

    @PluginMethod
    public void stopListening(PluginCall call) {
        getContext().getSharedPreferences("shivam_wake_word", android.content.Context.MODE_PRIVATE)
                .edit().putBoolean("enabled", false).apply();
        getContext().stopService(new Intent(getContext(), ShivamWakeWordService.class));
        call.resolve();
    }

    // Use Android's native SpeechRecognizer for Marathi command capture.
    // Android System WebView does not consistently expose Web Speech API.
    @PluginMethod
    public void recognizeSpeech(PluginCall call) {
        if (getContext().checkSelfPermission(android.Manifest.permission.RECORD_AUDIO)
                != PackageManager.PERMISSION_GRANTED) {
            call.reject("Microphone permission is required");
            return;
        }
        if (!SpeechRecognizer.isRecognitionAvailable(getContext())) {
            call.reject("Android speech recognition service is unavailable");
            return;
        }

        getActivity().runOnUiThread(() -> {
            PluginCall previousCall = activeCommandCall;
            destroyCommandRecognizer();
            if (previousCall != null) {
                previousCall.reject("नवीन आवाज विनंती सुरू झाली.");
            }
            activeCommandCall = call;
            commandHandler.postDelayed(commandTimeout, 15000L);
            startCommandRecognition(call,
                    Build.VERSION.SDK_INT >= Build.VERSION_CODES.S
                            && SpeechRecognizer.isOnDeviceRecognitionAvailable(getContext()));
        });
    }

    private void startCommandRecognition(PluginCall call, boolean preferOnDevice) {
        try {
            commandRecognizer = preferOnDevice
                    ? SpeechRecognizer.createOnDeviceSpeechRecognizer(getContext())
                    : SpeechRecognizer.createSpeechRecognizer(getContext());
            commandRecognizer.setRecognitionListener(new RecognitionListener() {
                @Override public void onReadyForSpeech(Bundle params) {}
                @Override public void onBeginningOfSpeech() {}
                @Override public void onRmsChanged(float rmsdB) {}
                @Override public void onBufferReceived(byte[] buffer) {}
                @Override public void onEndOfSpeech() {}
                @Override public void onPartialResults(Bundle partialResults) {}
                @Override public void onEvent(int eventType, Bundle params) {}

                @Override
                public void onResults(Bundle results) {
                    ArrayList<String> matches = results.getStringArrayList(
                            SpeechRecognizer.RESULTS_RECOGNITION);
                    String transcript = matches == null || matches.isEmpty()
                            ? "" : matches.get(0).trim();
                    releaseCommandRecognizer();
                    if (transcript.isEmpty()) {
                        call.reject("आवाज समजला नाही. पुन्हा प्रयत्न करा.");
                        return;
                    }
                    JSObject response = new JSObject();
                    response.put("text", transcript);
                    call.resolve(response);
                }

                @Override
                public void onError(int error) {
                    if (preferOnDevice && activeCommandCall == call) {
                        SpeechRecognizer failed = commandRecognizer;
                        commandRecognizer = null;
                        if (failed != null) {
                            try { failed.destroy(); } catch (Exception ignored) {}
                        }
                        startCommandRecognition(call, false);
                        return;
                    }
                    releaseCommandRecognizer();
                    call.reject(speechErrorMessage(error));
                }
            });

            Intent request = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
            request.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,
                    RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
            request.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "mr-IN");
            request.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, "mr-IN");
            request.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false);
            if (Build.VERSION.SDK_INT >= 33) {
                request.putExtra(RecognizerIntent.EXTRA_BIASING_STRINGS,
                        new ArrayList<>(java.util.Arrays.asList(
                                "शिवम", "SHIVAM", "कॉल", "फोन", "व्हॉट्सॲप",
                                "यूट्यूब", "मेसेज", "हवामान", "बदनेरा", "अमरावती",
                                "श्रीरामपूर", "रिमाइंडर", "आठवण", "बॅटरी",
                                "youtube", "whatsapp", "google", "chrome",
                                "call", "phone", "message", "weather",
                                "reminder", "battery", "camera", "settings",
                                "open", "close", "start", "stop",
                                "ughad", "chalu kar", "suru kar", "band kar",
                                "lav", "lava", "gana", "gane", "bagh",
                                "aathav", "athav", "paus", "havaaman",
                                "berij", "gunakar", "bhagakar", "hishob"
                        )));
            }
            request.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1);
            commandRecognizer.startListening(request);
        } catch (Exception e) {
            if (preferOnDevice && activeCommandCall == call) {
                SpeechRecognizer failed = commandRecognizer;
                commandRecognizer = null;
                if (failed != null) {
                    try { failed.destroy(); } catch (Exception ignored) {}
                }
                startCommandRecognition(call, false);
            } else {
                releaseCommandRecognizer();
                call.reject("मराठी आवाज ओळख सुरू करता आली नाही: " + e.getMessage());
            }
        }
    }

    @PluginMethod
    public void stopSpeechRecognition(PluginCall call) {
        getActivity().runOnUiThread(() -> {
            if (commandRecognizer == null) {
                call.resolve();
                return;
            }
            try {
                commandRecognizer.stopListening();
                call.resolve();
            } catch (Exception e) {
                call.reject("आवाज ओळख थांबवता आली नाही: " + e.getMessage());
            }
        });
    }


    private String speechErrorMessage(int error) {
        switch (error) {
            case SpeechRecognizer.ERROR_AUDIO:
                return "मायक्रोफोनमधून आवाज मिळण्यात अडचण आली.";
            case SpeechRecognizer.ERROR_CLIENT:
                return "आवाज ओळखण्याची विनंती थांबली. पुन्हा प्रयत्न करा.";
            case SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS:
                return "मायक्रोफोनची परवानगी द्या.";
            case SpeechRecognizer.ERROR_NETWORK:
                return "इंटरनेट कनेक्शनमध्ये अडचण आली.";
            case SpeechRecognizer.ERROR_NETWORK_TIMEOUT:
                return "इंटरनेटचा प्रतिसाद मिळण्यास वेळ लागला.";
            case SpeechRecognizer.ERROR_NO_MATCH:
                return "तुमचे बोलणे समजले नाही. थोडे स्पष्ट बोला.";
            case SpeechRecognizer.ERROR_RECOGNIZER_BUSY:
                return "आवाज ओळखण्याची सेवा व्यस्त आहे. पुन्हा प्रयत्न करा.";
            case SpeechRecognizer.ERROR_SERVER:
                return "Speech Recognition सर्व्हरमध्ये अडचण आली.";
            case SpeechRecognizer.ERROR_SPEECH_TIMEOUT:
                return "आवाज ऐकू आला नाही. पुन्हा बोला.";
            default:
                return "मराठी आवाज ओळखता आला नाही. त्रुटी क्रमांक: " + error;
        }
    }

    private void destroyCommandRecognizer() {
        closeCommandRecognizer(true);
    }

    private void releaseCommandRecognizer() {
        closeCommandRecognizer(false);
    }

    private void closeCommandRecognizer(boolean cancel) {
        commandHandler.removeCallbacks(commandTimeout);
        activeCommandCall = null;
        SpeechRecognizer current = commandRecognizer;
        commandRecognizer = null;
        if (current != null) {
            if (cancel) {
                try { current.cancel(); } catch (Exception ignored) {}
            }
            try { current.destroy(); } catch (Exception ignored) {}
        }
    }

    @Override
    protected void handleOnDestroy() {
        PluginCall pending = activeCommandCall;
        destroyCommandRecognizer();
        if (pending != null) {
            pending.reject("SHIVAM आवाज सेवा बंद झाली.");
        }
        if (shivamTts != null) { shivamTts.stop(); shivamTts.shutdown(); shivamTts = null; }
        if (activeTtsCall != null) { activeTtsCall.reject("SHIVAM आवाज सेवा बंद झाली."); activeTtsCall = null; }
        super.handleOnDestroy();
    }

    private TextToSpeech shivamTts;
    private PluginCall activeTtsCall;
    private String activeUtteranceId;

    @PluginMethod
    public void speakText(PluginCall call) {
        getActivity().runOnUiThread(() -> {
            if (activeTtsCall != null) activeTtsCall.reject("मागील आवाज थांबवला.");
            if (shivamTts != null) shivamTts.stop();
            activeTtsCall = call;
            activeUtteranceId = call.getString("utteranceId", "shivam-" + System.currentTimeMillis());
            if (shivamTts == null) {
                shivamTts = new TextToSpeech(getContext(), status -> {
                    if (status != TextToSpeech.SUCCESS) {
                        PluginCall p = activeTtsCall; activeTtsCall = null;
                        if (p != null) p.reject("Android आवाज सेवा सुरू झाली नाही.");
                        return;
                    }
                    shivamTts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                        @Override public void onStart(String id) {}
                        @Override public void onDone(String id) {
                            getActivity().runOnUiThread(() -> {
                                if (activeTtsCall != null && id.equals(activeUtteranceId)) {
                                    activeTtsCall.resolve(); activeTtsCall = null;
                                }
                            });
                        }
                        @Override public void onError(String id) {
                            getActivity().runOnUiThread(() -> {
                                if (activeTtsCall != null && id.equals(activeUtteranceId)) {
                                    activeTtsCall.reject("मराठी आवाज तयार करताना त्रुटी आली.");
                                    activeTtsCall = null;
                                }
                            });
                        }
                    });
                    speakPendingText();
                });
            } else speakPendingText();
        });
    }

    private void speakPendingText() {
        PluginCall p = activeTtsCall;
        if (p == null || shivamTts == null) return;
        String text = p.getString("text", "");
        if (text.trim().isEmpty()) { activeTtsCall = null; p.reject("मजकूर उपलब्ध नाही."); return; }
        int lang = shivamTts.setLanguage(new Locale("mr", "IN"));
        if (lang == TextToSpeech.LANG_MISSING_DATA || lang == TextToSpeech.LANG_NOT_SUPPORTED) {
            activeTtsCall = null;
            p.reject("फोनमध्ये मराठी आवाज उपलब्ध नाही. Android सेटिंग्जमधून Marathi voice डाउनलोड करा.");
            return;
        }
        // Prefer an explicitly male-labelled Marathi voice when the installed TTS engine exposes one.
        // Android does not provide a standard gender field, so use conservative voice-name matching.
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
            android.speech.tts.Voice maleMarathiVoice = null;
            if (shivamTts.getVoices() != null) {
                for (android.speech.tts.Voice voice : shivamTts.getVoices()) {
                    Locale voiceLocale = voice.getLocale();
                    String voiceName = voice.getName() == null ? "" : voice.getName().toLowerCase(Locale.ROOT);
                    boolean isMarathi = "mr".equalsIgnoreCase(voiceLocale.getLanguage())
                            && ("IN".equalsIgnoreCase(voiceLocale.getCountry()) || voiceLocale.getCountry().isEmpty());
                    boolean explicitlyMale = voiceName.contains("male")
                            || voiceName.contains("manohar")
                            || voiceName.contains("masculine");
                    if (isMarathi && explicitlyMale && !voice.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED)) {
                        maleMarathiVoice = voice;
                        break;
                    }
                }
            }
            if (maleMarathiVoice != null) {
                shivamTts.setVoice(maleMarathiVoice);
                shivamTts.setPitch(1.0f);
            } else {
                // No gender metadata is exposed by Android; use a slightly deeper pitch
                // rather than claiming an unverified female/male voice selection.
                shivamTts.setPitch(0.85f);
            }
        }
        shivamTts.setSpeechRate(0.95f);
        if (shivamTts.speak(text, TextToSpeech.QUEUE_FLUSH, null, activeUtteranceId) == TextToSpeech.ERROR) {
            activeTtsCall = null; p.reject("मराठी आवाज सुरू करता आला नाही.");
        }
    }

    @PluginMethod
    public void stopSpeaking(PluginCall call) {
        getActivity().runOnUiThread(() -> {
            if (shivamTts != null) shivamTts.stop();
            if (activeTtsCall != null) { activeTtsCall.resolve(); activeTtsCall = null; }
            call.resolve();
        });
    }
}
