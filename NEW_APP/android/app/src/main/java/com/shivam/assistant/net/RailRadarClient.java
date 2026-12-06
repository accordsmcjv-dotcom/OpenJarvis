package com.shivam.assistant.net;

import org.json.JSONArray;
import org.json.JSONObject;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;

/** RailRadar HTTPS client. API credentials are never placed in URLs or logs. */
public final class RailRadarClient {
    private static final String BASE="https://api.railradar.in/v1";
    private RailRadarClient(){}

    public static void validate(String key,String kind,String train,String from,String to){
        if(key==null||(key.trim().length()<8||key.trim().length()>500))
            throw new IllegalArgumentException("RailRadar API Key अवैध दिसते.");
        if("live".equals(kind)||"schedule".equals(kind)){
            if(train==null||!train.trim().matches("[0-9A-Za-z _/-]{1,20}"))
                throw new IllegalArgumentException("वैध ट्रेन क्रमांक द्या.");
        }else if("station".equals(kind)){
            if(stationCode(train)==null)throw new IllegalArgumentException("वैध स्थानक कोड द्या.");
        }else if("between".equals(kind)){
            if(stationCode(from)==null||stationCode(to)==null||from.equalsIgnoreCase(to))
                throw new IllegalArgumentException("वेगवेगळी वैध स्थानक कोड द्या.");
        }else throw new IllegalArgumentException("अज्ञात रेल्वे चौकशी.");
    }

    public static JSONObject fetch(String key,String kind,String train,String from,String to)throws Exception{
        validate(key,kind,train,from,to);
        String path;
        if("live".equals(kind))path="/trains/"+encode(train.trim())+"/live?lang=mr";
        else if("schedule".equals(kind))path="/trains/"+encode(train.trim())+"?lang=mr";
        else if("station".equals(kind))path="/stations/"+encode(train.trim().toUpperCase(java.util.Locale.ROOT))+"/live?hours=4&lang=mr";
        else path="/trains/between/"+encode(from.trim().toUpperCase(java.util.Locale.ROOT))+"/"+encode(to.trim().toUpperCase(java.util.Locale.ROOT))+"?lang=mr";
        HttpURLConnection c=(HttpURLConnection)new URL(BASE+path).openConnection();
        try{
            c.setRequestMethod("GET");c.setConnectTimeout(12000);c.setReadTimeout(18000);
            c.setRequestProperty("Accept","application/json");
            c.setRequestProperty("Authorization","Bearer "+key.trim());
            int status=c.getResponseCode();
            InputStream stream=status>=200&&status<300?c.getInputStream():c.getErrorStream();
            String body=read(stream);
            JSONObject envelope=new JSONObject(body);
            if(status<200||status>=300||!envelope.optBoolean("success",false)){
                JSONObject error=envelope.optJSONObject("error");
                String code=error==null?"HTTP_"+status:error.optString("code","HTTP_"+status);
                String message=error==null?"रेल्वे सेवा विनंती स्वीकारत नाही.":error.optString("message","रेल्वे माहिती मिळाली नाही.");
                if(status==401||status==403)message="API Key किंवा subscription तपासा.";
                if(status==429)message="RailRadar ची request मर्यादा पूर्ण झाली.";
                throw new IllegalStateException(code+": "+message);
            }
            JSONObject data=envelope.optJSONObject("data");
            if(data==null)throw new IllegalStateException("RailRadar कडून रिकामी माहिती आली.");
            JSONObject meta=envelope.optJSONObject("meta");
            if(meta!=null)data.put("_shivamUpdatedAt",meta.optString("timestamp",""));
            return data;
        }finally{c.disconnect();}
    }

