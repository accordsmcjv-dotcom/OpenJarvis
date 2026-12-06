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
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Direct Gemini HTTPS chat. API key is sent in a header, never in URL or logs. */
public final class GeminiClient {
    public interface Result { void done(String answer,String error); }
    private static final ExecutorService IO=Executors.newSingleThreadExecutor();
    private static final Handler MAIN=new Handler(Looper.getMainLooper());
    private GeminiClient(){}
    public static void send(String key,String prompt,Result callback) {
        IO.execute(()->{
            HttpURLConnection c=null;
            try {
                URL u=new URL("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent");
                c=(HttpURLConnection)u.openConnection(); c.setRequestMethod("POST");
                c.setConnectTimeout(15000); c.setReadTimeout(45000); c.setDoOutput(true);
                c.setRequestProperty("Content-Type","application/json"); c.setRequestProperty("x-goog-api-key",key);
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