package com.shivam.assistant.data;

import static org.junit.Assert.*;
import android.content.Context;
import org.junit.After;
import org.junit.Before;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;

@RunWith(RobolectricTestRunner.class)
public class ApprovalStoreTest {
    private Context context;
    private ApprovalStore store;
    @Before public void setUp(){context=RuntimeEnvironment.getApplication();context.deleteDatabase("shivam_approvals.db");store=new ApprovalStore(context);}
    @After public void tearDown(){if(store!=null)store.close();context.deleteDatabase("shivam_approvals.db");}

    @Test public void createsListsAndRecordsExplicitDecision(){
        long id=store.create("फाइल पाठवणे","बाह्य व्यक्तीला फाइल पाठवण्याची विनंती");
        assertEquals(1,store.list(ApprovalStore.PENDING,20).size());
        ApprovalStore.Request item=store.list("",20).get(0);
        assertEquals("फाइल पाठवणे",item.title);
        assertEquals("बाह्य व्यक्तीला फाइल पाठवण्याची विनंती",item.details);
        assertTrue(store.decide(id,ApprovalStore.APPROVED));
        assertEquals(0,store.list(ApprovalStore.PENDING,20).size());
        assertEquals(1,store.list(ApprovalStore.APPROVED,20).size());
        assertFalse(store.decide(id,ApprovalStore.REJECTED));
        assertEquals(ApprovalStore.APPROVED,store.list("",20).get(0).status);
    }
    @Test public void rejectsInvalidInputAndDecision(){
        assertThrows(IllegalArgumentException.class,()->store.create(" ",""));
        assertThrows(IllegalArgumentException.class,()->store.create("Title",repeat('x',4001)));
        long id=store.create("Request","");
        assertThrows(IllegalArgumentException.class,()->store.decide(id,"execute"));
        assertThrows(IllegalArgumentException.class,()->store.list("unknown",10));
    }
    @Test public void deletesAndClampsListSize(){
        long id=store.create("One","");
        store.create("Two","");
        assertEquals(1,store.list("",1).size());
        assertTrue(store.delete(id));
        assertFalse(store.delete(id));
        assertEquals(1,store.list("",300).size());
    }
    private static String repeat(char c,int n){StringBuilder s=new StringBuilder(n);for(int i=0;i<n;i++)s.append(c);return s.toString();}
}
