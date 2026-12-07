package com.shivam.assistant.net;

import android.os.Handler;
import android.os.Looper;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Direct Gemini HTTPS chat. API key is sent in a header, never in URL or logs. */
public final class GeminiClient {
    public interface Result { void done(String answer,String error); }
    private static final ExecutorService IO=Executors.newSingleThreadExecutor();
    private static final Handler MAIN=new Handler(Looper.getMainLooper());
    public static final String MODEL_ID="gemini-3.8-flash";
    private GeminiClient(){}
    public static void validateApiKey(String key) {
        if(key==null||key.trim().length()<8||key.trim().length()>512)
            throw new IllegalArgumentException("Gemini API Key अवैध आहे.");
    }
    public static void validateChatRequest(String key,String prompt) {
        validateApiKey(key);
        if(prompt==null||prompt.trim().isEmpty()||prompt.trim().length()>12000)
            throw new IllegalArgumentException("प्रश्न रिकामा किंवा १२,००० अक्षरांपेक्षा मोठा आहे.");
    }
    public static final class Turn {
        public final String role,text;
        public Turn(String role,String text){this.role=role;this.text=text;}
    }
    /** Runs one locally configured agent using its private instructions and recent stored turns. */
    public static void sendAgent(String key,String instructions,List<Turn> history,Result callback) {
        if(callback==null)return;
        IO.execute(()->{
            HttpURLConnection c=null;
            try {
                validateApiKey(key);
                if(instructions==null||instructions.trim().length()<10||instructions.length()>4000)throw new Exception("Agent सूचना अवैध आहेत.");
                if(history==null||history.isEmpty()||history.size()>30)throw new Exception("संवाद इतिहास अवैध आहे.");
                URL u=new URL("https://generativelanguage.googleapis.com/v1beta/models/"+MODEL_ID+":generateContent");
                c=(HttpURLConnection)u.openConnection();c.setRequestMethod("POST");c.setConnectTimeout(15000);c.setReadTimeout(45000);c.setDoOutput(true);
                c.setRequestProperty("Content-Type","application/json");c.setRequestProperty("x-goog-api-key",key.trim());
                JSONArray contents=new JSONArray();
                for(Turn turn:history){
                    if(turn==null||(!"user".equals(turn.role)&&!"model".equals(turn.role))||turn.text==null||turn.text.trim().isEmpty())continue;
                    contents.put(new JSONObject().put("role",turn.role).put("parts",new JSONArray().put(new JSONObject().put("text",turn.text))));
                }
                if(contents.length()==0)throw new Exception("संवाद संदेश उपलब्ध नाही.");
                JSONObject system=new JSONObject().put("parts",new JSONArray().put(new JSONObject().put("text",
                    "तुम्ही SHIVAM मधील स्वतंत्र AI Agent आहात. नेहमी साध्या, आदरयुक्त मराठीत उत्तर द्या. खालील Agent सूचना पाळा.\n\n"+instructions.trim())));
                JSONObject body=new JSONObject().put("systemInstruction",system).put("contents",contents);
                try(OutputStream out=c.getOutputStream()){out.write(body.toString().getBytes(StandardCharsets.UTF_8));}
                int status=c.getResponseCode();InputStream in=status<400?c.getInputStream():c.getErrorStream();ByteArrayOutputStream bytes=new ByteArrayOutputStream();
                if(in!=null)try(InputStream stream=in){byte[] buf=new byte[4096];int n;while((n=stream.read(buf))>0&&bytes.size()<900000)bytes.write(buf,0,n);}
                JSONObject response=new JSONObject(bytes.toString("UTF-8"));
                if(status<200||status>=300)throw new Exception(response.optJSONObject("error")!=null?response.getJSONObject("error").optString("message","API त्रुटी"):"HTTP "+status);
                JSONArray candidates=response.optJSONArray("candidates");JSONArray parts=candidates!=null&&candidates.length()>0?candidates.getJSONObject(0).getJSONObject("content").optJSONArray("parts"):null;
                StringBuilder answer=new StringBuilder();
                if(parts!=null)for(int i=0;i<parts.length();i++){JSONObject p=parts.optJSONObject(i);if(p!=null)answer.append(p.optString("text",""));}
                if(answer.toString().trim().isEmpty())throw new Exception("Agent कडून मजकूर उत्तर मिळाले नाही.");
                String result=answer.toString();MAIN.post(()->callback.done(result,null));
            }catch(Exception e){String msg=e.getMessage()==null?"जोडणी अयशस्वी.":e.getMessage();MAIN.post(()->callback.done(null,msg));}
            finally{if(c!=null)c.disconnect();}
        });
    }

    public static void validateConversationHistory(List<Turn> history) {
        if(history==null||history.isEmpty()||history.size()>40)
            throw new IllegalArgumentException("संवाद इतिहास अवैध आहे.");
        int total=0;
        for(Turn turn:history){
            if(turn==null||(!"user".equals(turn.role)&&!"model".equals(turn.role))||
                turn.text==null||turn.text.trim().isEmpty()||turn.text.length()>12000)
                throw new IllegalArgumentException("संवाद इतिहासातील संदेश अवैध आहे.");
            total+=turn.text.length();
            if(total>24000)throw new IllegalArgumentException("मागील संवाद खूप मोठा आहे.");
        }
    }

