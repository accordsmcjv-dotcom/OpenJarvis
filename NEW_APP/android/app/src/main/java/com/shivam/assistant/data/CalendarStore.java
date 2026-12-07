package com.shivam.assistant.data;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import java.util.ArrayList;
import java.util.List;

/** Private offline calendar/event records. */
public final class CalendarStore extends SQLiteOpenHelper {
    private static final String DB="shivam_calendar.db";
    public static final class Event {
        public final long id,startAt,endAt,createdAt;
        public final String title,details,location;
        Event(long id,String title,String details,String location,long startAt,long endAt,long createdAt){
            this.id=id;this.title=title;this.details=details;this.location=location;this.startAt=startAt;this.endAt=endAt;this.createdAt=createdAt;
        }
    }
    public CalendarStore(Context c){super(c.getApplicationContext(),DB,null,1);}
    @Override public void onCreate(SQLiteDatabase db){
        db.execSQL("CREATE TABLE events(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,details TEXT NOT NULL DEFAULT '',location TEXT NOT NULL DEFAULT '',start_at INTEGER NOT NULL,end_at INTEGER NOT NULL,created_at INTEGER NOT NULL)");
        db.execSQL("CREATE INDEX events_start_idx ON events(start_at)");
    }
    @Override public void onUpgrade(SQLiteDatabase db,int oldVersion,int newVersion){}
    private void validate(String title,String details,String location,long start,long end){
        if(title==null||title.trim().isEmpty()||title.trim().length()>180)throw new IllegalArgumentException("कार्यक्रमाचे शीर्षक आवश्यक आहे (कमाल १८० अक्षरे).");
        if(details!=null&&details.length()>4000)throw new IllegalArgumentException("विवरण खूप मोठे आहे.");
        if(location!=null&&location.length()>300)throw new IllegalArgumentException("ठिकाण खूप मोठे आहे.");
        if(start<=0||end<start)throw new IllegalArgumentException("कार्यक्रमाची सुरुवात व समाप्ती वेळ तपासा.");
    }
    public synchronized long create(String title,String details,String location,long start,long end){
        validate(title,details,location,start,end);ContentValues v=new ContentValues();v.put("title",title.trim());v.put("details",details==null?"":details);v.put("location",location==null?"":location);v.put("start_at",start);v.put("end_at",end);v.put("created_at",System.currentTimeMillis());return getWritableDatabase().insertOrThrow("events",null,v);
    }
    public synchronized boolean update(long id,String title,String details,String location,long start,long end){
        validate(title,details,location,start,end);ContentValues v=new ContentValues();v.put("title",title.trim());v.put("details",details==null?"":details);v.put("location",location==null?"":location);v.put("start_at",start);v.put("end_at",end);return getWritableDatabase().update("events",v,"id=?",new String[]{String.valueOf(id)})==1;
    }
    public synchronized boolean delete(long id){return getWritableDatabase().delete("events","id=?",new String[]{String.valueOf(id)})==1;}
    public synchronized boolean existsSimilar(String title,long start,long end,String location){
        try(Cursor c=getReadableDatabase().query("events",new String[]{"id"},
                "title=? AND start_at=? AND end_at=? AND location=?",
                new String[]{title==null?"":title.trim(),String.valueOf(start),String.valueOf(end),location==null?"":location},
                null,null,null,"1")){
            return c.moveToFirst();
        }
    }
    public synchronized List<Event> list(long from,long to,int limit){
        int n=Math.max(1,Math.min(limit,500));List<Event> out=new ArrayList<>();
        try(Cursor c=getReadableDatabase().query("events",new String[]{"id","title","details","location","start_at","end_at","created_at"},"start_at>=? AND start_at<=?",new String[]{String.valueOf(from),String.valueOf(to)},null,null,"start_at ASC",String.valueOf(n))){
            while(c.moveToNext())out.add(new Event(c.getLong(0),c.getString(1),c.getString(2),c.getString(3),c.getLong(4),c.getLong(5),c.getLong(6)));
        }return out;
    }
}