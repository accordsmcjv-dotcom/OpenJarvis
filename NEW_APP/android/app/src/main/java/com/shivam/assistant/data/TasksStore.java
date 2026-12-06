package com.shivam.assistant.data;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import java.util.ArrayList;
import java.util.List;

/** Offline-first private task list for the independent SHIVAM app. */
public final class TasksStore extends SQLiteOpenHelper {
    private static final String DB="shivam_tasks.db";
    public static final class Task {
        public final long id,createdAt,updatedAt;
        public final String title,details;
        public final boolean done;
        Task(long id,String title,String details,boolean done,long createdAt,long updatedAt) {
            this.id=id;this.title=title;this.details=details;this.done=done;this.createdAt=createdAt;this.updatedAt=updatedAt;
        }
    }
    public TasksStore(Context c){super(c.getApplicationContext(),DB,null,1);}
    @Override public void onCreate(SQLiteDatabase db){
        db.execSQL("CREATE TABLE tasks(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,details TEXT NOT NULL DEFAULT '',done INTEGER NOT NULL DEFAULT 0,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL)");
        db.execSQL("CREATE INDEX tasks_state_idx ON tasks(done,updated_at DESC)");
    }
    @Override public void onUpgrade(SQLiteDatabase db,int oldVersion,int newVersion) { /* additive migrations only */ }
    public synchronized long create(String title,String details){
        validate(title);long now=System.currentTimeMillis();ContentValues v=new ContentValues();
        v.put("title",title.trim());v.put("details",details==null?"":details);v.put("done",0);v.put("created_at",now);v.put("updated_at",now);
        return getWritableDatabase().insertOrThrow("tasks",null,v);
    }
    public synchronized boolean update(long id,String title,String details){
        validate(title);ContentValues v=new ContentValues();v.put("title",title.trim());v.put("details",details==null?"":details);v.put("updated_at",System.currentTimeMillis());
        return getWritableDatabase().update("tasks",v,"id=?",new String[]{String.valueOf(id)})==1;
    }
    public synchronized boolean setDone(long id,boolean done){
        ContentValues v=new ContentValues();v.put("done",done?1:0);v.put("updated_at",System.currentTimeMillis());
        return getWritableDatabase().update("tasks",v,"id=?",new String[]{String.valueOf(id)})==1;
    }
    public synchronized boolean delete(long id){return getWritableDatabase().delete("tasks","id=?",new String[]{String.valueOf(id)})==1;}
    public synchronized List<Task> list(boolean includeDone,int limit){
        int n=Math.max(1,Math.min(500,limit));ArrayList<Task> out=new ArrayList<>();
        try(Cursor c=getReadableDatabase().query("tasks",new String[]{"id","title","details","done","created_at","updated_at"},
            includeDone?null:"done=0",null,null,null,"done ASC,updated_at DESC",String.valueOf(n))){
            while(c.moveToNext())out.add(new Task(c.getLong(0),c.getString(1),c.getString(2),c.getInt(3)!=0,c.getLong(4),c.getLong(5)));
        }return out;
    }
    private static void validate(String title){if(title==null||title.trim().isEmpty()||title.length()>180)throw new IllegalArgumentException("कामाचे नाव आवश्यक आहे (कमाल १८० अक्षरे).");}
}