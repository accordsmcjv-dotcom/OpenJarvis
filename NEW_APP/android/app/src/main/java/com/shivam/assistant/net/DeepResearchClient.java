package com.shivam.assistant.net;

import org.json.JSONObject;

/** Consent-gated Deep Research client. Tavily credentials are submitted only over HTTPS. */
public final class DeepResearchClient {
    public interface Callback {
        void onSuccess(JSONObject report);
        void onError(String message);
    }
    private final ShivamApiClient api;
    public DeepResearchClient(String serverUrl,String sessionToken) {
        api=new ShivamApiClient(serverUrl,sessionToken);
    }
    public static void validate(String tavilyKey,String query) {\n        if(tavilyKey==null||tavilyKey.trim().isEmpty()||tavilyKey.trim().length()>500) throw new IllegalArgumentException("Tavily API Key अवैध आहे.");\n        if(query==null||query.trim().length()<3||query.trim().length()>500) throw new IllegalArgumentException("संशोधनाचा विषय ३ ते ५०० अक्षरांचा असावा.");\n    }\n    public void research(String tavilyKey,String query,Callback callback) {
        if(tavilyKey==null||tavilyKey.trim().isEmpty()) {
            callback.onError("आधी सुरक्षित सेटिंग्जमध्ये Tavily API Key जतन करा.");
            return;
        }
        if(query==null||query.trim().length()<3||query.trim().length()>500) {
            callback.onError("संशोधनाचा विषय ३ ते ५०० अक्षरांचा असावा.");
            return;
        }
        try {
            JSONObject credential=new JSONObject().put("TAVILY_API_KEY",tavilyKey.trim());
            api.post("/v1/tools/web_search/credentials",credential,new ShivamApiClient.Callback(){
                @Override public void onSuccess(int status,JSONObject body) {
                    try {
                        JSONObject payload=new JSONObject().put("confirmed",true).put("query",query.trim());
                        api.post("/v1/deep-research",payload,new ShivamApiClient.Callback(){
                            @Override public void onSuccess(int code,JSONObject report){callback.onSuccess(report);}
                            @Override public void onError(String message){callback.onError(message);}
                        });
                    } catch(Exception e){callback.onError("संशोधन विनंती तयार करता आली नाही.");}
                }
                @Override public void onError(String message){callback.onError("Tavily Key सर्व्हरवर सुरक्षितपणे जतन झाली नाही: "+message);}
            });
        } catch(Exception e){callback.onError("संशोधन विनंती तयार करता आली नाही.");}
    }
}
