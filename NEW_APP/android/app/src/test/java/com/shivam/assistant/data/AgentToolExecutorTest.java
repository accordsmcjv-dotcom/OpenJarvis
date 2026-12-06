package com.shivam.assistant.data;

import static org.junit.Assert.*;
import android.content.Context;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;

@RunWith(RobolectricTestRunner.class)
public class AgentToolExecutorTest {
    @Test public void excludesEmailPhonePanAndApiSecretsFromGeminiContext() {
        Context context=RuntimeEnvironment.getApplication();
        context.deleteDatabase("shivam_agents.db");
        context.deleteDatabase("shivam_notes.db");
        context.deleteDatabase("shivam_tasks.db");
        AgentStore agents=new AgentStore(context);
        NotesStore notes=new NotesStore(context);
        notes.create("private contact","Phone 9876543210 email user@example.com PAN ABCDE1234F api_key=abcdefghijklmnop");
        notes.create("private safe","Project status is ready for review.");
        assertTrue(agents.setToolEnabled("notes_search",true));
        String contextText=AgentToolExecutor.buildContext(context,agents,"private");
        assertTrue(contextText.contains("private safe"));
        assertTrue(contextText.contains("ready for review"));
        assertFalse(contextText.contains("9876543210"));
        assertFalse(contextText.contains("user@example.com"));
        assertFalse(contextText.contains("ABCDE1234F"));
        assertFalse(contextText.contains("api_key=abcdefghijklmnop"));
        notes.close();agents.close();
    }
}
