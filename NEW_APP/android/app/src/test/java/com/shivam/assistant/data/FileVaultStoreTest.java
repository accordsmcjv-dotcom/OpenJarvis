package com.shivam.assistant.data;

import static org.junit.Assert.*;
import android.content.Context;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;

@RunWith(RobolectricTestRunner.class)
public class FileVaultStoreTest {
    private FileVaultStore store() {
        Context context=RuntimeEnvironment.getApplication();
        context.getSharedPreferences("shivam_file_vault",Context.MODE_PRIVATE).edit().clear().commit();
        return new FileVaultStore(context);
    }

    @Test public void addsAndListsSelectedDocumentReferences() {
        FileVaultStore store=store();
        assertTrue(store.add("content://provider/document/1"));
        assertTrue(store.contains("content://provider/document/1"));
        assertEquals(1,store.list().size());
    }

    @Test public void duplicateReferencesDoNotCreateDuplicateEntries() {
        FileVaultStore store=store();
        assertTrue(store.add("content://provider/document/1"));
        assertFalse(store.add("content://provider/document/1"));
        assertEquals(1,store.list().size());
    }

    @Test public void removesOnlyTheSavedReference() {
        FileVaultStore store=store();
        store.add("content://provider/document/1");
        store.add("content://provider/document/2");
        assertTrue(store.remove("content://provider/document/1"));
        assertFalse(store.contains("content://provider/document/1"));
        assertTrue(store.contains("content://provider/document/2"));
    }

    @Test public void rejectsBlankReferencesAndCanClearIndex() {
        FileVaultStore store=store();
        try { store.add(" "); fail("blank reference must fail"); }
        catch(IllegalArgumentException expected) {}
        store.add("content://provider/document/1");
        store.clear();
        assertTrue(store.list().isEmpty());
    }
}
