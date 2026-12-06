package com.shivam.assistant.data;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import java.util.ArrayList;
import java.util.List;

/** User-controlled, offline Digital Twin profile. No automatic inference or cloud upload. */
public final class DigitalTwinStore extends SQLiteOpenHelper {
    private static final String DB="shivam_digital_twin.db";
    public static final class Entry {
        public final long id, createdAt, updatedAt;
        public final String category, title, details;
        Entry(long id,String category,String title,String details,long createdAt,long updatedAt) {
            this.id=id; this.category=category; this.title=title; this.details=details;
            this.createdAt=createdAt; this.updatedAt=updatedAt;
        }
    }
    public DigitalTwinStore(Context context) { super(context.getApplicationContext(),DB,null,1); }
    @Override public void onCreate(SQLiteDatabase db) {
        db.execSQL("CREATE TABLE twin_entries(id INTEGER PRIMARY KEY AUTOINCREMENT,category TEXT NOT NULL,title TEXT NOT NULL,details TEXT NOT NULL DEFAULT '',created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL)");
        db.execSQL("CREATE INDEX twin_category_idx ON twin_entries(category,updated_at DESC)");
    }
    @Override public void onUpgrade(SQLiteDatabase db,int oldVersion,int newVersion) { }
    public synchronized long add(String category,String title,String details) {
        validate(category,title); long now=System.currentTimeMillis(); ContentValues values=new ContentValues();
        values.put("category",category.trim()); values.put("title",title.trim()); values.put("details",details==null?"":details.trim());
        values.put("created_at",now); values.put("updated_at",now);
        return getWritableDatabase().insertOrThrow("twin_entries",null,values);
    }
    public synchronized boolean update(long id,String category,String title,String details) {
        validate(category,title); ContentValues values=new ContentValues();
        values.put("category",category.trim()); values.put("title",title.trim()); values.put("details",details==null?"":details.trim());
        values.put("updated_at",System.currentTimeMillis());
        return getWritableDatabase().update("twin_entries",values,"id=?",new String[]{String.valueOf(id)})==1;
    }
    public synchronized boolean delete(long id) {
        return getWritableDatabase().delete("twin_entries","id=?",new String[]{String.valueOf(id)})==1;
    }
    public synchronized List<Entry> list(int limit) {
        ArrayList<Entry> result=new ArrayList<>(); int count=Math.max(1,Math.min(500,limit));
        try(Cursor c=getReadableDatabase().query("twin_entries",new String[]{"id","category","title","details","created_at","updated_at"},
                null,null,null,null,"category COLLATE NOCASE ASC,updated_at DESC",String.valueOf(count))) {
            while(c.moveToNext()) result.add(new Entry(c.getLong(0),c.getString(1),c.getString(2),c.getString(3),c.getLong(4),c.getLong(5)));
        }
        return result;
    }
    public synchronized int count() {
        try(Cursor c=getReadableDatabase().rawQuery("SELECT COUNT(*) FROM twin_entries",null)) { return c.moveToFirst()?c.getInt(0):0; }
    }
    private static void validate(String category,String title) {
        if(category==null||category.trim().isEmpty()||category.length()>60) throw new IllegalArgumentException("विभागाचे नाव आवश्यक आहे (कमाल ६० अक्षरे).");
        if(title==null||title.trim().isEmpty()||title.length()>120) throw new IllegalArgumentException("माहितीचे शीर्षक आवश्यक आहे (कमाल १२० अक्षरे).");
    }
}
