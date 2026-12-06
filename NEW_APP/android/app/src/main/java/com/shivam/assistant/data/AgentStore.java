package com.shivam.assistant.data;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import java.util.ArrayList;
import java.util.List;

/** Private, on-device AI agent profiles and their conversation history. */
public final class AgentStore extends SQLiteOpenHelper {
    private static final String DB = "shivam_agents.db";
    public static final class Agent {
        public final long id, createdAt, updatedAt;
        public final String name, instructions, model;
        public final boolean enabled;
        Agent(long id,String name,String instructions,String model,boolean enabled,long createdAt,long updatedAt) {
            this.id=id;this.name=name;this.instructions=instructions;this.model=model;this.enabled=enabled;this.createdAt=createdAt;this.updatedAt=updatedAt;
        }
    }
    public static final class Task {
        public final long id,agentId,createdAt,updatedAt;
        public final String description,status;
        Task(long id,long agentId,String description,String status,long createdAt,long updatedAt){this.id=id;this.agentId=agentId;this.description=description;this.status=status;this.createdAt=createdAt;this.updatedAt=updatedAt;}
    }
    public static final class Run {
        public final long id,agentId,taskId,startedAt,finishedAt;
        public final String taskDescription,status,output,error;
        Run(long id,long agentId,long taskId,String taskDescription,String status,String output,String error,long startedAt,long finishedAt){
            this.id=id;this.agentId=agentId;this.taskId=taskId;this.taskDescription=taskDescription;this.status=status;this.output=output;this.error=error;this.startedAt=startedAt;this.finishedAt=finishedAt;
        }
    }
    public static final class Message {
        public final long id, agentId, createdAt;
        public final String role, content;
        Message(long id,long agentId,String role,String content,long createdAt) {
            this.id=id;this.agentId=agentId;this.role=role;this.content=content;this.createdAt=createdAt;
        }
    }
    public AgentStore(Context context) { super(context.getApplicationContext(),DB,null,2); }
    @Override public void onCreate(SQLiteDatabase db) {
        db.execSQL("CREATE TABLE agents(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,instructions TEXT NOT NULL,model TEXT NOT NULL DEFAULT 'gemini-2.5-flash',enabled INTEGER NOT NULL DEFAULT 1,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL)");
        db.execSQL("CREATE TABLE messages(id INTEGER PRIMARY KEY AUTOINCREMENT,agent_id INTEGER NOT NULL,role TEXT NOT NULL CHECK(role IN ('user','model')),content TEXT NOT NULL,created_at INTEGER NOT NULL,FOREIGN KEY(agent_id) REFERENCES agents(id) ON DELETE CASCADE)");
        db.execSQL("CREATE INDEX agent_messages_idx ON messages(agent_id,created_at DESC)");
        createTaskAndRunTables(db);
    }
    @Override public void onUpgrade(SQLiteDatabase db,int oldVersion,int newVersion) {
        if(oldVersion<2) createTaskAndRunTables(db);
    }
    private static void createTaskAndRunTables(SQLiteDatabase db) {
        db.execSQL("CREATE TABLE IF NOT EXISTS agent_tasks(id INTEGER PRIMARY KEY AUTOINCREMENT,agent_id INTEGER NOT NULL,description TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','active','completed','failed')),created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL)");
        db.execSQL("CREATE INDEX IF NOT EXISTS agent_tasks_idx ON agent_tasks(agent_id,status,created_at DESC)");
        db.execSQL("CREATE TABLE IF NOT EXISTS agent_runs(id INTEGER PRIMARY KEY AUTOINCREMENT,agent_id INTEGER NOT NULL,task_id INTEGER NOT NULL DEFAULT 0,task_description TEXT NOT NULL,status TEXT NOT NULL CHECK(status IN ('running','completed','failed')),output TEXT NOT NULL DEFAULT '',error TEXT NOT NULL DEFAULT '',started_at INTEGER NOT NULL,finished_at INTEGER NOT NULL DEFAULT 0)");
        db.execSQL("CREATE INDEX IF NOT EXISTS agent_runs_idx ON agent_runs(agent_id,started_at DESC)");
    }
    public synchronized long create(String name,String instructions) {
        validate(name,instructions); long now=System.currentTimeMillis(); ContentValues v=new ContentValues();
        v.put("name",name.trim());v.put("instructions",instructions.trim());v.put("model","gemini-2.5-flash");v.put("enabled",1);v.put("created_at",now);v.put("updated_at",now);
        return getWritableDatabase().insertOrThrow("agents",null,v);
    }
    public synchronized boolean update(long id,String name,String instructions) {
        validate(name,instructions);ContentValues v=new ContentValues();v.put("name",name.trim());v.put("instructions",instructions.trim());v.put("updated_at",System.currentTimeMillis());
        return getWritableDatabase().update("agents",v,"id=?",new String[]{String.valueOf(id)})==1;
    }
    public synchronized boolean setEnabled(long id,boolean enabled) {
        ContentValues v=new ContentValues();v.put("enabled",enabled?1:0);v.put("updated_at",System.currentTimeMillis());
        return getWritableDatabase().update("agents",v,"id=?",new String[]{String.valueOf(id)})==1;
    }
    public synchronized boolean delete(long id) {
        SQLiteDatabase db=getWritableDatabase();db.beginTransaction();
        try {String[] arg={String.valueOf(id)};db.delete("messages","agent_id=?",arg);db.delete("agent_tasks","agent_id=?",arg);db.delete("agent_runs","agent_id=?",arg);int count=db.delete("agents","id=?",arg);db.setTransactionSuccessful();return count==1;}
        finally {db.endTransaction();}
    }
    public synchronized Agent get(long id) {
        try(Cursor c=getReadableDatabase().query("agents",null,"id=?",new String[]{String.valueOf(id)},null,null,null,"1")) {
            return c.moveToFirst()?readAgent(c):null;
        }
    }
    public synchronized List<Agent> list() {
        ArrayList<Agent> out=new ArrayList<>();
        try(Cursor c=getReadableDatabase().query("agents",null,null,null,null,null,"updated_at DESC,id DESC")){while(c.moveToNext())out.add(readAgent(c));}
        return out;
    }
    public synchronized long addMessage(long agentId,String role,String content) {
        if(!"user".equals(role)&&!"model".equals(role))throw new IllegalArgumentException("अवैध संदेश प्रकार.");
        if(content==null||content.trim().isEmpty()||content.trim().length()>12000)throw new IllegalArgumentException("संदेश १ ते १२००० अक्षरांचा असावा.");
        if(get(agentId)==null)throw new IllegalArgumentException("Agent सापडला नाही.");
        ContentValues v=new ContentValues();v.put("agent_id",agentId);v.put("role",role);v.put("content",content.trim());v.put("created_at",System.currentTimeMillis());
        return getWritableDatabase().insertOrThrow("messages",null,v);
    }
    public synchronized List<Message> messages(long agentId,int limit) {
        ArrayList<Message> out=new ArrayList<>();int n=Math.max(1,Math.min(100,limit));
        try(Cursor c=getReadableDatabase().query("messages",null,"agent_id=?",new String[]{String.valueOf(agentId)},null,null,"created_at DESC,id DESC",String.valueOf(n))) {
            while(c.moveToNext())out.add(new Message(c.getLong(c.getColumnIndexOrThrow("id")),c.getLong(c.getColumnIndexOrThrow("agent_id")),c.getString(c.getColumnIndexOrThrow("role")),c.getString(c.getColumnIndexOrThrow("content")),c.getLong(c.getColumnIndexOrThrow("created_at"))));
        }
        java.util.Collections.reverse(out);return out;
    }
    public synchronized long createTask(long agentId,String description) {
        if(get(agentId)==null)throw new IllegalArgumentException("Agent सापडला नाही.");
        if(description==null||description.trim().length()<3||description.trim().length()>2000)throw new IllegalArgumentException("कामाचे वर्णन ३ ते २००० अक्षरांचे असावे.");
        long now=System.currentTimeMillis();ContentValues v=new ContentValues();v.put("agent_id",agentId);v.put("description",description.trim());v.put("status","pending");v.put("created_at",now);v.put("updated_at",now);
        return getWritableDatabase().insertOrThrow("agent_tasks",null,v);
    }
    public synchronized boolean setTaskStatus(long taskId,String status) {
        if(!"pending".equals(status)&&!"active".equals(status)&&!"completed".equals(status)&&!"failed".equals(status))throw new IllegalArgumentException("कामाची स्थिती अवैध आहे.");
        ContentValues v=new ContentValues();v.put("status",status);v.put("updated_at",System.currentTimeMillis());
        return getWritableDatabase().update("agent_tasks",v,"id=?",new String[]{String.valueOf(taskId)})==1;
    }
    public synchronized boolean deleteTask(long taskId) {
        SQLiteDatabase db=getWritableDatabase();db.beginTransaction();
        try {db.delete("agent_runs","task_id=?",new String[]{String.valueOf(taskId)});int n=db.delete("agent_tasks","id=?",new String[]{String.valueOf(taskId)});db.setTransactionSuccessful();return n==1;}
        finally {db.endTransaction();}
    }
    public synchronized List<Task> tasks(long agentId) {
        ArrayList<Task> out=new ArrayList<>();
        try(Cursor c=getReadableDatabase().query("agent_tasks",null,"agent_id=?",new String[]{String.valueOf(agentId)},null,null,"CASE status WHEN 'active' THEN 0 WHEN 'pending' THEN 1 WHEN 'failed' THEN 2 ELSE 3 END,created_at DESC")) {
            while(c.moveToNext())out.add(new Task(c.getLong(c.getColumnIndexOrThrow("id")),c.getLong(c.getColumnIndexOrThrow("agent_id")),c.getString(c.getColumnIndexOrThrow("description")),c.getString(c.getColumnIndexOrThrow("status")),c.getLong(c.getColumnIndexOrThrow("created_at")),c.getLong(c.getColumnIndexOrThrow("updated_at"))));
        }return out;
    }
    public synchronized long startRun(long agentId,long taskId,String description) {
        if(get(agentId)==null)throw new IllegalArgumentException("Agent सापडला नाही.");
        if(description==null||description.trim().isEmpty()||description.trim().length()>2000)throw new IllegalArgumentException("कामाचे वर्णन अवैध आहे.");
        ContentValues v=new ContentValues();v.put("agent_id",agentId);v.put("task_id",taskId);v.put("task_description",description.trim());v.put("status","running");v.put("output","");v.put("error","");v.put("started_at",System.currentTimeMillis());v.put("finished_at",0);
        return getWritableDatabase().insertOrThrow("agent_runs",null,v);
    }
    public synchronized boolean finishRun(long runId,String output,String error) {
        boolean ok=error==null||error.trim().isEmpty();ContentValues v=new ContentValues();v.put("status",ok?"completed":"failed");v.put("output",output==null?"":output);v.put("error",error==null?"":error);v.put("finished_at",System.currentTimeMillis());
        return getWritableDatabase().update("agent_runs",v,"id=? AND status='running'",new String[]{String.valueOf(runId)})==1;
    }
    public synchronized List<Run> runs(long agentId,int limit) {
        ArrayList<Run> out=new ArrayList<>();int n=Math.max(1,Math.min(100,limit));
        try(Cursor c=getReadableDatabase().query("agent_runs",null,"agent_id=?",new String[]{String.valueOf(agentId)},null,null,"started_at DESC,id DESC",String.valueOf(n))) {
            while(c.moveToNext())out.add(new Run(c.getLong(c.getColumnIndexOrThrow("id")),c.getLong(c.getColumnIndexOrThrow("agent_id")),c.getLong(c.getColumnIndexOrThrow("task_id")),c.getString(c.getColumnIndexOrThrow("task_description")),c.getString(c.getColumnIndexOrThrow("status")),c.getString(c.getColumnIndexOrThrow("output")),c.getString(c.getColumnIndexOrThrow("error")),c.getLong(c.getColumnIndexOrThrow("started_at")),c.getLong(c.getColumnIndexOrThrow("finished_at"))));
        }return out;
    }
    public synchronized void clearMessages(long agentId) {getWritableDatabase().delete("messages","agent_id=?",new String[]{String.valueOf(agentId)});}
    private static Agent readAgent(Cursor c) {
        return new Agent(c.getLong(c.getColumnIndexOrThrow("id")),c.getString(c.getColumnIndexOrThrow("name")),c.getString(c.getColumnIndexOrThrow("instructions")),c.getString(c.getColumnIndexOrThrow("model")),c.getInt(c.getColumnIndexOrThrow("enabled"))!=0,c.getLong(c.getColumnIndexOrThrow("created_at")),c.getLong(c.getColumnIndexOrThrow("updated_at")));
    }
    private static void validate(String name,String instructions) {
        if(name==null||name.trim().length()<2||name.trim().length()>60)throw new IllegalArgumentException("Agent चे नाव २ ते ६० अक्षरांचे असावे.");
        if(instructions==null||instructions.trim().length()<10||instructions.trim().length()>4000)throw new IllegalArgumentException("सूचना १० ते ४००० अक्षरांच्या असाव्यात.");
    }
}
