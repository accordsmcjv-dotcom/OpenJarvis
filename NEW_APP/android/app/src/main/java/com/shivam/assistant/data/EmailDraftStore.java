package com.shivam.assistant.data;
import android.content.ContentValues;import android.content.Context;import android.database.Cursor;import android.database.sqlite.SQLiteDatabase;import android.database.sqlite.SQLiteOpenHelper;import java.util.ArrayList;import java.util.List;
/** Private offline email draft store. Sending is always handed off to the user's mail app. */
public final class EmailDraftStore extends SQLiteOpenHelper {
 public static final class Draft { public final long id,updatedAt; public final String recipient,cc,subject,body; Draft(long i,String r,String c,String s,String b,long u){id=i;recipient=r;cc=c;subject=s;body=b;updatedAt=u;} }
 public EmailDraftStore(Context c){super(c.getApplicationContext(),"shivam_email_drafts.db",null,1);}
 @Override public void onCreate(SQLiteDatabase d){d.execSQL("CREATE TABLE email_drafts(id INTEGER PRIMARY KEY AUTOINCREMENT,recipient TEXT NOT NULL DEFAULT '',cc TEXT NOT NULL DEFAULT '',subject TEXT NOT NULL,body TEXT NOT NULL,updated_at INTEGER NOT NULL)");}
 @Override public void onUpgrade(SQLiteDatabase d,int oldVersion,int newVersion){}
 private void validate(String to,String cc,String subject,String body){if(to==null||to.length()>1000||cc!=null&&cc.length()>1000)throw new IllegalArgumentException("ईमेल पत्ता तपासा.");if(subject==null||subject.trim().isEmpty()||subject.length()>240)throw new IllegalArgumentException("विषय आवश्यक आहे.");if(body==null||body.trim().isEmpty()||body.length()>20000)throw new IllegalArgumentException("ईमेल मजकूर आवश्यक आहे.");}
 public synchronized long save(long id,String to,String cc,String subject,String body){validate(to,cc,subject,body);ContentValues v=new ContentValues();v.put("recipient",to.trim());v.put("cc",cc==null?"":cc.trim());v.put("subject",subject.trim());v.put("body",body);v.put("updated_at",System.currentTimeMillis());if(id>0){if(get(id)==null)throw new IllegalArgumentException("मसुदा सापडला नाही.");getWritableDatabase().update("email_drafts",v,"id=?",new String[]{String.valueOf(id)});return id;}return getWritableDatabase().insertOrThrow("email_drafts",null,v);}
 public synchronized boolean delete(long id){return getWritableDatabase().delete("email_drafts","id=?",new String[]{String.valueOf(id)})==1;}
 public synchronized Draft get(long id){try(Cursor c=getReadableDatabase().query("email_drafts",null,"id=?",new String[]{String.valueOf(id)},null,null,null,"1")){return c.moveToFirst()?read(c):null;}}
 private Draft read(Cursor c){return new Draft(c.getLong(0),c.getString(1),c.getString(2),c.getString(3),c.getString(4),c.getLong(5));}
 public synchronized List<Draft> list(int limit){List<Draft> out=new ArrayList<>();int n=Math.max(1,Math.min(limit,200));try(Cursor c=getReadableDatabase().query("email_drafts",null,null,null,null,null,"updated_at DESC",String.valueOf(n))){while(c.moveToNext())out.add(read(c));}return out;}
}
