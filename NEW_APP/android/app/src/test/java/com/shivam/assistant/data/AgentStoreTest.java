package com.shivam.assistant.data;

import android.content.Context;
import org.junit.Before;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.annotation.Config;
import java.util.List;
import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class)
@Config(sdk=35)
public class AgentStoreTest {
    private AgentStore store;
    @Before public void setUp() {
        Context context=RuntimeEnvironment.getApplication();
        context.deleteDatabase("shivam_agents.db");
        store=new AgentStore(context);
    }

    @Test public void createsEditsPausesAndDeletesAgent() {
        long id=store.create("अभ्यास सहाय्यक","विद्यार्थ्याला मराठीत सोप्या पद्धतीने शिकवा.");
        AgentStore.Agent a=store.get(id);
        assertNotNull(a);assertTrue(a.enabled);assertEquals("gemini-2.5-flash",a.model);
        assertTrue(store.update(id,"गणित सहाय्यक","गणिती उदाहरणे टप्प्याटप्प्याने समजावून सांगा."));
        assertEquals("गणित सहाय्यक",store.get(id).name);
        assertTrue(store.setEnabled(id,false));assertFalse(store.get(id).enabled);
        assertTrue(store.setEnabled(id,true));assertTrue(store.get(id).enabled);
        assertTrue(store.delete(id));assertNull(store.get(id));
    }

    @Test public void storesMessagesInConversationOrderAndClearsHistory() {
        long id=store.create("लेखन सहाय्यक","मराठी लेखन सुधारण्यास मदत करा.");
        store.addMessage(id,"user","पहिला प्रश्न");
        store.addMessage(id,"model","पहिले उत्तर");
        store.addMessage(id,"user","दुसरा प्रश्न");
        List<AgentStore.Message> messages=store.messages(id,10);
        assertEquals(3,messages.size());
        assertEquals("user",messages.get(0).role);assertEquals("पहिला प्रश्न",messages.get(0).content);
        assertEquals("model",messages.get(1).role);assertEquals("दुसरा प्रश्न",messages.get(2).content);
        store.clearMessages(id);assertTrue(store.messages(id,10).isEmpty());
    }

    @Test public void enforcesAgentAndMessageValidation() {
        try{store.create("x","अपुरे");fail();}catch(IllegalArgumentException expected){}
        try{store.create("वैध नाव","");fail();}catch(IllegalArgumentException expected){}
        long id=store.create("वैध सहाय्यक","दिलेल्या विषयावर स्पष्ट उत्तर द्या.");
        try{store.addMessage(id,"system","नको");fail();}catch(IllegalArgumentException expected){}
        try{store.addMessage(id,"user"," ");fail();}catch(IllegalArgumentException expected){}
        try{store.addMessage(999,"user","अनोळखी Agent");fail();}catch(IllegalArgumentException expected){}
    }

    @Test public void deletesAgentConversationAndListsMostRecentlyUpdatedFirst() {
        long first=store.create("पहिला सहाय्यक","पहिल्या सहाय्यकाची सूचना स्पष्ट ठेवा.");
        long second=store.create("दुसरा सहाय्यक","दुसऱ्या सहाय्यकाची सूचना स्पष्ट ठेवा.");
        store.addMessage(first,"user","जुना इतिहास");
        assertEquals(second,store.list().get(0).id);
        assertTrue(store.delete(first));
        assertTrue(store.messages(first,10).isEmpty());
        assertEquals(1,store.list().size());
    }
}
