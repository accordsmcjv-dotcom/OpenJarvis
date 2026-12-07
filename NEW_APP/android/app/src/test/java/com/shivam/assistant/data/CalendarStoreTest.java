package com.shivam.assistant.data;
import static org.junit.Assert.*;
import org.junit.Before;import org.junit.Test;import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;import org.robolectric.RuntimeEnvironment;
@RunWith(RobolectricTestRunner.class)
public class CalendarStoreTest {
 private CalendarStore store;
 @Before public void setup(){store=new CalendarStore(RuntimeEnvironment.getApplication());store.getWritableDatabase().delete("events",null,null);}
 @Test public void createListUpdateDelete(){long now=System.currentTimeMillis()+10000;long id=store.create("Meeting","notes","office",now,now+3600000);assertEquals(1,store.list(now-1,now+100000,20).size());assertTrue(store.update(id,"Call","","home",now+20000,now+40000));assertEquals("Call",store.list(now,now+100000,20).get(0).title);assertTrue(store.delete(id));assertTrue(store.list(now,now+100000,20).isEmpty());}
 @Test public void detectsAlreadyImportedPhoneEvent(){
  long now=System.currentTimeMillis()+10000;
  store.create("फोन मीटिंग","","कार्यालय",now,now+3600000);
  assertTrue(store.existsSimilar("फोन मीटिंग",now,now+3600000,"कार्यालय"));
  assertFalse(store.existsSimilar("दुसरी मीटिंग",now,now+3600000,"कार्यालय"));
 }
 @Test public void validatesDatesAndLimits(){long now=System.currentTimeMillis()+10000;assertThrows(IllegalArgumentException.class,()->store.create("","", "",now,now));assertThrows(IllegalArgumentException.class,()->store.create("bad","","",now,now-1));for(int i=0;i<3;i++)store.create("event"+i,"","",now+i,now+i);assertEquals(2,store.list(now-1,now+100,2).size());}
}