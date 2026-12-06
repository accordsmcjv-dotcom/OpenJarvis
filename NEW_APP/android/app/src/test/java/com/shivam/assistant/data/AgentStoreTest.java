package com.shivam.assistant.data;

import android.content.Context;
import android.database.sqlite.SQLiteDatabase;
import android.content.ContentValues;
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

    @Test public void createsUpdatesAndDeletesTasksWithRunHistory() {
        long agent=store.create("काम सहाय्यक","दिलेली कामे विचारपूर्वक पूर्ण करा.");
        long task=store.createTask(agent,"या विषयावर संक्षिप्त अहवाल तयार करा.");
        assertEquals(1,store.tasks(agent).size());
        assertEquals("pending",store.tasks(agent).get(0).status);
        assertTrue(store.setTaskStatus(task,"active"));
        long run=store.startRun(agent,task,"या विषयावर संक्षिप्त अहवाल तयार करा.");
        assertEquals("running",store.runs(agent,10).get(0).status);
        assertTrue(store.finishRun(run,"अहवाल तयार झाला.",null));
        assertTrue(store.setTaskStatus(task,"completed"));
        AgentStore.Run saved=store.runs(agent,10).get(0);
        assertEquals("completed",saved.status);
        assertEquals("अहवाल तयार झाला.",saved.output);
        assertEquals(task,saved.taskId);
        assertTrue(store.deleteTask(task));
        assertTrue(store.tasks(agent).isEmpty());
        assertTrue(store.runs(agent,10).isEmpty());
    }

    @Test public void recordsFailedRunsAndValidatesTaskAndRunData() {
        long agent=store.create("चाचणी सहाय्यक","दिलेल्या विनंतीचे सुरक्षित विश्लेषण करा.");
        try{store.createTask(agent,"  ");fail();}catch(IllegalArgumentException expected){}
        try{store.createTask(999,"अनोळखी Agent चे काम");fail();}catch(IllegalArgumentException expected){}
        long task=store.createTask(agent,"उपलब्ध माहितीचा सारांश द्या.");
        long run=store.startRun(agent,task,"उपलब्ध माहितीचा सारांश द्या.");
        assertTrue(store.finishRun(run,null,"नेटवर्क त्रुटी"));
        AgentStore.Run failed=store.runs(agent,10).get(0);
        assertEquals("failed",failed.status);
        assertEquals("नेटवर्क त्रुटी",failed.error);
        try{store.setTaskStatus(task,"unknown");fail();}catch(IllegalArgumentException expected){}
        try{store.startRun(999,0,"अवैध Agent");fail();}catch(IllegalArgumentException expected){}
    }

    @Test public void migratesVersionOneAgentDatabaseWithoutLosingExistingData() {
        store.close();
        Context context=RuntimeEnvironment.getApplication();
        context.deleteDatabase("shivam_agents.db");
        SQLiteDatabase old=context.openOrCreateDatabase("shivam_agents.db",0,null);
        old.execSQL("CREATE TABLE agents(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,instructions TEXT NOT NULL,model TEXT NOT NULL DEFAULT 'gemini-2.5-flash',enabled INTEGER NOT NULL DEFAULT 1,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL)");
        old.execSQL("CREATE TABLE messages(id INTEGER PRIMARY KEY AUTOINCREMENT,agent_id INTEGER NOT NULL,role TEXT NOT NULL CHECK(role IN ('user','model')),content TEXT NOT NULL,created_at INTEGER NOT NULL)");
        ContentValues agent=new ContentValues();agent.put("id",41);agent.put("name","जुना Agent");agent.put("instructions","जुन्या Agent च्या सूचना कायम ठेवा.");agent.put("model","gemini-2.5-flash");agent.put("enabled",1);agent.put("created_at",100L);agent.put("updated_at",200L);
        old.insertOrThrow("agents",null,agent);
        ContentValues message=new ContentValues();message.put("agent_id",41);message.put("role","user");message.put("content","जुना संदेश");message.put("created_at",150L);
        old.insertOrThrow("messages",null,message);old.setVersion(1);old.close();
        store=new AgentStore(context);
        assertEquals("जुना Agent",store.get(41).name);
        assertEquals("जुना संदेश",store.messages(41,10).get(0).content);
        long task=store.createTask(41,"मायग्रेशननंतर नवीन काम तयार करा.");
        assertEquals(1,store.tasks(41).size());
        assertTrue(task>0);
    }


    @Test public void schedulesPersistAndAdvanceOrDisableCorrectly() {
        long agent=store.create("वेळापत्रक सहाय्यक","ठरलेल्या वेळी दिलेले काम करा.");
        long due=System.currentTimeMillis()+60*60*1000L;
        long id=store.createSchedule(agent,"आजच्या कामांचा अहवाल तयार करा.",due,24*60*60*1000L);
        assertEquals(1,store.schedules(agent).size());
        assertEquals(id,store.schedule(id).id);
        assertEquals(0,store.dueSchedules(System.currentTimeMillis()).size());
        assertEquals(1,store.dueSchedules(due+1).size());
        store.markScheduleRun(id,due+24*60*60*1000L,due);
        assertTrue(store.schedule(id).lastRunAt>0);
        assertTrue(store.setScheduleEnabled(id,false));
        assertTrue(store.allEnabledSchedules().isEmpty());
        try{store.createSchedule(agent,"अवैध पुनरावृत्ती",due+1,1000);fail();}catch(IllegalArgumentException expected){}
        long once=store.createSchedule(agent,"एकदाच चालणारे काम",due+1000,0);
        store.markScheduleRun(once,0,due+1000);
        assertFalse(store.schedule(once).enabled);
    }

    @Test public void learningRequiresConsentAndRejectsSecrets() {
        long agent=store.create("Learning सहाय्यक","फक्त संमती दिलेली सुरक्षित माहिती लक्षात ठेवा.");
        try{store.addLearning(agent,"माझी आवड मराठी पुस्तके आहेत.","manual",false);fail();}catch(SecurityException expected){}
        try{store.addLearning(agent,"माझा password 123456 आहे.","manual",true);fail();}catch(IllegalArgumentException expected){}
        long id=store.addLearning(agent,"मला सोपी मराठी उत्तरे आवडतात.","manual",true);
        assertEquals(1,store.learning(agent,10).size());
        assertEquals("मला सोपी मराठी उत्तरे आवडतात.",store.learning(agent,10).get(0).content);
        assertTrue(store.deleteLearning(id));
        assertTrue(store.learning(agent,10).isEmpty());
    }

    @Test public void tracesChannelsAndToolAllowlistAreStoredSafely() {
        long agent=store.create("सुरक्षा सहाय्यक","सुरक्षित स्थानिक साधनांपुरतेच काम करा.");
        long run=store.startRun(agent,0,"वेळ तपासा.");
        store.addTrace(agent,run,"started","काम सुरू झाले.");
        store.addTrace(agent,run,"completed","काम पूर्ण झाले.");
        assertEquals(2,store.traces(agent,10).size());
        store.setChannel(agent,"in_app","",true);
        store.setChannel(agent,"android_notification","",true);
        assertEquals(2,store.channels(agent).size());
        assertTrue(store.channels(agent).get(0).enabled);
        assertTrue(store.tools().size()>=3);
        assertTrue(store.setToolEnabled("clock",true));
        assertTrue(store.tools().stream().anyMatch(t->"clock".equals(t.key)&&t.enabled));
        try{store.setToolEnabled("delete_files",true);fail();}catch(IllegalArgumentException expected){}
        try{store.setChannel(agent,"sendblue","12345",true);fail();}catch(IllegalArgumentException expected){}
    }

}
