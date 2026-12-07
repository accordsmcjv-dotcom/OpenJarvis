package com.shivam.assistant.net;

import android.content.Context;
import android.media.MediaPlayer;
import android.os.Handler;
import android.os.Looper;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.json.JSONObject;

/** ElevenLabs Marathi speech playback using the user's selected Swapnil J voice. */
public final class ElevenLabsSpeechClient {
    public static final String VOICE_ID = "sY45IbgHsqwL3lqU9fLk";
    public static final String VOICE_NAME = "Swapnil J - Marathi Podcast Host";
    public interface Result { void done(String error); }
    private static final ExecutorService IO=Executors.newSingleThreadExecutor();
    private static final Handler MAIN=new Handler(Looper.getMainLooper());
    private static MediaPlayer player;
    private static File currentAudio;
    private ElevenLabsSpeechClient(){}
    public static void validateApiKey(String apiKey) {
        if(apiKey==null||apiKey.trim().isEmpty()||apiKey.trim().length()>512)
            throw new IllegalArgumentException("ElevenLabs API Key अवैध आहे.");
    }
    public static String normalizeText(String text) {
        if(text==null||text.trim().isEmpty())throw new IllegalArgumentException("बोलण्यासाठी मजकूर उपलब्ध नाही.");
        String spoken=text.trim();
        return spoken.length()>4500?spoken.substring(0,4500):spoken;
    }

    public static void speak(Context context,String apiKey,String text,Result callback) {
        final Context app=context.getApplicationContext();
        IO.execute(()->{
            HttpURLConnection connection=null; File audio=null;
            try {
                validateApiKey(apiKey);
                String spoken=normalizeText(text);
                URL url=new URL("https://api.elevenlabs.io/v1/text-to-speech/"+VOICE_ID+"?output_format=mp3_44100_128");
                connection=(HttpURLConnection)url.openConnection();connection.setRequestMethod("POST");
                connection.setConnectTimeout(15000);connection.setReadTimeout(60000);connection.setDoOutput(true);
                connection.setRequestProperty("Content-Type","application/json");connection.setRequestProperty("Accept","audio/mpeg");connection.setRequestProperty("xi-api-key",apiKey.trim());
                JSONObject body=new JSONObject().put("text",spoken).put("model_id","eleven_multilingual_v2")
                    .put("voice_settings",new JSONObject().put("stability",0.55).put("similarity_boost",0.82).put("speed",1.0));
                try(OutputStream out=connection.getOutputStream()){out.write(body.toString().getBytes(StandardCharsets.UTF_8));}
                int status=connection.getResponseCode();
                if(status<200||status>=300){
                    String message="ElevenLabs HTTP "+status;
                    InputStream err=connection.getErrorStream();
                    if(err!=null)try(InputStream in=err){byte[] b=new byte[2048];int n=in.read(b);if(n>0)message=new String(b,0,n,StandardCharsets.UTF_8);}
                    throw new Exception(message);
                }
                String contentType=connection.getContentType();
                if(!isAudioContentType(contentType))throw new Exception("ElevenLabs कडून ऑडिओऐवजी अवैध प्रतिसाद मिळाला.");
                audio=File.createTempFile("shivam-swapnil-", ".mp3",app.getCacheDir());
                try(InputStream in=connection.getInputStream();FileOutputStream out=new FileOutputStream(audio)){
                    byte[] buffer=new byte[8192];int n;while((n=in.read(buffer))!=-1)out.write(buffer,0,n);
                }
                if(audio.length()<1000)throw new Exception("ElevenLabs कडून वैध ऑडिओ मिळाला नाही.");
                File ready=audio;
                MAIN.post(()->{
                    try {
                        stop();
                        player=new MediaPlayer();
                        currentAudio=ready;
                        player.setDataSource(ready.getAbsolutePath());
                        player.setOnCompletionListener(mp->{mp.release();if(player==mp)player=null;if(currentAudio==ready)currentAudio=null;ready.delete();});
                        player.setOnErrorListener((mp,what,extra)->{mp.release();if(player==mp)player=null;if(currentAudio==ready)currentAudio=null;ready.delete();if(callback!=null)callback.done("ऑडिओ प्ले करता आला नाही.");return true;});
                        player.setOnPreparedListener(mp->{mp.start();if(callback!=null)callback.done(null);});
                        player.prepareAsync();
                    }catch(Exception e){if(currentAudio==ready)currentAudio=null;ready.delete();if(callback!=null)callback.done(e.getMessage());}
                });
                audio=null;
            }catch(Exception e){String error=e.getMessage()==null?"आवाज तयार करता आला नाही.":e.getMessage();MAIN.post(()->{if(callback!=null)callback.done(error);});}
            finally{if(connection!=null)connection.disconnect();if(audio!=null)audio.delete();}
        });
    }
    public static boolean isAudioContentType(String contentType) {
        return contentType!=null&&contentType.toLowerCase(java.util.Locale.ROOT).startsWith("audio/");
    }
    public static void stop(){
        if(player!=null){try{if(player.isPlaying())player.stop();}catch(Exception ignored){}player.release();player=null;}
        File old=currentAudio;currentAudio=null;if(old!=null)old.delete();
    }
}
