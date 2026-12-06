package com.shivam.assistant.data;
import static org.junit.Assert.*;import org.junit.Before;import org.junit.Test;import org.junit.runner.RunWith;import org.robolectric.RobolectricTestRunner;import org.robolectric.RuntimeEnvironment;
@RunWith(RobolectricTestRunner.class) public class GoalsStoreTest{
 private GoalsStore s;@Before public void setup(){s=new GoalsStore(RuntimeEnvironment.getApplication());s.getWritableDatabase().delete("goals",null,null);}
 @Test public void createProgressCompletePauseAndDelete(){long id=s.create("Read","daily",12);assertEquals(1,s.list("active",10).size());assertTrue(s.updateProgress(id,5));assertEquals(5,s.get(id).current);assertTrue(s.updateProgress(id,12));assertEquals("done",s.get(id).status);assertTrue(s.setStatus(id,"paused"));assertEquals("paused",s.get(id).status);assertTrue(s.delete(id));assertNull(s.get(id));}
 @Test public void validatesGoalAndProgress(){assertThrows(IllegalArgumentException.class,()->s.create("","",5));long id=s.create("goal","",5);assertThrows(IllegalArgumentException.class,()->s.updateProgress(id,6));assertThrows(IllegalArgumentException.class,()->s.setStatus(id,"random"));assertEquals(1,s.list("all",1000).size());}
}