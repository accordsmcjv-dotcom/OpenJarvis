package com.shivam.assistant.data;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import org.json.JSONArray;
import java.util.ArrayList;
import java.util.List;

/** Private offline travel plans; navigation is an explicit external handoff. */
public final class TravelPlanStore extends SQLiteOpenHelper {
    private static final String DB="shivam_travel_plans.db";
    public static final class Plan {
        public final long id,createdAt;
        public final String origin,destination,date,mode,notes;
        public final List<String> checklist;
        Plan(long id,String origin,String destination,String date,String mode,String notes,List<String> checklist,long createdAt){
            this.id=id;this.origin=origin;this.destination=destination;this.date=date;this.mode=mode;this.notes=notes;this.checklist=checklist;this.createdAt=createdAt;
        }
    }
    public TravelPlanStore(Context c){super(c.getApplicationContext(),DB,null,1);}
    @Override public void onCreate(SQLiteDatabase db){
        db.execSQL("CREATE TABLE travel_plans(id INTEGER PRIMARY KEY AUTOINCREMENT,origin TEXT NOT NULL,destination TEXT NOT NULL,trip_date TEXT NOT NULL,mode TEXT NOT NULL,notes TEXT NOT NULL DEFAULT '',checklist TEXT NOT NULL DEFAULT '[]',created_at INTEGER NOT NULL)");
        db.execSQL("CREATE INDEX travel_plans_date_idx ON travel_plans(trip_date,created_at)");
    }
    @Override public void onUpgrade(SQLiteDatabase db,int oldVersion,int newVersion){}
    public synchronized long create(String origin,String destination,String date,String mode,String notes,List<String> checklist){
        validate(origin,destination,date,mode,notes,checklist);
        ContentValues v=new ContentValues();v.put("origin",origin.trim());v.put("destination",destination.trim());v.put("trip_date",date.trim());
        v.put("mode",mode);v.put("notes",notes==null?"":notes.trim());v.put("checklist",encode(checklist));v.put("created_at",System.currentTimeMillis());
        return getWritableDatabase().insertOrThrow("travel_plans",null,v);
    }
    public synchronized boolean delete(long id){return getWritableDatabase().delete("travel_plans","id=?",new String[]{String.valueOf(id)})==1;}
    public synchronized List<Plan> list(int limit){
        int n=Math.max(1,Math.min(300,limit));ArrayList<Plan> out=new ArrayList<>();
        try(Cursor c=getReadableDatabase().query("travel_plans",null,null,null,null,null,"trip_date ASC,created_at DESC",String.valueOf(n))){
            while(c.moveToNext())out.add(new Plan(c.getLong(0),c.getString(1),c.getString(2),c.getString(3),c.getString(4),c.getString(5),decode(c.getString(6)),c.getLong(7)));
        }return out;
    }
    private static String encode(List<String> items){JSONArray a=new JSONArray();if(items!=null)for(String item:items)a.put(item);return a.toString();}
    private static List<String> decode(String raw){
        ArrayList<String> out=new ArrayList<>();try{JSONArray a=new JSONArray(raw==null?"[]":raw);for(int i=0;i<a.length();i++){String v=a.optString(i,"");if(!v.isEmpty())out.add(v);}}catch(Exception ignored){}return out;
    }
    private static void validate(String origin,String destination,String date,String mode,String notes,List<String> checklist){
        if(origin==null||origin.trim().isEmpty()||origin.trim().length()>160)throw new IllegalArgumentException("प्रवासाचे सुरुवातीचे ठिकाण आवश्यक आहे.");
        if(destination==null||destination.trim().isEmpty()||destination.trim().length()>160)throw new IllegalArgumentException("गंतव्य ठिकाण आवश्यक आहे.");
        if(date==null||!date.matches("\\d{4}-\\d{2}-\\d{2}"))throw new IllegalArgumentException("तारीख YYYY-MM-DD स्वरूपात द्या.");
        try{java.text.SimpleDateFormat format=new java.text.SimpleDateFormat("yyyy-MM-dd",java.util.Locale.ROOT);format.setLenient(false);java.util.Date parsed=format.parse(date);if(parsed==null||!format.format(parsed).equals(date))throw new IllegalArgumentException("तारीख वैध नाही.");}
        catch(java.text.ParseException e){throw new IllegalArgumentException("तारीख वैध नाही.");}
        if(!("car".equals(mode)||"bike".equals(mode)||"bus".equals(mode)||"train".equals(mode)||"flight".equals(mode)||"walk".equals(mode)))throw new IllegalArgumentException("प्रवासाचा प्रकार अवैध आहे.");
        if(notes!=null&&notes.length()>3000)throw new IllegalArgumentException("प्रवासाच्या टिपा खूप मोठ्या आहेत.");
        if(checklist!=null){if(checklist.size()>30)throw new IllegalArgumentException("सामानाच्या यादीत जास्तीत जास्त ३० वस्तू असू शकतात.");for(String item:checklist)if(item==null||item.trim().isEmpty()||item.trim().length()>120)throw new IllegalArgumentException("प्रत्येक वस्तू १ ते १२० अक्षरांची असावी.");}
    }
}
