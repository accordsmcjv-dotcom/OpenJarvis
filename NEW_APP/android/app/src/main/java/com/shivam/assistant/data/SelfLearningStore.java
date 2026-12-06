package com.shivam.assistant.data;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import java.util.ArrayList;
import java.util.List;

/** Explicit-consent, on-device learning records. No network access. */
public final class SelfLearningStore extends SQLiteOpenHelper {
    private static final String DB="shivam_self_learning.db";
    public static final class Entry {
        public final long id, createdAt;
        public final String category,title,value;
        Entry(long id,String category,String title,String value,long createdAt) {
            this.id=id; this.category=category; this.title=title; this.value=value; this.createdAt=createdAt;
        }
    }
    public SelfLearningStore(Context c){super(c.getApplicationContext(),DB,null,1);}
    @Override public void onCreate(SQLiteDatabase db){
        db.execSQL("CREATE TABLE learning_meta(id INTEGER PRIMARY KEY CHECK(id=1),enabled INTEGER NOT NULL DEFAULT 0)");
        db.execSQL("INSERT INTO learning_meta(id,enabled) VALUES(1,0)");
        db.execSQL("CREATE TABLE learning_entries(id INTEGER PRIMARY KEY AUTOINCREMENT,category TEXT NOT NULL,title TEXT NOT NULL,value TEXT NOT NULL,created_at INTEGER NOT NULL)");
    }
    @Override public void onUpgrade(SQLiteDatabase db,int oldVersion,int newVersion){}
    public synchronized boolean isEnabled(){
        try(Cursor c=getReadableDatabase().rawQuery("SELECT enabled FROM learning_meta WHERE id=1",null)){return c.moveToFirst()&&c.getInt(0)==1;}
    }
    public synchronized void setEnabled(boolean enabled){
        ContentValues v=new ContentValues();v.put("enabled",enabled?1:0);
        getWritableDatabase().update("learning_meta",v,"id=1",null);
        if(!enabled)getWritableDatabase().delete("learning_entries",null,null);
    }
    public synchronized long add(String category,String title,String value){
        if(!isEnabled())throw new IllegalStateException("Self Learning सुरू करण्यासाठी आधी स्पष्ट संमती द्या.");
        if(!("preference".equals(category)||"routine".equals(category)||"workflow".equals(category)))
            throw new IllegalArgumentException("प्रकार योग्य निवडा.");
        if(title==null||title.trim().length()<2||title.length()>80||value==null||value.trim().length()<2||value.length()>500)
            throw new IllegalArgumentException("शीर्षक २–८० आणि माहिती २–५०० अक्षरांची असावी.");
        String all=(title+" "+value).toLowerCase(java.util.Locale.ROOT);
        String[] blocked={"password","पासवर्ड","otp","one time password","api key","secret key","credit card","cvv","aadhaar","आधार क्रमांक","pan number","पॅन क्रमांक","bank account","बँक खाते","medical diagnosis","रोगनिदान"};
        for(String word:blocked)if(all.contains(word))throw new IllegalArgumentException("पासवर्ड, आर्थिक, ओळखपत्र किंवा वैद्यकीय संवेदनशील माहिती जतन करू नका.");
        ContentValues v=new ContentValues();v.put("category",category);v.put("title",title.trim());v.put("value",value.trim());v.put("created_at",System.currentTimeMillis());
        return getWritableDatabase().insertOrThrow("learning_entries",null,v);
    }
    public synchronized boolean delete(long id){return getWritableDatabase().delete("learning_entries","id=?",new String[]{String.valueOf(id)})==1;}
    public synchronized List<Entry> list(int limit){
        ArrayList<Entry> out=new ArrayList<>();int n=Math.max(1,Math.min(200,limit));
        try(Cursor c=getReadableDatabase().query("learning_entries",new String[]{"id","category","title","value","created_at"},null,null,null,null,"created_at DESC",String.valueOf(n))){
            while(c.moveToNext())out.add(new Entry(c.getLong(0),c.getString(1),c.getString(2),c.getString(3),c.getLong(4)));
        }return out;
    }
    @Override public synchronized void close(){super.close();}
}
