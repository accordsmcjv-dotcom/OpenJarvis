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
    public static final class Schedule {
        public final long id,agentId,dueAt,intervalMs,lastRunAt; public final String prompt; public final boolean enabled;
        Schedule(long id,long agentId,String prompt,long dueAt,long intervalMs,boolean enabled,long lastRunAt){this.id=id;this.agentId=agentId;this.prompt=prompt;this.dueAt=dueAt;this.intervalMs=intervalMs;this.enabled=enabled;this.lastRunAt=lastRunAt;}
    }
    public static final class Learning {
        public final long id,agentId,createdAt; public final String content,source;
        Learning(long id,long agentId,String content,String source,long createdAt){this.id=id;this.agentId=agentId;this.content=content;this.source=source;this.createdAt=createdAt;}
    }
    public static final class Trace {
        public final long id,agentId,runId,createdAt; public final String event,detail;
        Trace(long id,long agentId,long runId,String event,String detail,long createdAt){this.id=id;this.agentId=agentId;this.runId=runId;this.event=event;this.detail=detail;this.createdAt=createdAt;}
    }
    public static final class Channel {
        public final long id,agentId,createdAt; public final String type,destination; public final boolean enabled;
        Channel(long id,long agentId,String type,String destination,boolean enabled,long createdAt){this.id=id;this.agentId=agentId;this.type=type;this.destination=destination;this.enabled=enabled;this.createdAt=createdAt;}
    }
    public static final class Tool {
        public final String key,label,description; public final boolean enabled;
        Tool(String key,String label,String description,boolean enabled){this.key=key;this.label=label;this.description=description;this.enabled=enabled;}
    }
    public static final class Message {
        public final long id, agentId, createdAt;
        public final String role, content;
        Message(long id,long agentId,String role,String content,long createdAt) {
            this.id=id;this.agentId=agentId;this.role=role;this.content=content;this.createdAt=createdAt;
        }
    }
    public AgentStore(Context context) { super(context.getApplicationContext(),DB,null,3); }
    @Override public void onCreate(SQLiteDatabase db) {
        db.execSQL("CREATE TABLE agents(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,instructions TEXT NOT NULL,model TEXT NOT NULL DEFAULT 'gemini-2.5-flash',enabled INTEGER NOT NULL DEFAULT 1,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL)");
        db.execSQL("CREATE TABLE messages(id INTEGER PRIMARY KEY AUTOINCREMENT,agent_id INTEGER NOT NULL,role TEXT NOT NULL CHECK(role IN ('user','model')),content TEXT NOT NULL,created_at INTEGER NOT NULL,FOREIGN KEY(agent_id) REFERENCES agents(id) ON DELETE CASCADE)");
        db.execSQL("CREATE INDEX agent_messages_idx ON messages(agent_id,created_at DESC)");
        createTaskAndRunTables(db);
        createAgentExtras(db);
    }
    @Override public void onUpgrade(SQLiteDatabase db,int oldVersion,int newVersion) {
        if(oldVersion<2) createTaskAndRunTables(db);
        if(oldVersion<3) createAgentExtras(db);
    }
    private static void createTaskAndRunTables(SQLiteDatabase db) {
        db.execSQL("CREATE TABLE IF NOT EXISTS agent_tasks(id INTEGER PRIMARY KEY AUTOINCREMENT,agent_id INTEGER NOT NULL,description TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','active','completed','failed')),created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL)");
        db.execSQL("CREATE INDEX IF NOT EXISTS agent_tasks_idx ON agent_tasks(agent_id,status,created_at DESC)");
        db.execSQL("CREATE TABLE IF NOT EXISTS agent_runs(id INTEGER PRIMARY KEY AUTOINCREMENT,agent_id INTEGER NOT NULL,task_id INTEGER NOT NULL DEFAULT 0,task_description TEXT NOT NULL,status TEXT NOT NULL CHECK(status IN ('running','completed','failed')),output TEXT NOT NULL DEFAULT '',error TEXT NOT NULL DEFAULT '',started_at INTEGER NOT NULL,finished_at INTEGER NOT NULL DEFAULT 0)");
        db.execSQL("CREATE INDEX IF NOT EXISTS agent_runs_idx ON agent_runs(agent_id,started_at DESC)");
    }
    private static void createAgentExtras(SQLiteDatabase db) {
        db.execSQL("CREATE TABLE IF NOT EXISTS agent_schedules(id INTEGER PRIMARY KEY AUTOINCREMENT,agent_id INTEGER NOT NULL,prompt TEXT NOT NULL,due_at INTEGER NOT NULL,interval_ms INTEGER NOT NULL DEFAULT 0,enabled INTEGER NOT NULL DEFAULT 1,last_run_at INTEGER NOT NULL DEFAULT 0)");
        db.execSQL("CREATE INDEX IF NOT EXISTS agent_schedules_idx ON agent_schedules(enabled,due_at)");
        db.execSQL("CREATE TABLE IF NOT EXISTS agent_learning(id INTEGER PRIMARY KEY AUTOINCREMENT,agent_id INTEGER NOT NULL,content TEXT NOT NULL,source TEXT NOT NULL,created_at INTEGER NOT NULL)");
        db.execSQL("CREATE INDEX IF NOT EXISTS agent_learning_idx ON agent_learning(agent_id,created_at DESC)");
        db.execSQL("CREATE TABLE IF NOT EXISTS agent_traces(id INTEGER PRIMARY KEY AUTOINCREMENT,agent_id INTEGER NOT NULL,run_id INTEGER NOT NULL,event TEXT NOT NULL,detail TEXT NOT NULL,created_at INTEGER NOT NULL)");
        db.execSQL("CREATE INDEX IF NOT EXISTS agent_traces_idx ON agent_traces(agent_id,created_at DESC)");
        db.execSQL("CREATE TABLE IF NOT EXISTS agent_channels(id INTEGER PRIMARY KEY AUTOINCREMENT,agent_id INTEGER NOT NULL,type TEXT NOT NULL,destination TEXT NOT NULL DEFAULT '',enabled INTEGER NOT NULL DEFAULT 1,created_at INTEGER NOT NULL,UNIQUE(agent_id,type,destination))");
        db.execSQL("CREATE TABLE IF NOT EXISTS agent_tools(tool_key TEXT PRIMARY KEY,label TEXT NOT NULL,description TEXT NOT NULL,enabled INTEGER NOT NULL DEFAULT 0)");
        String[][] tools={{"clock","वेळ आणि तारीख","फोनवरील स्थानिक तारीख व वेळ दाखवणे"},{"notes_search","नोंदी शोध","फोनमधील SHIVAM नोंदींमध्ये शोध"},{"tasks_list","कामांची यादी","SHIVAM Work Organizer मधील कामे पाहणे"}};
        for(String[] t:tools){ContentValues v=new ContentValues();v.put("tool_key",t[0]);v.put("label",t[1]);v.put("description",t[2]);v.put("enabled",0);db.insertWithOnConflict("agent_tools",null,v,SQLiteDatabase.CONFLICT_IGNORE);}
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
        try {String[] arg={String.valueOf(id)};db.delete("messages","agent_id=?",arg);db.delete("agent_tasks","agent_id=?",arg);db.delete("agent_runs","agent_id=?",arg);db.delete("agent_schedules","agent_id=?",arg);db.delete("agent_learning","agent_id=?",arg);db.delete("agent_traces","agent_id=?",arg);db.delete("agent_channels","agent_id=?",arg);int count=db.delete("agents","id=?",arg);db.setTransactionSuccessful();return count==1;}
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
    public synchronized long createSchedule(long agentId,String prompt,long dueAt,long intervalMs) {
        if(get(agentId)==null)throw new IllegalArgumentException("Agent सापडला नाही.");
        if(prompt==null||prompt.trim().length()<3||prompt.trim().length()>2000)throw new IllegalArgumentException("वेळापत्रक सूचना ३ ते २००० अक्षरांच्या असाव्यात.");
        if(dueAt<=System.currentTimeMillis()||intervalMs<0||(intervalMs>0&&intervalMs<15*60*1000L))throw new IllegalArgumentException("वेळ भविष्यातील असावी; पुनरावृत्ती किमान १५ मिनिटांची असावी.");
        ContentValues v=new ContentValues();v.put("agent_id",agentId);v.put("prompt",prompt.trim());v.put("due_at",dueAt);v.put("interval_ms",intervalMs);v.put("enabled",1);v.put("last_run_at",0);
        return getWritableDatabase().insertOrThrow("agent_schedules",null,v);
    }
    public synchronized boolean setScheduleEnabled(long id,boolean enabled){ContentValues v=new ContentValues();v.put("enabled",enabled?1:0);return getWritableDatabase().update("agent_schedules",v,"id=?",new String[]{String.valueOf(id)})==1;}
    public synchronized boolean deleteSchedule(long id){return getWritableDatabase().delete("agent_schedules","id=?",new String[]{String.valueOf(id)})==1;}
    public synchronized List<Schedule> schedules(long agentId){
        ArrayList<Schedule> out=new ArrayList<>();try(Cursor c=getReadableDatabase().query("agent_schedules",null,"agent_id=?",new String[]{String.valueOf(agentId)},null,null,"due_at ASC")){
            while(c.moveToNext())out.add(new Schedule(c.getLong(c.getColumnIndexOrThrow("id")),c.getLong(c.getColumnIndexOrThrow("agent_id")),c.getString(c.getColumnIndexOrThrow("prompt")),c.getLong(c.getColumnIndexOrThrow("due_at")),c.getLong(c.getColumnIndexOrThrow("interval_ms")),c.getInt(c.getColumnIndexOrThrow("enabled"))!=0,c.getLong(c.getColumnIndexOrThrow("last_run_at"))));
        }return out;
    }
    public synchronized Schedule schedule(long id){
        try(Cursor c=getReadableDatabase().query("agent_schedules",null,"id=?",new String[]{String.valueOf(id)},null,null,null,"1")){
            return c.moveToFirst()?new Schedule(c.getLong(c.getColumnIndexOrThrow("id")),c.getLong(c.getColumnIndexOrThrow("agent_id")),c.getString(c.getColumnIndexOrThrow("prompt")),c.getLong(c.getColumnIndexOrThrow("due_at")),c.getLong(c.getColumnIndexOrThrow("interval_ms")),c.getInt(c.getColumnIndexOrThrow("enabled"))!=0,c.getLong(c.getColumnIndexOrThrow("last_run_at"))):null;
        }
    }
    public synchronized List<Schedule> allEnabledSchedules(){
        ArrayList<Schedule> out=new ArrayList<>();try(Cursor c=getReadableDatabase().query("agent_schedules",null,"enabled=1",null,null,null,"due_at ASC")){
            while(c.moveToNext())out.add(new Schedule(c.getLong(c.getColumnIndexOrThrow("id")),c.getLong(c.getColumnIndexOrThrow("agent_id")),c.getString(c.getColumnIndexOrThrow("prompt")),c.getLong(c.getColumnIndexOrThrow("due_at")),c.getLong(c.getColumnIndexOrThrow("interval_ms")),true,c.getLong(c.getColumnIndexOrThrow("last_run_at"))));
        }return out;
    }
    public synchronized List<Schedule> dueSchedules(long now){
        ArrayList<Schedule> out=new ArrayList<>();try(Cursor c=getReadableDatabase().query("agent_schedules",null,"enabled=1 AND due_at<=?",new String[]{String.valueOf(now)},null,null,"due_at ASC")){
            while(c.moveToNext())out.add(new Schedule(c.getLong(c.getColumnIndexOrThrow("id")),c.getLong(c.getColumnIndexOrThrow("agent_id")),c.getString(c.getColumnIndexOrThrow("prompt")),c.getLong(c.getColumnIndexOrThrow("due_at")),c.getLong(c.getColumnIndexOrThrow("interval_ms")),true,c.getLong(c.getColumnIndexOrThrow("last_run_at"))));
        }return out;
    }
    public synchronized void markScheduleRun(long id,long nextDue,long ranAt){
        ContentValues v=new ContentValues();v.put("last_run_at",ranAt);if(nextDue<=0)v.put("enabled",0);else v.put("due_at",nextDue);
        getWritableDatabase().update("agent_schedules",v,"id=?",new String[]{String.valueOf(id)});
    }
    public synchronized long addLearning(long agentId,String content,String source,boolean consent){
        if(!consent)throw new SecurityException("Learning जतन करण्यासाठी स्पष्ट संमती आवश्यक आहे.");
        if(get(agentId)==null)throw new IllegalArgumentException("Agent सापडला नाही.");
        if(content==null||content.trim().length()<3||content.trim().length()>4000)throw new IllegalArgumentException("Learning मजकूर ३ ते ४००० अक्षरांचा असावा.");
        String lower=content.toLowerCase(java.util.Locale.ROOT);
        for(String secret:new String[]{"password","passcode","api key","api_key","secret","token","bearer","private key","otp","cvv","aadhaar","pan card","bank account","credit card"})
            if(lower.contains(secret))throw new IllegalArgumentException("गुप्त किंवा संवेदनशील माहिती Learning मध्ये जतन करता येत नाही.");
        if(lower.matches("(?s).*\\b\\d{12}\\b.*")||lower.matches("(?s).*\\b\\d{16}\\b.*"))
            throw new IllegalArgumentException("संख्या स्वरूपातील संवेदनशील माहिती Learning मध्ये जतन करता येत नाही.");
        ContentValues v=new ContentValues();v.put("agent_id",agentId);v.put("content",content.trim());v.put("source",source==null?"manual":source);v.put("created_at",System.currentTimeMillis());
        long id=getWritableDatabase().insertOrThrow("agent_learning",null,v);
        getWritableDatabase().execSQL("DELETE FROM agent_learning WHERE agent_id=? AND id NOT IN (SELECT id FROM agent_learning WHERE agent_id=? ORDER BY created_at DESC,id DESC LIMIT 200)",new Object[]{agentId,agentId});
        return id;
    }
    public synchronized List<Learning> learning(long agentId,int limit){
        ArrayList<Learning> out=new ArrayList<>();int n=Math.max(1,Math.min(100,limit));try(Cursor c=getReadableDatabase().query("agent_learning",null,"agent_id=?",new String[]{String.valueOf(agentId)},null,null,"created_at DESC,id DESC",String.valueOf(n))){
            while(c.moveToNext())out.add(new Learning(c.getLong(c.getColumnIndexOrThrow("id")),c.getLong(c.getColumnIndexOrThrow("agent_id")),c.getString(c.getColumnIndexOrThrow("content")),c.getString(c.getColumnIndexOrThrow("source")),c.getLong(c.getColumnIndexOrThrow("created_at"))));
        }return out;
    }
    public synchronized boolean deleteLearning(long id){return getWritableDatabase().delete("agent_learning","id=?",new String[]{String.valueOf(id)})==1;}
    public synchronized void addTrace(long agentId,long runId,String event,String detail){
        ContentValues v=new ContentValues();v.put("agent_id",agentId);v.put("run_id",runId);v.put("event",event==null?"event":event);v.put("detail",detail==null?"":detail);v.put("created_at",System.currentTimeMillis());getWritableDatabase().insertOrThrow("agent_traces",null,v);
    }
    public synchronized List<Trace> traces(long agentId,int limit){
        ArrayList<Trace> out=new ArrayList<>();int n=Math.max(1,Math.min(200,limit));try(Cursor c=getReadableDatabase().query("agent_traces",null,"agent_id=?",new String[]{String.valueOf(agentId)},null,null,"created_at DESC,id DESC",String.valueOf(n))){
            while(c.moveToNext())out.add(new Trace(c.getLong(c.getColumnIndexOrThrow("id")),c.getLong(c.getColumnIndexOrThrow("agent_id")),c.getLong(c.getColumnIndexOrThrow("run_id")),c.getString(c.getColumnIndexOrThrow("event")),c.getString(c.getColumnIndexOrThrow("detail")),c.getLong(c.getColumnIndexOrThrow("created_at"))));
        }return out;
    }
    public synchronized long setChannel(long agentId,String type,String destination,boolean enabled){
        if(get(agentId)==null)throw new IllegalArgumentException("Agent सापडला नाही.");
        if(!"in_app".equals(type)&&!"android_notification".equals(type))throw new IllegalArgumentException("सध्या फक्त स्थानिक सूचना चॅनेल उपलब्ध आहेत.");
        ContentValues v=new ContentValues();v.put("agent_id",agentId);v.put("type",type);v.put("destination",destination==null?"":destination.trim());v.put("enabled",enabled?1:0);v.put("created_at",System.currentTimeMillis());
        return getWritableDatabase().insertWithOnConflict("agent_channels",null,v,SQLiteDatabase.CONFLICT_REPLACE);
    }
    public synchronized List<Channel> channels(long agentId){
        ArrayList<Channel> out=new ArrayList<>();try(Cursor c=getReadableDatabase().query("agent_channels",null,"agent_id=?",new String[]{String.valueOf(agentId)},null,null,"type ASC")){
            while(c.moveToNext())out.add(new Channel(c.getLong(c.getColumnIndexOrThrow("id")),c.getLong(c.getColumnIndexOrThrow("agent_id")),c.getString(c.getColumnIndexOrThrow("type")),c.getString(c.getColumnIndexOrThrow("destination")),c.getInt(c.getColumnIndexOrThrow("enabled"))!=0,c.getLong(c.getColumnIndexOrThrow("created_at"))));
        }return out;
    }
    public synchronized List<Tool> tools(){
        ArrayList<Tool> out=new ArrayList<>();try(Cursor c=getReadableDatabase().query("agent_tools",null,null,null,null,null,"tool_key ASC")){
            while(c.moveToNext())out.add(new Tool(c.getString(c.getColumnIndexOrThrow("tool_key")),c.getString(c.getColumnIndexOrThrow("label")),c.getString(c.getColumnIndexOrThrow("description")),c.getInt(c.getColumnIndexOrThrow("enabled"))!=0));
        }return out;
    }
    public synchronized boolean setToolEnabled(String key,boolean enabled){
        if(!"clock".equals(key)&&!"notes_search".equals(key)&&!"tasks_list".equals(key))throw new IllegalArgumentException("हा सुरक्षित Tool परवानगी यादीत नाही.");
        ContentValues v=new ContentValues();v.put("enabled",enabled?1:0);return getWritableDatabase().update("agent_tools",v,"tool_key=?",new String[]{key})==1;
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
