package com.shivam.assistant.data;

import android.content.Context;
import android.content.SharedPreferences;
import org.json.JSONArray;
import org.json.JSONObject;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.Locale;

/** Small private on-device event log. Records only caller-supplied event labels, never content. */
public final class LocalEventLog {
 private static final String PREF="shivam_local_event_log",KEY="events";
 private static final int MAX=100,MAX_LABEL=80;
 public static final class Entry { public final long time;public final String label;Entry(long t,String l){time=t;label=l;} }
 private LocalEventLog(){}
 public static synchronized void record(Context context,String label){
  if(context==null||label==null)return;
  String safe=label.trim();
  if(safe.isEmpty()||safe.length()>MAX_LABEL||safe.matches("(?i).*(api.?key|password|secret|bearer|token).*"))return;
  for(int i=0;i<safe.length();i++){char ch=safe.charAt(i);if(Character.isISOControl(ch))return;}
  SharedPreferences p=context.getApplicationContext().getSharedPreferences(PREF,Context.MODE_PRIVATE);
  JSONArray old;
  try{old=new JSONArray(p.getString(KEY,"[]"));}catch(Exception e){old=new JSONArray();}
  JSONArray next=new JSONArray();
  try{
   int start=Math.max(0,old.length()-MAX+1);
   for(int i=start;i<old.length();i++){JSONObject item=old.optJSONObject(i);if(item!=null)next.put(item);}
   next.put(new JSONObject().put("time",System.currentTimeMillis()).put("label",safe));
   p.edit().putString(KEY,next.toString()).apply();
  }catch(Exception ignored){}
 }
 public static synchronized ArrayList<Entry> recent(Context context){
  ArrayList<Entry> out=new ArrayList<>();
  if(context==null)return out;
  SharedPreferences p=context.getApplicationContext().getSharedPreferences(PREF,Context.MODE_PRIVATE);
  JSONArray a;try{a=new JSONArray(p.getString(KEY,"[]"));}catch(Exception e){return out;}
  for(int i=a.length()-1;i>=0;i--){JSONObject o=a.optJSONObject(i);if(o!=null)out.add(new Entry(o.optLong("time"),o.optString("label","")));}
  return out;
 }
 public static void clear(Context context){if(context!=null)context.getApplicationContext().getSharedPreferences(PREF,Context.MODE_PRIVATE).edit().remove(KEY).apply();}
 public static String format(Entry entry){return new SimpleDateFormat("dd-MM HH:mm:ss",Locale.getDefault()).format(new Date(entry.time))+" • "+entry.label;}
}
