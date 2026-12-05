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
import android.media.MediaPlayer; import android.util.Base64; import android.security.keystore.KeyGenParameterSpec; import android.security.keystore.KeyProperties; import javax.crypto.Cipher; import javax.crypto.KeyGenerator; import javax.crypto.SecretKey; import javax.crypto.spec.GCMParameterSpec; import java.security.KeyStore; import java.net.HttpURLConnection; import java.net.URL; import java.io.File; import java.io.FileOutputStream; import java.io.InputStream; import java.io.OutputStream; import java.nio.charset.StandardCharsets; import java.util.concurrent.ExecutorService; import java.util.concurrent.Executors; import org.json.JSONObject;

@CapacitorPlugin(name = "ShivamWakeWord")
public class ShivamWakeWordPlugin extends Plugin {
 private static final String ELEVEN_ALIAS="shivam_elevenlabs_aes", ELEVEN_PREFS="shivam_elevenlabs_secure";
 private final ExecutorService ttsExecutor=Executors.newSingleThreadExecutor(); private MediaPlayer cloudPlayer;
    private SpeechRecognizer commandRecognizer;
    private final Handler commandHandler = new Handler(Looper.getMainLooper());
    private PluginCall activeCommandCall;
    private android.content.BroadcastReceiver wakeStateReceiver;

    private void registerWakeStateReceiver() {
        if (wakeStateReceiver != null) return;
        wakeStateReceiver = new android.content.BroadcastReceiver() {
            @Override public void onReceive(android.content.Context context, Intent intent) {
                android.content.SharedPreferences prefs = context.getSharedPreferences(
                        "shivam_wake_word", android.content.Context.MODE_PRIVATE);
                prefs.edit()
                    .putString("state", intent.getStringExtra("state"))
                    .putString("last_error", intent.getStringExtra("error"))
                    .putLong("state_updated_at", intent.getLongExtra("updatedAt", System.currentTimeMillis()))
                    .putLong("heap_used_mb", intent.getLongExtra("heapUsedMb", -1L))
                    .putLong("heap_max_mb", intent.getLongExtra("heapMaxMb", -1L))
                    .putLong("process_pss_mb", intent.getLongExtra("pssMb", -1L))
                    .commit();
            }
        };
        android.content.IntentFilter filter =
                new android.content.IntentFilter("com.openjarvis.app.WAKE_STATE_CHANGED");
        if (Build.VERSION.SDK_INT >= 33) {
            getContext().registerReceiver(wakeStateReceiver, filter,
                    android.content.Context.RECEIVER_NOT_EXPORTED);
        } else {
            getContext().registerReceiver(wakeStateReceiver, filter);
        }
    }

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
        // Subscribe before starting the isolated :wakeword process. Its status
        // broadcasts synchronize this process's SharedPreferences cache.
        registerWakeStateReceiver();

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
            // Keep the user's always-on Wake Word preference enabled even when
            // Android temporarily refuses to launch a previously-crashed :wakeword
            // process ("process is bad"). Disabling it here made one transient
            // native-process failure permanently turn Wake Word off.
            prefs.edit().putBoolean("enabled", true)
                    .putString("state", "error")
                    .putString("last_error", e.getClass().getSimpleName() + ": " + e.getMessage())
                    .putLong("state_updated_at", System.currentTimeMillis())
                    .commit();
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
        result.put("heapUsedMb", prefs.getLong("heap_used_mb", -1L));
        result.put("heapMaxMb", prefs.getLong("heap_max_mb", -1L));
        result.put("pssMb", prefs.getLong("process_pss_mb", -1L));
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
    public void getSpeechRecognitionStatus(PluginCall call) {
        JSObject result = new JSObject();
        result.put("available", SpeechRecognizer.isRecognitionAvailable(getContext()));
        call.resolve(result);
    }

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

private SecretKey elevenKey() throws Exception { KeyStore ks=KeyStore.getInstance("AndroidKeyStore"); ks.load(null); if(ks.containsAlias(ELEVEN_ALIAS)) return ((KeyStore.SecretKeyEntry)ks.getEntry(ELEVEN_ALIAS,null)).getSecretKey(); KeyGenerator kg=KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,"AndroidKeyStore"); kg.init(new KeyGenParameterSpec.Builder(ELEVEN_ALIAS,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT).setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).setRandomizedEncryptionRequired(true).build()); return kg.generateKey(); }
private String readElevenKey() throws Exception { android.content.SharedPreferences p=getContext().getSharedPreferences(ELEVEN_PREFS,0); String ct=p.getString("cipher",""),iv=p.getString("iv",""); if(ct.isEmpty()||iv.isEmpty())return ""; Cipher c=Cipher.getInstance("AES/GCM/NoPadding"); c.init(Cipher.DECRYPT_MODE,elevenKey(),new GCMParameterSpec(128,Base64.decode(iv,Base64.NO_WRAP))); return new String(c.doFinal(Base64.decode(ct,Base64.NO_WRAP)),StandardCharsets.UTF_8); }
@PluginMethod public void saveElevenLabsKey(PluginCall call){ String key=call.getString("key","").trim(); if(key.isEmpty()||key.length()>300){call.reject("ElevenLabs API Key आवश्यक आहे.");return;} try{Cipher c=Cipher.getInstance("AES/GCM/NoPadding");c.init(Cipher.ENCRYPT_MODE,elevenKey());byte[] enc=c.doFinal(key.getBytes(StandardCharsets.UTF_8));getContext().getSharedPreferences(ELEVEN_PREFS,0).edit().putString("cipher",Base64.encodeToString(enc,Base64.NO_WRAP)).putString("iv",Base64.encodeToString(c.getIV(),Base64.NO_WRAP)).apply();call.resolve();}catch(Exception e){call.reject("API Key सुरक्षित ठेवता आली नाही.");}}
@PluginMethod public void getElevenLabsKeyStatus(PluginCall call){try{JSObject r=new JSObject();r.put("configured",!readElevenKey().isEmpty());call.resolve(r);}catch(Exception e){call.reject("सुरक्षित API Key वाचता आली नाही.");}}
@PluginMethod public void removeElevenLabsKey(PluginCall call){getContext().getSharedPreferences(ELEVEN_PREFS,0).edit().clear().apply();call.resolve();}
private void fallbackToDeviceTts(PluginCall call, String text) {
    if (activeTtsCall != call) return;
    if (shivamTts != null) { speakPendingText(); return; }
    shivamTts = new TextToSpeech(getContext(), status -> {
        if (status != TextToSpeech.SUCCESS) {
            if (activeTtsCall == call) { activeTtsCall = null; call.reject("ElevenLabs उपलब्ध नाही आणि फोनचा मराठी आवाज सुरू झाला नाही."); }
            return;
        }
        shivamTts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
            @Override public void onStart(String id) {}
            @Override public void onDone(String id) {
                getActivity().runOnUiThread(() -> {
                    if (activeTtsCall == call && id.equals(activeUtteranceId)) {
                        activeTtsCall = null; call.resolve();
                    }
                });
            }
            @Override public void onError(String id) {
                getActivity().runOnUiThread(() -> {
                    if (activeTtsCall == call && id.equals(activeUtteranceId)) {
                        activeTtsCall = null; call.reject("फोनचा मराठी आवाज तयार करता आला नाही.");
                    }
                });
            }
        });
        speakPendingText();
    });
}

