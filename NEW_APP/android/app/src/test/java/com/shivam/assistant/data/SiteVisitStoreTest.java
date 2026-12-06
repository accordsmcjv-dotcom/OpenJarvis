package com.shivam.assistant.data;
import static org.junit.Assert.*;
import org.junit.Before;import org.junit.Test;import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;import org.robolectric.RuntimeEnvironment;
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
 @Test public void listIsBounded(){
  long due=System.currentTimeMillis()+60000;for(int i=0;i<4;i++)store.create("site"+i,"https://example.com","","",due+i);
  assertEquals(2,store.list("all",2).size());assertTrue(store.list("all",0).size()>=1);
 }
}
