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

/** On-device database behavior exercised on the JVM with Robolectric's Android runtime. */
@RunWith(RobolectricTestRunner.class)
@Config(sdk = 35)
public class DigitalTwinRecallIntegrationTest {
    private Context context;
    private NotesStore notes;
    private DigitalTwinStore twin;
    private SelfLearningStore learning;
    private SmartRecallStore recall;

    @Before public void setUp() {
        context = RuntimeEnvironment.getApplication();
        context.deleteDatabase("shivam_private_data.db");
        context.deleteDatabase("shivam_digital_twin.db");
        context.deleteDatabase("shivam_self_learning.db");
        notes = new NotesStore(context);
        twin = new DigitalTwinStore(context);
        learning = new SelfLearningStore(context);
        recall = new SmartRecallStore(notes, twin, learning);
    }

    @Test public void digitalTwinProfileSupportsCreateUpdateDeleteAndRecall() {
        long id = twin.add("preference", "भाषा", "मला मराठीत उत्तरे हवीत");
        assertEquals(1, twin.count());
        assertTrue(twin.update(id, "preference", "भाषा", "साध्या मराठीत उत्तरे द्या"));
        List<SmartRecallStore.Match> found = recall.search("मराठीत", 30);
        assertEquals(1, found.size());
        assertEquals("Digital Twin", found.get(0).source);
        assertTrue(twin.delete(id));
        assertEquals(0, twin.count());
    }

    @Test public void learningRequiresConsentAndDisableClearsEntries() {
        try {
            learning.add("preference", "भाषा", "मराठीत उत्तर द्या");
            fail("Learning must require consent");
        } catch (IllegalStateException expected) { }

        learning.setEnabled(true);
        long id = learning.add("preference", "भाषा", "मराठीत उत्तर द्या");
        assertTrue(id > 0);
        assertEquals(1, learning.list(200).size());

        learning.setEnabled(false);
        assertEquals(0, learning.list(200).size());
        assertTrue(recall.search("मराठीत", 30).isEmpty());
    }

    @Test public void learningRejectsUnsupportedCategoriesAndSensitiveValues() {
        learning.setEnabled(true);
        try {
            learning.add("medical", "माहिती", "साधी नोंद");
            fail("Unsupported category must be rejected");
        } catch (IllegalArgumentException expected) { }
        try {
            learning.add("preference", "API Key", "secret token");
            fail("Sensitive data must be rejected");
        } catch (IllegalArgumentException expected) { }
    }

    @Test public void learningKeepsAtMostTwoHundredEntries() {
        learning.setEnabled(true);
        for (int i = 0; i < 205; i++) {
            learning.add("routine", "दिनक्रम " + i, "सकाळी काम " + i);
        }
        assertEquals(200, learning.list(200).size());
    }

    @Test public void recallSearchesBeyondTheOldFiveHundredNoteWindow() {
        notes.create("विशेष माहिती", "rarekeyword प्रवास");
        for (int i = 0; i < 510; i++) {
            notes.create("सामान्य नोंद " + i, "इतर माहिती " + i);
        }
        List<SmartRecallStore.Match> found = recall.search("rarekeyword", 30);
        assertEquals(1, found.size());
        assertEquals("विशेष माहिती", found.get(0).title);
    }
}
