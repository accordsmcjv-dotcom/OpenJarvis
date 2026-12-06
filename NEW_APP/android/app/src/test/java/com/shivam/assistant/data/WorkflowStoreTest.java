package com.shivam.assistant.data;

import static org.junit.Assert.*;
import java.util.Arrays;
import java.util.Collections;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;

@RunWith(RobolectricTestRunner.class)
public class WorkflowStoreTest {
    @Test public void createsListsUpdatesStepAndDeletesWorkflow(){
        WorkflowStore store=new WorkflowStore(RuntimeEnvironment.getApplication());
        long id=store.create("साइट भेट","site_visit",Arrays.asList("साइटवर पोहोचा","निरीक्षण नोंदवा"));
        WorkflowStore.Workflow w=store.get(id);assertEquals(2,w.steps.size());assertFalse(w.steps.get(0).done);
        assertTrue(store.setStepDone(id,w.steps.get(0).id,true));assertTrue(store.get(id).steps.get(0).done);
        assertTrue(store.delete(id));assertTrue(store.list(20).isEmpty());store.close();
    }
    @Test public void rejectsInvalidTitlesAndStepLists(){
        WorkflowStore store=new WorkflowStore(RuntimeEnvironment.getApplication());
        assertThrows(IllegalArgumentException.class,()->store.create(" ","custom",Arrays.asList("एक")));
        assertThrows(IllegalArgumentException.class,()->store.create("नमुना","custom",Collections.emptyList()));
        assertThrows(IllegalArgumentException.class,()->store.create("नमुना","custom",Collections.nCopies(41,"टप्पा")));
        assertThrows(IllegalArgumentException.class,()->store.create("नमुना","custom",Arrays.asList("")));
        store.close();
    }
}