    /** Sends the bounded local conversation so Gemini can answer with prior context. */
    public static void sendWithHistory(String key,List<Turn> history,Result callback) {
        if(callback==null)return;
        IO.execute(()->{
            HttpURLConnection c=null;
            try {
                validateApiKey(key);
                validateConversationHistory(history);
                URL u=new URL("https://generativelanguage.googleapis.com/v1beta/models/"+MODEL_ID+":generateContent");
                c=(HttpURLConnection)u.openConnection();c.setRequestMethod("POST");
                c.setConnectTimeout(15000);c.setReadTimeout(45000);c.setDoOutput(true);
                c.setRequestProperty("Content-Type","application/json");c.setRequestProperty("x-goog-api-key",key.trim());
                JSONArray contents=new JSONArray();
                int start=Math.max(0,history.size()-16);
                for(int i=start;i<history.size();i++){
                    Turn turn=history.get(i);
                    contents.put(new JSONObject().put("role",turn.role)
                        .put("parts",new JSONArray().put(new JSONObject().put("text",turn.text))));
                }
                JSONObject system=new JSONObject().put("parts",new JSONArray().put(new JSONObject().put("text",
                    "तुम्ही SHIVAM आहात. वापरकर्त्याला साध्या, आदरयुक्त मराठीत उत्तर द्या. मागील संवादाचा संदर्भ घ्या; माहिती नसेल तर अंदाज लावू नका.")));
                JSONObject body=new JSONObject().put("systemInstruction",system).put("contents",contents);
                try(OutputStream out=c.getOutputStream()){out.write(body.toString().getBytes(StandardCharsets.UTF_8));}
                int status=c.getResponseCode();InputStream in=status<400?c.getInputStream():c.getErrorStream();
                ByteArrayOutputStream bytes=new ByteArrayOutputStream();
                if(in!=null)try(InputStream stream=in){byte[] buf=new byte[4096];int n;while((n=stream.read(buf))>0&&bytes.size()<900000)bytes.write(buf,0,n);}
                JSONObject response=new JSONObject(bytes.toString("UTF-8"));
                if(status<200||status>=300)throw new Exception(response.optJSONObject("error")!=null?response.getJSONObject("error").optString("message","API त्रुटी"):"HTTP "+status);
                JSONArray candidates=response.optJSONArray("candidates");
                JSONArray parts=candidates!=null&&candidates.length()>0?candidates.getJSONObject(0).getJSONObject("content").optJSONArray("parts"):null;
                StringBuilder answer=new StringBuilder();
                if(parts!=null)for(int i=0;i<parts.length();i++){JSONObject part=parts.optJSONObject(i);if(part!=null)answer.append(part.optString("text",""));}
                if(answer.toString().trim().isEmpty())throw new Exception("AI कडून मजकूर उत्तर मिळाले नाही.");
                String result=answer.toString();MAIN.post(()->callback.done(result,null));
            }catch(Exception e){String msg=e.getMessage()==null?"जोडणी अयशस्वी.":e.getMessage();MAIN.post(()->callback.done(null,msg));}
            finally{if(c!=null)c.disconnect();}
        });
    }

    public static void send(String key,String prompt,Result callback) {
        if(callback==null)return;
        IO.execute(()->{
            HttpURLConnection c=null;
            try {
                validateChatRequest(key,prompt);
                URL u=new URL("https://generativelanguage.googleapis.com/v1beta/models/"+MODEL_ID+":generateContent");
                c=(HttpURLConnection)u.openConnection(); c.setRequestMethod("POST");
                c.setConnectTimeout(15000); c.setReadTimeout(45000); c.setDoOutput(true);
                c.setRequestProperty("Content-Type","application/json"); c.setRequestProperty("x-goog-api-key",key.trim());
                JSONObject part=new JSONObject().put("text","तुम्ही SHIVAM आहात. वापरकर्त्याला साध्या, आदरयुक्त मराठीत उत्तर द्या.\n\n"+prompt);
                JSONObject body=new JSONObject().put("contents",new JSONArray().put(new JSONObject().put("parts",new JSONArray().put(part))));
                try(OutputStream out=c.getOutputStream()){out.write(body.toString().getBytes(StandardCharsets.UTF_8));}
                int status=c.getResponseCode(); InputStream in=status<400?c.getInputStream():c.getErrorStream();
                ByteArrayOutputStream bytes=new ByteArrayOutputStream();
                if(in!=null)try(InputStream stream=in){byte[] buf=new byte[4096];int n;while((n=stream.read(buf))>0&&bytes.size()<900000)bytes.write(buf,0,n);}
                JSONObject response=new JSONObject(bytes.toString("UTF-8"));
                if(status<200||status>=300)throw new Exception(response.optJSONObject("error")!=null?response.getJSONObject("error").optString("message","API त्रुटी"):("HTTP "+status));
                JSONArray candidates=response.optJSONArray("candidates");
                String answer=candidates!=null&&candidates.length()>0?candidates.getJSONObject(0).getJSONObject("content").getJSONArray("parts").getJSONObject(0).optString("text",""): "";
                if(answer.trim().isEmpty())throw new Exception("AI कडून मजकूर उत्तर मिळाले नाही.");
                MAIN.post(()->callback.done(answer,null));
            }catch(Exception e){String msg=e.getMessage()==null?"जोडणी अयशस्वी.":e.getMessage();MAIN.post(()->callback.done(null,msg));}
            finally{if(c!=null)c.disconnect();}
        });
    }
}