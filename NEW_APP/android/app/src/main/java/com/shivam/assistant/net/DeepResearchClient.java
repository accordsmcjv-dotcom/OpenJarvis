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

/** Consent-gated direct Tavily Search API client; the key stays in encrypted local settings. */
public final class DeepResearchClient {
    public interface Callback {
        void onSuccess(JSONObject report);
        void onError(String message);
    }
    private static final ExecutorService IO=Executors.newSingleThreadExecutor();
    private static final Handler MAIN=new Handler(Looper.getMainLooper());

    public static void validate(String tavilyKey,String query) {
        if(tavilyKey==null||tavilyKey.trim().isEmpty()||tavilyKey.trim().length()>500)
            throw new IllegalArgumentException("Tavily API Key अवैध आहे.");
        if(query==null||query.trim().length()<3||query.trim().length()>500)
            throw new IllegalArgumentException("संशोधनाचा विषय ३ ते ५०० अक्षरांचा असावा.");
    }

    /** Converts Tavily's documented search response into the UI's bounded report shape. */
    public static JSONObject normalizeResponse(JSONObject response) throws Exception {
        if(response==null)throw new IllegalArgumentException("Tavily प्रतिसाद उपलब्ध नाही.");
        JSONArray source=response.optJSONArray("results");
        JSONArray findings=new JSONArray();
        StringBuilder fallback=new StringBuilder();
        if(source!=null){
            for(int i=0;i<source.length()&&i<5;i++){
                JSONObject item=source.optJSONObject(i);if(item==null)continue;
                String url=item.optString("url","");
                if(!url.startsWith("https://"))continue;
                String title=item.optString("title","स्रोत");
                String content=item.optString("content","");
                findings.put(new JSONObject().put("title",title).put("summary",content).put("url",url));
                if(fallback.length()<1800&&!content.trim().isEmpty()){
                    if(fallback.length()>0)fallback.append("\n\n");
                    fallback.append(content.trim());
                }
            }
        }
        String answer=response.optString("answer","").trim();
        if(answer.isEmpty())answer=fallback.toString();
        if(answer.isEmpty()&&findings.length()==0)
            throw new Exception("Tavily कडून संबंधित स्रोत मिळाले नाहीत.");
        return new JSONObject().put("summary",answer).put("findings",findings)
            .put("generated_at",response.optString("response_time",""))
            .put("note","स्रोत Tavily शोधातून मिळाले आहेत. महत्त्वाची माहिती मूळ स्रोतावर तपासा.");
    }

    public void research(String tavilyKey,String query,Callback callback) {
        if(callback==null)return;
        try{validate(tavilyKey,query);}
        catch(IllegalArgumentException invalid){callback.onError(invalid.getMessage());return;}
        IO.execute(()->{
            HttpURLConnection connection=null;
            try{
                URL url=new URL("https://api.tavily.com/search");
                connection=(HttpURLConnection)url.openConnection();
                connection.setRequestMethod("POST");connection.setConnectTimeout(15000);
                connection.setReadTimeout(60000);connection.setDoOutput(true);
                connection.setRequestProperty("Content-Type","application/json");
                connection.setRequestProperty("Accept","application/json");
                connection.setRequestProperty("Authorization","Bearer "+tavilyKey.trim());
                JSONObject request=new JSONObject().put("query",query.trim())
                    .put("search_depth","basic").put("topic","general")
                    .put("max_results",5).put("include_answer",true)
                    .put("include_raw_content",false).put("include_images",false);
                try(OutputStream out=connection.getOutputStream()){
                    out.write(request.toString().getBytes(StandardCharsets.UTF_8));
                }
                int status=connection.getResponseCode();
                InputStream input=status<400?connection.getInputStream():connection.getErrorStream();
                ByteArrayOutputStream bytes=new ByteArrayOutputStream();
                if(input!=null)try(InputStream in=input){
                    byte[] buffer=new byte[4096];int n;
                    while((n=in.read(buffer))!=-1){
                        if(bytes.size()+n>1000000)throw new Exception("Tavily प्रतिसाद खूप मोठा आहे.");
                        bytes.write(buffer,0,n);
                    }
                }
                if(status==401||status==403)throw new Exception("Tavily API Key चुकीची आहे किंवा प्रवेश नाकारला आहे.");
                if(status==429)throw new Exception("Tavily वापर मर्यादा पूर्ण झाली आहे. खाते/क्रेडिट तपासा.");
                if(status<200||status>=300)throw new Exception("Tavily सेवा त्रुटी (HTTP "+status+").");
                JSONObject raw=new JSONObject(bytes.toString("UTF-8"));
                JSONObject report=normalizeResponse(raw);
                MAIN.post(()->callback.onSuccess(report));
            }catch(Exception e){
                String message=e.getMessage()==null?"Tavily शोध अयशस्वी झाला.":e.getMessage();
                MAIN.post(()->callback.onError(message));
            }finally{if(connection!=null)connection.disconnect();}
        });
    }
}
