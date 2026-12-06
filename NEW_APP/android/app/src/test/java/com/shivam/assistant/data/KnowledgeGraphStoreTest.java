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
public class KnowledgeGraphStoreTest {
    private Context context;
    private KnowledgeGraphStore store;
    @Before public void setUp(){context=RuntimeEnvironment.getApplication();context.deleteDatabase("shivam_knowledge_graph.db");store=new KnowledgeGraphStore(context);}
    @After public void tearDown(){if(store!=null)store.close();context.deleteDatabase("shivam_knowledge_graph.db");}
    @Test public void createsSearchesAndDeletesExplicitLinks(){
        long id=store.create("SHIVAM","वापरतो","Gemini","AI संवादासाठी");
        store.create("SHIVAM","आवाज","Swapnil J","");
        assertEquals(2,store.search("",20).size());
        assertEquals(1,store.search("Gemini",20).size());
        KnowledgeGraphStore.Link link=store.search("वापरतो",10).get(0);
        assertEquals("SHIVAM",link.source);assertEquals("Gemini",link.target);assertEquals("AI संवादासाठी",link.notes);
        assertTrue(store.delete(id));assertFalse(store.delete(id));assertEquals(1,store.search("",20).size());
    }
    @Test public void validatesFieldsAndCapsResults(){
        assertThrows(IllegalArgumentException.class,()->store.create(" ","rel","target",""));
        assertThrows(IllegalArgumentException.class,()->store.create("source","","target",""));
        assertThrows(IllegalArgumentException.class,()->store.create("source","rel"," ",""));
        assertThrows(IllegalArgumentException.class,()->store.create("source","rel","target",repeat('x',2001)));
        store.create("A","rel","B","");store.create("C","rel","D","");
        assertEquals(1,store.search("",1).size());
    }
    private static String repeat(char c,int n){StringBuilder b=new StringBuilder(n);for(int i=0;i<n;i++)b.append(c);return b.toString();}
}
