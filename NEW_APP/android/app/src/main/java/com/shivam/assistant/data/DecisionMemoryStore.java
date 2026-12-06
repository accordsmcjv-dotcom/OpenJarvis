package com.shivam.assistant.data;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import java.util.ArrayList;
import java.util.List;

/** Private offline decision journal. */
public final class DecisionMemoryStore extends SQLiteOpenHelper {
    private static final String DB = "shivam_decisions.db";
    public static final class Decision {
        public final long id, reviewAt, createdAt, updatedAt;
        public final String title, context, options, chosen, rationale, outcome;
        Decision(long id, String title, String context, String options, String chosen, String rationale, String outcome, long reviewAt, long createdAt, long updatedAt) {
            this.id=id; this.title=title; this.context=context; this.options=options; this.chosen=chosen; this.rationale=rationale; this.outcome=outcome; this.reviewAt=reviewAt; this.createdAt=createdAt; this.updatedAt=updatedAt;
        }
    }
    public DecisionMemoryStore(Context context) { super(context.getApplicationContext(), DB, null, 1); }
    @Override public void onCreate(SQLiteDatabase db) {
        db.execSQL("CREATE TABLE decisions(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,context TEXT NOT NULL DEFAULT '',options TEXT NOT NULL DEFAULT '',chosen TEXT NOT NULL,rationale TEXT NOT NULL DEFAULT '',outcome TEXT NOT NULL DEFAULT '',review_at INTEGER NOT NULL DEFAULT 0,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL)");
        db.execSQL("CREATE INDEX decisions_review_idx ON decisions(review_at,updated_at DESC)");
    }
    @Override public void onUpgrade(SQLiteDatabase db,int oldVersion,int newVersion) {}
    public synchronized long create(String title,String context,String options,String chosen,String rationale,long reviewAt) {
        validate(title,chosen,reviewAt); long now=System.currentTimeMillis(); ContentValues v=new ContentValues();
        v.put("title",title.trim());v.put("context",safe(context));v.put("options",safe(options));v.put("chosen",chosen.trim());v.put("rationale",safe(rationale));v.put("outcome","");v.put("review_at",reviewAt);v.put("created_at",now);v.put("updated_at",now);
        return getWritableDatabase().insertOrThrow("decisions",null,v);
    }
    public synchronized boolean updateOutcome(long id,String outcome) {
        if(outcome!=null&&outcome.length()>4000)throw new IllegalArgumentException("परिणाम ४००० अक्षरांपेक्षा मोठा नसावा.");
        ContentValues v=new ContentValues();v.put("outcome",safe(outcome));v.put("updated_at",System.currentTimeMillis());
        return getWritableDatabase().update("decisions",v,"id=?",new String[]{String.valueOf(id)})==1;
    }
    public synchronized boolean delete(long id) { return getWritableDatabase().delete("decisions","id=?",new String[]{String.valueOf(id)})==1; }
    public synchronized List<Decision> search(String query,int limit) {
        int n=Math.max(1,Math.min(500,limit));ArrayList<Decision> out=new ArrayList<>();String q=safe(query);
        String where=null;String[] args=null;
        if(!q.isEmpty()){where="title LIKE ? OR context LIKE ? OR options LIKE ? OR chosen LIKE ? OR rationale LIKE ? OR outcome LIKE ?";String p="%"+q+"%";args=new String[]{p,p,p,p,p,p};}
        String sql="SELECT id,title,context,options,chosen,rationale,outcome,review_at,created_at,updated_at FROM decisions"+(where==null?"":" WHERE "+where)+" ORDER BY CASE WHEN review_at>0 THEN review_at ELSE 9223372036854775807 END ASC,updated_at DESC LIMIT ?"; String[] rawArgs=new String[(args==null?0:args.length)+1]; if(args!=null)System.arraycopy(args,0,rawArgs,0,args.length);rawArgs[rawArgs.length-1]=String.valueOf(n);\n        try(Cursor c=getReadableDatabase().rawQuery(sql,rawArgs)){
            while(c.moveToNext())out.add(new Decision(c.getLong(0),c.getString(1),c.getString(2),c.getString(3),c.getString(4),c.getString(5),c.getString(6),c.getLong(7),c.getLong(8),c.getLong(9)));
        }return out;
    }
    private static String safe(String value){return value==null?"":value.trim();}
    private static void validate(String title,String chosen,long reviewAt){
        if(title==null||title.trim().isEmpty()||title.trim().length()>180)throw new IllegalArgumentException("निर्णयाचे नाव आवश्यक आहे (कमाल १८० अक्षरे).");
        if(chosen==null||chosen.trim().isEmpty()||chosen.trim().length()>2000)throw new IllegalArgumentException("निवडलेला पर्याय आवश्यक आहे.");
        if(reviewAt<0)throw new IllegalArgumentException("पुनरावलोकन तारीख अवैध आहे.");
        if(safe(title).length()>180||safe(chosen).length()>2000)throw new IllegalArgumentException("मजकूर मर्यादा ओलांडली आहे.");
    }
}
