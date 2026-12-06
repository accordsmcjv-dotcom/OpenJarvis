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
        public final String title,details,category,priority,nextStep;
        public final long dueAt;
        public final boolean done;
        Task(long id,String title,String details,String category,String priority,String nextStep,long dueAt,boolean done,long createdAt,long updatedAt) {
            this.id=id;this.title=title;this.details=details;this.category=category;this.priority=priority;this.nextStep=nextStep;this.dueAt=dueAt;this.done=done;this.createdAt=createdAt;this.updatedAt=updatedAt;
        }
    }
    public TasksStore(Context c){super(c.getApplicationContext(),DB,null,2);}
    @Override public void onCreate(SQLiteDatabase db){
        db.execSQL("CREATE TABLE tasks(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,details TEXT NOT NULL DEFAULT '',category TEXT NOT NULL DEFAULT 'सामान्य',priority TEXT NOT NULL DEFAULT 'normal',next_step TEXT NOT NULL DEFAULT '',due_at INTEGER NOT NULL DEFAULT 0,done INTEGER NOT NULL DEFAULT 0,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL)");
        db.execSQL("CREATE INDEX tasks_state_idx ON tasks(done,updated_at DESC)");
    }
    @Override public void onUpgrade(SQLiteDatabase db,int oldVersion,int newVersion) {
        if(oldVersion<2){
            db.execSQL("ALTER TABLE tasks ADD COLUMN category TEXT NOT NULL DEFAULT 'सामान्य'");
            db.execSQL("ALTER TABLE tasks ADD COLUMN priority TEXT NOT NULL DEFAULT 'normal'");
            db.execSQL("ALTER TABLE tasks ADD COLUMN next_step TEXT NOT NULL DEFAULT ''");
            db.execSQL("ALTER TABLE tasks ADD COLUMN due_at INTEGER NOT NULL DEFAULT 0");
        }
    }
    public synchronized long create(String title,String details){return create(title,details,"सामान्य","normal","",0);}
    public synchronized long create(String title,String details,String category,String priority,String nextStep,long dueAt){
        validate(title);validateMeta(category,priority,dueAt);long now=System.currentTimeMillis();ContentValues v=new ContentValues();
        v.put("title",title.trim());v.put("details",safe(details));v.put("category",category.trim());v.put("priority",priority);v.put("next_step",safe(nextStep));v.put("due_at",dueAt);v.put("done",0);v.put("created_at",now);v.put("updated_at",now);
        return getWritableDatabase().insertOrThrow("tasks",null,v);
    }
    public synchronized boolean update(long id,String title,String details){return update(id,title,details,"सामान्य","normal","",0);}
    public synchronized boolean update(long id,String title,String details,String category,String priority,String nextStep,long dueAt){
        validate(title);validateMeta(category,priority,dueAt);ContentValues v=new ContentValues();v.put("title",title.trim());v.put("details",safe(details));v.put("category",category.trim());v.put("priority",priority);v.put("next_step",safe(nextStep));v.put("due_at",dueAt);v.put("updated_at",System.currentTimeMillis());
        return getWritableDatabase().update("tasks",v,"id=?",new String[]{String.valueOf(id)})==1;
    }
    public synchronized boolean setDone(long id,boolean done){
        ContentValues v=new ContentValues();v.put("done",done?1:0);v.put("updated_at",System.currentTimeMillis());
        return getWritableDatabase().update("tasks",v,"id=?",new String[]{String.valueOf(id)})==1;
    }
    public synchronized boolean delete(long id){return getWritableDatabase().delete("tasks","id=?",new String[]{String.valueOf(id)})==1;}
    public synchronized List<Task> list(boolean includeDone,int limit){return list(includeDone,limit,"all");}
    public synchronized List<Task> list(boolean includeDone,int limit,String filter){
        int n=Math.max(1,Math.min(1000,limit));ArrayList<Task> out=new ArrayList<>();
        String where=includeDone?null:"done=0";
        if("completed".equals(filter))where="done=1";
        else if("pending".equals(filter))where="done=0";
        String order="CASE priority WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END ASC, CASE WHEN due_at>0 THEN due_at ELSE 9223372036854775807 END ASC,updated_at DESC";
        try(Cursor c=getReadableDatabase().query("tasks",new String[]{"id","title","details","category","priority","next_step","due_at","done","created_at","updated_at"},
            where,null,null,null,order,String.valueOf(n))){
            while(c.moveToNext())out.add(new Task(c.getLong(0),c.getString(1),c.getString(2),c.getString(3),c.getString(4),c.getString(5),c.getLong(6),c.getInt(7)!=0,c.getLong(8),c.getLong(9)));
        }return out;
    }
    private static String safe(String value){return value==null?"":value.trim();}
    private static void validateMeta(String category,String priority,long dueAt){
        if(category==null||category.trim().isEmpty()||category.trim().length()>60)throw new IllegalArgumentException("विभाग १ ते ६० अक्षरांचा असावा.");
        if(!"high".equals(priority)&&!"medium".equals(priority)&&!"normal".equals(priority))throw new IllegalArgumentException("प्राधान्य निवडा.");
        if(dueAt<0)throw new IllegalArgumentException("अवैध अंतिम तारीख.");
    }
    private static void validate(String title){if(title==null||title.trim().isEmpty()||title.trim().length()>180)throw new IllegalArgumentException("कामाचे नाव आवश्यक आहे (कमाल १८० अक्षरे).");}
}