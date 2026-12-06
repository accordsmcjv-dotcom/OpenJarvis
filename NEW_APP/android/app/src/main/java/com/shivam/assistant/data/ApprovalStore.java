package com.shivam.assistant.data;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import java.util.ArrayList;
import java.util.List;

/** Private local approval queue. Approving a record never executes its requested action. */
public final class ApprovalStore extends SQLiteOpenHelper {
    private static final String DB = "shivam_approvals.db";
    public static final String PENDING="pending", APPROVED="approved", REJECTED="rejected";
    public static final class Request {
        public final long id, createdAt, updatedAt;
        public final String title, details, status;
        Request(long id,String title,String details,String status,long createdAt,long updatedAt){
            this.id=id;this.title=title;this.details=details;this.status=status;this.createdAt=createdAt;this.updatedAt=updatedAt;
        }
    }
    public ApprovalStore(Context context){super(context.getApplicationContext(),DB,null,1);}
    @Override public void onCreate(SQLiteDatabase db){
        db.execSQL("CREATE TABLE approvals(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,details TEXT NOT NULL DEFAULT '',status TEXT NOT NULL,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL)");
        db.execSQL("CREATE INDEX approvals_status_updated_idx ON approvals(status,updated_at DESC)");
    }
    @Override public void onUpgrade(SQLiteDatabase db,int oldVersion,int newVersion){}
    public synchronized long create(String title,String details){
        validate(title,details);long now=System.currentTimeMillis();ContentValues v=new ContentValues();
        v.put("title",title.trim());v.put("details",details==null?"":details.trim());v.put("status",PENDING);v.put("created_at",now);v.put("updated_at",now);
        return getWritableDatabase().insertOrThrow("approvals",null,v);
    }
    public synchronized boolean decide(long id,String decision){
        if(!APPROVED.equals(decision)&&!REJECTED.equals(decision))throw new IllegalArgumentException("मंजुरीचा निर्णय अवैध आहे.");
        ContentValues v=new ContentValues();v.put("status",decision);v.put("updated_at",System.currentTimeMillis());
        return getWritableDatabase().update("approvals",v,"id=? AND status=?",new String[]{String.valueOf(id),PENDING})==1;
    }
    public synchronized boolean delete(long id){return getWritableDatabase().delete("approvals","id=?",new String[]{String.valueOf(id)})==1;}
    public synchronized List<Request> list(String status,int limit){
        if(status!=null&&!status.isEmpty()&&!PENDING.equals(status)&&!APPROVED.equals(status)&&!REJECTED.equals(status))throw new IllegalArgumentException("स्थिती अवैध आहे.");
        int n=Math.max(1,Math.min(300,limit));ArrayList<Request> out=new ArrayList<>();
        String where=status==null||status.isEmpty()?null:"status=?";String[] args=where==null?null:new String[]{status};
        try(Cursor c=getReadableDatabase().query("approvals",new String[]{"id","title","details","status","created_at","updated_at"},where,args,null,null,"updated_at DESC",String.valueOf(n))){
            while(c.moveToNext())out.add(new Request(c.getLong(0),c.getString(1),c.getString(2),c.getString(3),c.getLong(4),c.getLong(5)));
        }return out;
    }
    private static void validate(String title,String details){
        if(title==null||title.trim().isEmpty()||title.trim().length()>180)throw new IllegalArgumentException("विनंतीचे नाव आवश्यक आहे (कमाल १८० अक्षरे).");
        if(details!=null&&details.length()>4000)throw new IllegalArgumentException("तपशील ४००० अक्षरांपेक्षा मोठे नसावेत.");
    }
}
