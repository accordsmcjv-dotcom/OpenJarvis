package com.shivam.assistant.data;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import java.util.ArrayList;
import java.util.List;

/** Private offline site-visit planner; it never opens a site or sends network requests. */
public final class SiteVisitStore extends SQLiteOpenHelper {
    private static final String DB="shivam_site_visits.db";
    public static final class Visit {
        public final long id, plannedAt, visitedAt, createdAt;
        public final String siteName, url, purpose, notes, status;
        Visit(long id,String name,String url,String purpose,String notes,long planned,long visited,String status,long created) {
            this.id=id;siteName=name;this.url=url;this.purpose=purpose;this.notes=notes;
            plannedAt=planned;visitedAt=visited;this.status=status;createdAt=created;
        }
    }
    public SiteVisitStore(Context c){super(c.getApplicationContext(),DB,null,1);}
    @Override public void onCreate(SQLiteDatabase db){
        db.execSQL("CREATE TABLE visits(id INTEGER PRIMARY KEY AUTOINCREMENT,site_name TEXT NOT NULL,url TEXT NOT NULL DEFAULT '',purpose TEXT NOT NULL DEFAULT '',notes TEXT NOT NULL DEFAULT '',planned_at INTEGER NOT NULL,visited_at INTEGER NOT NULL DEFAULT 0,status TEXT NOT NULL DEFAULT 'planned',created_at INTEGER NOT NULL)");
        db.execSQL("CREATE INDEX visits_planned_idx ON visits(status,planned_at)");
    }
    @Override public void onUpgrade(SQLiteDatabase db,int oldVersion,int newVersion){}
    private void validate(String name,String url,String purpose,String notes,long planned){
        if(name==null||name.trim().isEmpty()||name.trim().length()>180)throw new IllegalArgumentException("साइटचे नाव आवश्यक आहे (कमाल १८० अक्षरे).");
        if(url!=null&&!url.trim().isEmpty()){
            if(url.length()>2048)throw new IllegalArgumentException("वेबसाइट पत्ता खूप मोठा आहे.");
            android.net.Uri u=android.net.Uri.parse(url.trim());
            if(!("https".equalsIgnoreCase(u.getScheme())||"http".equalsIgnoreCase(u.getScheme()))||u.getHost()==null||u.getUserInfo()!=null)throw new IllegalArgumentException("फक्त योग्य HTTP/HTTPS वेबसाइट पत्ता द्या.");
        }
        if(purpose!=null&&purpose.length()>500)throw new IllegalArgumentException("उद्देश खूप मोठा आहे.");
        if(notes!=null&&notes.length()>4000)throw new IllegalArgumentException("नोंद खूप मोठी आहे.");
        if(planned<=0)throw new IllegalArgumentException("भेटीची योग्य तारीख व वेळ द्या.");
    }
    public synchronized long create(String name,String url,String purpose,String notes,long planned){
        validate(name,url,purpose,notes,planned);ContentValues v=new ContentValues();
        v.put("site_name",name.trim());v.put("url",url==null?"":url.trim());v.put("purpose",purpose==null?"":purpose.trim());
        v.put("notes",notes==null?"":notes);v.put("planned_at",planned);v.put("visited_at",0);
        v.put("status","planned");v.put("created_at",System.currentTimeMillis());
        return getWritableDatabase().insertOrThrow("visits",null,v);
    }
    public synchronized boolean update(long id,String name,String url,String purpose,String notes,long planned){
        validate(name,url,purpose,notes,planned);ContentValues v=new ContentValues();
        v.put("site_name",name.trim());v.put("url",url==null?"":url.trim());v.put("purpose",purpose==null?"":purpose.trim());
        v.put("notes",notes==null?"":notes);v.put("planned_at",planned);
        return getWritableDatabase().update("visits",v,"id=?",new String[]{String.valueOf(id)})==1;
    }
    public synchronized boolean setStatus(long id,String status){
        if(!"planned".equals(status)&&!"visited".equals(status)&&!"cancelled".equals(status))throw new IllegalArgumentException("भेटीची स्थिती चुकीची आहे.");
        ContentValues v=new ContentValues();v.put("status",status);v.put("visited_at","visited".equals(status)?System.currentTimeMillis():0);
        return getWritableDatabase().update("visits",v,"id=?",new String[]{String.valueOf(id)})==1;
    }
    public synchronized boolean delete(long id){return getWritableDatabase().delete("visits","id=?",new String[]{String.valueOf(id)})==1;}
    public synchronized List<Visit> list(String status,int limit){
        int n=Math.max(1,Math.min(limit,500));List<Visit> out=new ArrayList<>();
        String where="all".equals(status)?null:"status=?";
        String[] args=where==null?null:new String[]{status};
        try(Cursor c=getReadableDatabase().query("visits",null,where,args,null,null,"planned_at ASC",String.valueOf(n))){
            while(c.moveToNext())out.add(new Visit(c.getLong(0),c.getString(1),c.getString(2),c.getString(3),c.getString(4),c.getLong(5),c.getLong(6),c.getString(7),c.getLong(8)));
        }return out;
    }
}
