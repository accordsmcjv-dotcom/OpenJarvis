package com.shivam.assistant.data;

import static org.junit.Assert.*;
import android.content.Context;
import androidx.test.core.app.ApplicationProvider;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;

@RunWith(RobolectricTestRunner.class)
public class DecisionMemoryStoreTest {
    @Test public void savesSearchesAndUpdatesOutcome() {
        Context context=RuntimeEnvironment.getApplication();
        DecisionMemoryStore store=new DecisionMemoryStore(context);
        long id=store.create("شراء جهاز","الحاجة للعمل","جهاز أ؛ جهاز ب","جهاز ب","أفضل من حيث الأداء",System.currentTimeMillis()+86400000L);
        assertEquals(1,store.search("الأداء",20).size());
        assertTrue(store.updateOutcome(id,"النتيجة جيدة"));
        assertEquals("النتيجة جيدة",store.search("جيدة",20).get(0).outcome);
        assertTrue(store.delete(id));assertTrue(store.search("",20).isEmpty());store.close();
    }
    @Test public void validatesRequiredFieldsAndSearchLimit() {
        DecisionMemoryStore store=new DecisionMemoryStore(RuntimeEnvironment.getApplication());
        try { store.create(" ","","","اختيار","","",0);fail("blank title must fail"); } catch(IllegalArgumentException expected) {}
        store.create("قرار १","","","الخيار १","",0);
        store.create("قرار २","","","الخيار २","",0);
        assertEquals(1,store.search("",1).size());store.close();
    }
}
