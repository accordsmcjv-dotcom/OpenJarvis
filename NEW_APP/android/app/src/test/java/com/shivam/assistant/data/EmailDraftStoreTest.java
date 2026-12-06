package com.shivam.assistant.data;

import static org.junit.Assert.*;
import org.junit.After;
import org.junit.Before;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import java.util.List;

@RunWith(RobolectricTestRunner.class)
public class EmailDraftStoreTest {
    private android.content.Context context;
    private EmailDraftStore store;

    @Before public void setUp() {
        context = RuntimeEnvironment.getApplication();
        context.deleteDatabase("shivam_email_drafts.db");
        store = new EmailDraftStore(context);
    }

    @After public void tearDown() {
        if (store != null) store.close();
        context.deleteDatabase("shivam_email_drafts.db");
    }

    @Test public void createsListsUpdatesAndDeletesDraft() {
        long id = store.save(0, "person@example.com", "copy@example.com", "Hello", "Draft body");
        EmailDraftStore.Draft created = store.get(id);
        assertNotNull(created);
        assertEquals("person@example.com", created.recipient);
        assertEquals("copy@example.com", created.cc);
        assertEquals("Hello", created.subject);
        assertEquals("Draft body", created.body);
        assertEquals(1, store.list(20).size());

        assertEquals(id, store.save(id, "next@example.com", "", "Updated", "Updated body"));
        EmailDraftStore.Draft updated = store.list(20).get(0);
        assertEquals("next@example.com", updated.recipient);
        assertEquals("Updated", updated.subject);
        assertEquals("Updated body", updated.body);

        assertTrue(store.delete(id));
        assertFalse(store.delete(id));
        assertNull(store.get(id));
        assertTrue(store.list(20).isEmpty());
    }

    @Test public void rejectsBlankRequiredFieldsAndMissingUpdate() {
        assertThrows(IllegalArgumentException.class, () -> store.save(0, "", "", "   ", "body"));
        assertThrows(IllegalArgumentException.class, () -> store.save(0, "", "", "Subject", "  "));
        assertThrows(IllegalArgumentException.class, () -> store.save(999, "", "", "Subject", "body"));
    }

    @Test public void rejectsOversizedFields() {
        String tooLongAddress = repeat('a', 1001);
        String tooLongSubject = repeat('s', 241);
        String tooLongBody = repeat('b', 20001);
        assertThrows(IllegalArgumentException.class, () -> store.save(0, tooLongAddress, "", "Subject", "body"));
        assertThrows(IllegalArgumentException.class, () -> store.save(0, "", "", tooLongSubject, "body"));
        assertThrows(IllegalArgumentException.class, () -> store.save(0, "", "", "Subject", tooLongBody));
        assertThrows(IllegalArgumentException.class, () -> store.save(0, "", repeat('c', 1001), "Subject", "body"));
    }

    @Test public void listLimitIsClampedToTwoHundredAndAtLeastOne() {
        for (int i = 0; i < 205; i++) {
            store.save(0, "", "", "Subject " + i, "Body " + i);
        }
        List<EmailDraftStore.Draft> capped = store.list(500);
        assertEquals(200, capped.size());
        assertEquals(1, store.list(0).size());
    }

    private static String repeat(char value, int count) {
        StringBuilder out = new StringBuilder(count);
        for (int i = 0; i < count; i++) out.append(value);
        return out.toString();
    }
}
