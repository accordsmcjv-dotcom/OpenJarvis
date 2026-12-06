package com.shivam.assistant.data;
import static org.junit.Assert.*;import org.junit.Before;import org.junit.Test;import org.junit.runner.RunWith;import org.robolectric.RobolectricTestRunner;import org.robolectric.RuntimeEnvironment;
@RunWith(RobolectricTestRunner.class) public class FollowUpStoreTest{
 private FollowUpStore s;@Before public void setup(){s=new FollowUpStore(RuntimeEnvironment.getApplication());s.getWritableDatabase().delete("followups",null,null);}
 @Test public void lifecycleAndStatusFilters(){long id=s.create("Asha","Acme","Proposal","Send revised quote",System.currentTimeMillis()+86400000,"call notes");assertEquals(1,s.list("open",20).size());assertTrue(s.updateStatus(id,"waiting"));assertEquals("waiting",s.get(id).status);assertTrue(s.updateStatus(id,"done"));assertEquals(1,s.list("done",20).size());assertTrue(s.delete(id));assertNull(s.get(id));}
 @Test public void requiredFieldsAndStatusAreValidated(){assertThrows(IllegalArgumentException.class,()->s.create("","","","",0,""));long id=s.create("Contact","","Topic","Next step",0,"");assertThrows(IllegalArgumentException.class,()->s.updateStatus(id,"other"));assertEquals(1,s.list("all",999).size());}
}