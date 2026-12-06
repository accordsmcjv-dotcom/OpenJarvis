package com.shivam.assistant.data;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import org.json.JSONArray;
import org.json.JSONObject;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/** Local workflow templates and checklist progress; no background automation is run. */
public final class WorkflowStore extends SQLiteOpenHelper {
    private static final String DB="shivam_workflows.db";
    public static final class Step {
        public final String id,title;public final boolean done;
        Step(String id,String title,boolean done){this.id=id;this.title=title;this.done=done;}
    }
    public static final class Workflow {
        public final long id,createdAt,updatedAt;public final String title,template;public final List<Step> steps;
        Workflow(long id,String title,String template,List<Step> steps,long created,long updated){this.id=id;this.title=title;this.template=template;this.steps=steps;createdAt=created;updatedAt=updated;}
    }
    public WorkflowStore(Context c){super(c.getApplicationContext(),DB,null,1);}
    @Override public void onCreate(SQLiteDatabase db){
        db.execSQL("CREATE TABLE workflows(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,template TEXT NOT NULL,steps TEXT NOT NULL,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL)");
        db.execSQL("CREATE INDEX workflows_updated_idx ON workflows(updated_at DESC)");
    }
    @Override public void onUpgrade(SQLiteDatabase db,int oldVersion,int newVersion){}
    public synchronized long create(String title,String template,List<String> titles){
        validate(title,template,titles);JSONArray a=new JSONArray();
        for(String value:titles){JSONObject step=new JSONObject();try{step.put("id",UUID.randomUUID().toString());step.put("title",value.trim());step.put("done",false);a.put(step);}catch(Exception e){throw new IllegalArgumentException("Workflow टप्पा तयार झाला नाही.");}}
        long now=System.currentTimeMillis();ContentValues v=new ContentValues();v.put("title",title.trim());v.put("template",template==null?"custom":template.trim());v.put("steps",a.toString());v.put("created_at",now);v.put("updated_at",now);
        return getWritableDatabase().insertOrThrow("workflows",null,v);
    }
    public synchronized boolean setStepDone(long workflowId,String stepId,boolean done){
        Workflow w=get(workflowId);if(w==null)return false;JSONArray a=new JSONArray();boolean found=false;
        for(Step step:w.steps){JSONObject item=new JSONObject();try{item.put("id",step.id);item.put("title",step.title);item.put("done",step.id.equals(stepId)?done:step.done);if(step.id.equals(stepId))found=true;a.put(item);}catch(Exception e){return false;}}
        if(!found)return false;ContentValues v=new ContentValues();v.put("steps",a.toString());v.put("updated_at",System.currentTimeMillis());
        return getWritableDatabase().update("workflows",v,"id=?",new String[]{String.valueOf(workflowId)})==1;
    }
    public synchronized boolean delete(long id){return getWritableDatabase().delete("workflows","id=?",new String[]{String.valueOf(id)})==1;}
    public synchronized Workflow get(long id){
        try(Cursor c=getReadableDatabase().query("workflows",null,"id=?",new String[]{String.valueOf(id)},null,null,null,"1")){return c.moveToFirst()?read(c):null;}
    }
    public synchronized List<Workflow> list(int limit){
        int n=Math.max(1,Math.min(300,limit));ArrayList<Workflow> out=new ArrayList<>();
        try(Cursor c=getReadableDatabase().query("workflows",null,null,null,null,null,"updated_at DESC,id DESC",String.valueOf(n))){while(c.moveToNext())out.add(read(c));}
        return out;
    }
    private static Workflow read(Cursor c){
        ArrayList<Step> steps=new ArrayList<>();try{JSONArray a=new JSONArray(c.getString(3));for(int i=0;i<a.length();i++){JSONObject x=a.getJSONObject(i);steps.add(new Step(x.optString("id"),x.optString("title"),x.optBoolean("done",false)));}}catch(Exception ignored){}
        return new Workflow(c.getLong(0),c.getString(1),c.getString(2),steps,c.getLong(4),c.getLong(5));
    }
    private static void validate(String title,String template,List<String> steps){
        if(title==null||title.trim().isEmpty()||title.trim().length()>200)throw new IllegalArgumentException("Workflow चे नाव आवश्यक आहे (कमाल २०० अक्षरे).");
        if(template!=null&&template.length()>60)throw new IllegalArgumentException("Workflow नमुना अवैध आहे.");
        if(steps==null||steps.isEmpty()||steps.size()>40)throw new IllegalArgumentException("किमान १ आणि जास्तीत जास्त ४० टप्पे द्या.");
        int total=0;for(String step:steps){if(step==null||step.trim().isEmpty()||step.trim().length()>200)throw new IllegalArgumentException("प्रत्येक टप्पा १ ते २०० अक्षरांचा असावा.");total+=step.length();}
        if(total>8000)throw new IllegalArgumentException("Workflow टप्पे खूप मोठे आहेत.");
    }
}
