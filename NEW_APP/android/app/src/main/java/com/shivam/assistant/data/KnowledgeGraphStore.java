package com.shivam.assistant.data;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import java.util.ArrayList;
import java.util.List;

/** User-authored local knowledge links; no automatic inference or cloud sync. */
public final class KnowledgeGraphStore extends SQLiteOpenHelper {
    private static final String DB="shivam_knowledge_graph.db";
    public static final class Link {
        public final long id,createdAt;
        public final String source,relation,target,notes;
        Link(long id,String source,String relation,String target,String notes,long createdAt){
            this.id=id;this.source=source;this.relation=relation;this.target=target;this.notes=notes;this.createdAt=createdAt;
        }
    }
    public KnowledgeGraphStore(Context c){super(c.getApplicationContext(),DB,null,1);}
    @Override public void onCreate(SQLiteDatabase db){
        db.execSQL("CREATE TABLE knowledge_links(id INTEGER PRIMARY KEY AUTOINCREMENT,source TEXT NOT NULL,relation TEXT NOT NULL,target TEXT NOT NULL,notes TEXT NOT NULL DEFAULT '',created_at INTEGER NOT NULL)");
        db.execSQL("CREATE INDEX knowledge_links_created_idx ON knowledge_links(created_at DESC)");
    }
    @Override public void onUpgrade(SQLiteDatabase db,int oldVersion,int newVersion){}
    public synchronized long create(String source,String relation,String target,String notes){
        validate(source,relation,target,notes);ContentValues v=new ContentValues();
        v.put("source",source.trim());v.put("relation",relation.trim());v.put("target",target.trim());v.put("notes",notes==null?"":notes.trim());v.put("created_at",System.currentTimeMillis());
        return getWritableDatabase().insertOrThrow("knowledge_links",null,v);
    }
    public synchronized boolean delete(long id){return getWritableDatabase().delete("knowledge_links","id=?",new String[]{String.valueOf(id)})==1;}
    public synchronized List<Link> search(String query,int limit){
        int n=Math.max(1,Math.min(300,limit));String q=query==null?"":query.trim();String where=null;String[] args=null;
        if(!q.isEmpty()){where="source LIKE ? OR relation LIKE ? OR target LIKE ? OR notes LIKE ?";String p="%"+q+"%";args=new String[]{p,p,p,p};}
        ArrayList<Link> out=new ArrayList<>();
        try(Cursor c=getReadableDatabase().query("knowledge_links",new String[]{"id","source","relation","target","notes","created_at"},where,args,null,null,"created_at DESC",String.valueOf(n))){
            while(c.moveToNext())out.add(new Link(c.getLong(0),c.getString(1),c.getString(2),c.getString(3),c.getString(4),c.getLong(5)));
        }return out;
    }
    private static void validate(String source,String relation,String target,String notes){
        if(source==null||source.trim().isEmpty()||source.trim().length()>160)throw new IllegalArgumentException("पहिला घटक आवश्यक आहे (कमाल १६० अक्षरे).");
        if(relation==null||relation.trim().isEmpty()||relation.trim().length()>100)throw new IllegalArgumentException("संबंध आवश्यक आहे (कमाल १०० अक्षरे).");
        if(target==null||target.trim().isEmpty()||target.trim().length()>160)throw new IllegalArgumentException("दुसरा घटक आवश्यक आहे (कमाल १६० अक्षरे).");
        if(notes!=null&&notes.length()>2000)throw new IllegalArgumentException("नोंद २००० अक्षरांपेक्षा मोठी नसावी.");
    }
}