private void speakEleven(PluginCall call,String text,String key){ttsExecutor.execute(()->{HttpURLConnection conn=null;File file=null;try{conn=(HttpURLConnection)new URL("https://api.elevenlabs.io/v1/text-to-speech/sY45IbgHsqwL3lqU9fLk?output_format=mp3_44100_128").openConnection();conn.setRequestMethod("POST");conn.setConnectTimeout(15000);conn.setReadTimeout(45000);conn.setDoOutput(true);conn.setRequestProperty("xi-api-key",key);conn.setRequestProperty("Content-Type","application/json");conn.setRequestProperty("Accept","audio/mpeg");JSONObject b=new JSONObject().put("text",text).put("model_id","eleven_multilingual_v2").put("voice_settings",new JSONObject().put("stability",0.5).put("similarity_boost",0.8));try(OutputStream o=conn.getOutputStream()){o.write(b.toString().getBytes(StandardCharsets.UTF_8));}int code=conn.getResponseCode();if(code!=200)throw new Exception("ElevenLabs प्रतिसाद "+code);file=File.createTempFile("shivam-eleven-",".mp3",getContext().getCacheDir());try(InputStream in=conn.getInputStream();FileOutputStream out=new FileOutputStream(file)){byte[] buf=new byte[8192];int n;while((n=in.read(buf))!=-1)out.write(buf,0,n);}final File playable=file;getActivity().runOnUiThread(()->{try{if(cloudPlayer!=null){cloudPlayer.release();cloudPlayer=null;}cloudPlayer=new MediaPlayer();cloudPlayer.setDataSource(playable.getAbsolutePath());cloudPlayer.setOnPreparedListener(MediaPlayer::start);cloudPlayer.setOnCompletionListener(mp->{mp.release();cloudPlayer=null;playable.delete();if(activeTtsCall==call){activeTtsCall=null;call.resolve();}});cloudPlayer.setOnErrorListener((mp,w,e)->{mp.release();cloudPlayer=null;playable.delete();if(activeTtsCall==call){activeTtsCall=null;call.reject("ElevenLabs audio playback त्रुटी.");}return true;});cloudPlayer.prepareAsync();}catch(Exception e){playable.delete();if(activeTtsCall==call){activeTtsCall=null;call.reject("आवाज वाजवता आला नाही.");}}});}catch(Exception e){if(file!=null)file.delete();getActivity().runOnUiThread(()->{if(activeTtsCall==call){fallbackToDeviceTts(call,text);}});}finally{if(conn!=null)conn.disconnect();}});}

    @PluginMethod
    public void speakText(PluginCall call) {
        getActivity().runOnUiThread(() -> {
            if (activeTtsCall != null) activeTtsCall.reject("मागील आवाज थांबवला.");
            if (shivamTts != null) shivamTts.stop();
            activeTtsCall = call;
            activeUtteranceId = call.getString("utteranceId", "shivam-" + System.currentTimeMillis());
            try { String cloudKey=readElevenKey(); if(!cloudKey.isEmpty()){String cloudText=call.getString("text","").trim(); if(cloudText.isEmpty()){activeTtsCall=null;call.reject("मजकूर उपलब्ध नाही.");return;} speakEleven(call,cloudText,cloudKey);return;} } catch(Exception e){activeTtsCall=null;call.reject("ElevenLabs Key वाचता आली नाही.");return;}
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
            if (cloudPlayer != null) { cloudPlayer.stop(); cloudPlayer.release(); cloudPlayer=null; }
            if (activeTtsCall != null) { activeTtsCall.resolve(); activeTtsCall = null; }
            call.resolve();
        });
    }
}
