package com.shivam.assistant.net;

import org.json.JSONArray;
import org.json.JSONObject;
import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;

/** Keyless Open-Meteo weather client; user chooses a named city, no location permission. */
public final class WeatherClient {
    public static final class Weather {
        public final String place,description,time,temperature,feelsLike,humidity,precipitation,wind;
        Weather(String place,String description,String time,String temperature,String feelsLike,String humidity,String precipitation,String wind){
            this.place=place;this.description=description;this.time=time;this.temperature=temperature;this.feelsLike=feelsLike;this.humidity=humidity;this.precipitation=precipitation;this.wind=wind;
        }
    }
    private WeatherClient(){}
    public static Weather fetch(String place)throws Exception{
        if(place==null||place.trim().isEmpty()||place.length()>80)throw new IllegalArgumentException("शहराचे नाव योग्य द्या.");
        String encoded=URLEncoder.encode(place.trim(),StandardCharsets.UTF_8.name());
        JSONObject geo=new JSONObject(request("https://geocoding-api.open-meteo.com/v1/search?name="+encoded+"&count=1&language=en&format=json"));
        JSONArray results=geo.optJSONArray("results");if(results==null||results.length()==0)throw new IllegalArgumentException("या शहराचे हवामान ठिकाण सापडले नाही.");
        JSONObject location=results.getJSONObject(0);double lat=location.getDouble("latitude"),lon=location.getDouble("longitude");
        String resolved=location.optString("name",place)+(location.has("admin1")?", "+location.optString("admin1"):"");
        String url="https://api.open-meteo.com/v1/forecast?latitude="+lat+"&longitude="+lon+"&current=temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m&timezone=auto";
        JSONObject data=new JSONObject(request(url));JSONObject current=data.getJSONObject("current");
        return new Weather(resolved,description(current.optInt("weather_code",-1)),current.optString("time",""),
            current.optString("temperature_2m","")+" °C",current.optString("apparent_temperature","")+" °C",
            current.optString("relative_humidity_2m","")+" %",current.optString("precipitation","")+" mm",
            current.optString("wind_speed_10m","")+" km/h");
    }
    private static String request(String url)throws Exception{
        HttpURLConnection c=(HttpURLConnection)new URL(url).openConnection();c.setRequestMethod("GET");c.setConnectTimeout(10000);c.setReadTimeout(12000);c.setRequestProperty("Accept","application/json");
        try{int status=c.getResponseCode();InputStream in=status>=200&&status<300?c.getInputStream():c.getErrorStream();if(in==null)throw new IllegalStateException("हवामान सेवा उपलब्ध नाही (HTTP "+status+").");
            try(BufferedReader r=new BufferedReader(new InputStreamReader(in,StandardCharsets.UTF_8))){StringBuilder b=new StringBuilder();String line;while((line=r.readLine())!=null){b.append(line);if(b.length()>200000)throw new IllegalStateException("हवामान प्रतिसाद खूप मोठा आहे.");}if(status<200||status>=300)throw new IllegalStateException("हवामान सेवा त्रुटी (HTTP "+status+").");return b.toString();}
        }finally{c.disconnect();}
    }
    public static String description(int code){
        switch(code){
            case 0:return "निरभ्र आकाश";case 1:return "मुख्यतः निरभ्र";case 2:return "अंशतः ढगाळ";case 3:return "ढगाळ";
            case 45:case 48:return "धुके";case 51:case 53:case 55:return "हलका रिमझिम पाऊस";
            case 56:case 57:return "गोठणारा रिमझिम पाऊस";case 61:case 63:case 65:return "पाऊस";
            case 66:case 67:return "गोठणारा पाऊस";case 71:case 73:case 75:case 77:return "हिमवृष्टी";
            case 80:case 81:case 82:return "पावसाच्या सरी";case 85:case 86:return "हिमवृष्टीच्या सरी";
            case 95:return "मेघगर्जनेसह वादळ";case 96:case 99:return "गारांसह वादळ";default:return "हवामान माहिती उपलब्ध नाही";
        }
    }
}
