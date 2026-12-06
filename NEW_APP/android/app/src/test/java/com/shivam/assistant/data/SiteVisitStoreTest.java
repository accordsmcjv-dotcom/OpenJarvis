package com.shivam.assistant.data;
import static org.junit.Assert.*;
import org.junit.Before;import org.junit.Test;import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;import org.robolectric.RuntimeEnvironment;
import android.content.Context;import android.database.Cursor;import android.database.sqlite.SQLiteDatabase;import android.database.sqlite.SQLiteOpenHelper;
@RunWith(RobolectricTestRunner.class)
public class SiteVisitStoreTest {
 private SiteVisitStore store;
 @Before public void setup(){store=new SiteVisitStore(RuntimeEnvironment.getApplication());store.getWritableDatabase().delete("visits",null,null);}
 @Test public void createUpdateStatusAndDelete(){
  long due=System.currentTimeMillis()+60000;long id=store.create("माझी वेबसाइट","https://example.com","तपासणी","नोंद",due);
  assertEquals(1,store.list("planned",10).size());assertTrue(store.update(id,"नवीन नाव","https://example.org","पुनर्तपासणी","",due+1000));
  assertEquals("नवीन नाव",store.list("planned",10).get(0).siteName);assertTrue(store.setReminderId(id,77));assertEquals(77,store.list("planned",10).get(0).reminderId);assertTrue(store.setStatus(id,"visited"));
  assertEquals("visited",store.list("visited",10).get(0).status);assertTrue(store.delete(id));assertTrue(store.list("all",10).isEmpty());
 }
 @Test public void rejectsUnsafeUrlsAndInvalidFields(){
  long due=System.currentTimeMillis()+60000;
  assertThrows(IllegalArgumentException.class,()->store.create("साइट","javascript:alert(1)","","",due));
  assertThrows(IllegalArgumentException.class,()->store.create("साइट","https://user:pass@example.com","","",due));
  assertThrows(IllegalArgumentException.class,()->store.create("","https://example.com","","",due));
  assertThrows(IllegalArgumentException.class,()->store.setStatus(1,"unknown"));
 }

 @Test public void upgradesVersionOneDatabaseWithReminderColumn(){
  store.close();Context context=RuntimeEnvironment.getApplication();context.deleteDatabase("shivam_site_visits.db");
  SQLiteOpenHelper legacy=new SQLiteOpenHelper(context,"shivam_site_visits.db",null,1){
   @Override public void onCreate(SQLiteDatabase db){db.execSQL("CREATE TABLE visits(id INTEGER PRIMARY KEY AUTOINCREMENT,site_name TEXT NOT NULL,url TEXT NOT NULL DEFAULT '',purpose TEXT NOT NULL DEFAULT '',notes TEXT NOT NULL DEFAULT '',planned_at INTEGER NOT NULL,visited_at INTEGER NOT NULL DEFAULT 0,status TEXT NOT NULL DEFAULT 'planned',created_at INTEGER NOT NULL)");db.execSQL("CREATE INDEX visits_planned_idx ON visits(status,planned_at)");}
   @Override public void onUpgrade(SQLiteDatabase db,int oldVersion,int newVersion){}
  };
  legacy.getWritableDatabase();legacy.close();
  SiteVisitStore migrated=new SiteVisitStore(context);boolean found=false;
  try(Cursor c=migrated.getReadableDatabase().rawQuery("PRAGMA table_info(visits)",null)){while(c.moveToNext())if("reminder_id".equals(c.getString(1)))found=true;}
  assertTrue(found);migrated.close();
 }
 @Test public void listIsBounded(){
  long due=System.currentTimeMillis()+60000;for(int i=0;i<4;i++)store.create("site"+i,"https://example.com","","",due+i);
  assertEquals(2,store.list("all",2).size());assertTrue(store.list("all",0).size()>=1);
 }
}