    public static String toMarathiSummary(String kind,JSONObject d){
        StringBuilder b=new StringBuilder();
        if("live".equals(kind)){
            b.append("ट्रेन: ").append(d.optString("trainNumber","—")).append(" • ").append(d.optString("trainName","नाव उपलब्ध नाही"));
            b.append("\nस्थिती: ").append(d.optString("status","माहिती उपलब्ध नाही"));
            b.append("\nविलंब: ").append(d.has("delayMinutes")?d.optInt("delayMinutes")+" मिनिटे":"उपलब्ध नाही");
            JSONObject loc=d.optJSONObject("currentLocation");
            if(loc!=null)b.append("\nसध्याचे ठिकाण: ").append(loc.optString("stationName",loc.optString("stationCode","—")));
            JSONObject next=d.optJSONObject("nextHalt");
            if(next!=null)b.append("\nपुढील थांबा: ").append(next.optString("stationName",next.optString("stationCode","—")));
            JSONObject prev=d.optJSONObject("previousHalt");
            if(prev!=null)b.append("\nमागील थांबा: ").append(prev.optString("stationName",prev.optString("stationCode","—")));
            b.append("\n\nमार्गातील थांबे:\n");
            JSONArray route=d.optJSONArray("route");
            if(route!=null)for(int i=0;i<route.length();i++){
                JSONObject stop=route.optJSONObject(i);if(stop==null)continue;
                b.append(i+1).append(". ").append(stop.optString("stationName",stop.optString("stationCode","—")));
                if(stop.has("platform"))b.append(" • प्लॅटफॉर्म ").append(stop.optString("platform"));
                if(stop.has("scheduledArrival"))b.append(" • आगमन ").append(stop.optString("scheduledArrival"));
                b.append("\n");
                if(i>=39){b.append("… पुढील थांबे वगळले.\n");break;}
            }
            JSONArray exceptions=d.optJSONArray("exceptions");
            if(exceptions!=null&&exceptions.length()>0)b.append("\nविशेष सूचना: ").append(exceptions.toString());
        }else if("station".equals(kind)){
            JSONObject station=d.optJSONObject("station");
            b.append("स्थानक: ").append(station==null?"—":station.optString("name",station.optString("code","—")));
            b.append("\nगाड्या: ").append(d.optInt("count",0)).append("\n\n");
            JSONArray trains=d.optJSONArray("trains");
            if(trains!=null)for(int i=0;i<trains.length();i++){
                JSONObject row=trains.optJSONObject(i);if(row==null)continue;
                JSONObject t=row.optJSONObject("train"),stop=row.optJSONObject("stop"),live=row.optJSONObject("live");
                if(t!=null)b.append(t.optString("number","")).append(" ").append(t.optString("name",""));
                if(live!=null)b.append(" • ").append(live.optString("type","")).append(" • विलंब ").append(live.optInt("delayMinutes",0)).append(" मिनिटे");
                if(stop!=null){if(stop.has("platform"))b.append(" • प्लॅटफॉर्म ").append(stop.optString("platform"));b.append(" • आगमन ").append(stop.optString("arrival","—"));}
                b.append("\n");
                if(i>=59){b.append("… उर्वरित गाड्या वगळल्या.\n");break;}
            }
        }else{
            b.append("रेल्वे माहिती\n");
            b.append(d.toString(2));
        }
        String updated=d.optString("_shivamUpdatedAt","");
        if(!updated.isEmpty())b.append("\n\nमाहितीची वेळ: ").append(updated);
        b.append("\n\nस्रोत: RailRadar (स्वतंत्र तृतीय-पक्ष सेवा). महत्त्वाची माहिती NTES वर पडताळा.");
        return b.toString();
    }

    private static String stationCode(String value){
        if(value==null)return null;String v=value.trim().toUpperCase(java.util.Locale.ROOT);
        return v.matches("[A-Z0-9]{2,10}")?v:null;
    }
    private static String encode(String value)throws Exception{return URLEncoder.encode(value,"UTF-8").replace("+","%20");}
    private static String read(InputStream in)throws Exception{
        if(in==null)return "{}";
        try(InputStream input=in;ByteArrayOutputStream out=new ByteArrayOutputStream()){
            byte[] buffer=new byte[4096];int n,total=0;
            while((n=input.read(buffer))!=-1){total+=n;if(total>2_000_000)throw new IllegalStateException("रेल्वे प्रतिसाद खूप मोठा आहे.");out.write(buffer,0,n);}
            return new String(out.toByteArray(),StandardCharsets.UTF_8);
        }
    }
}
