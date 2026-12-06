package com.shivam.assistant.data;

import static org.junit.Assert.*;
import java.util.Arrays;
import java.util.Collections;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;

@RunWith(RobolectricTestRunner.class)
public class TravelPlanStoreTest {
    @Test public void createsListsAndDeletesTripWithChecklist(){
        TravelPlanStore store=new TravelPlanStore(RuntimeEnvironment.getApplication());
        long id=store.create("लातूर","पुणे","2026-12-20","train","कुटुंबासोबत",Arrays.asList("तिकीट","चार्जर"));
        assertEquals(1,store.list(20).size());
        assertEquals("पुणे",store.list(20).get(0).destination);
        assertEquals(Arrays.asList("तिकीट","चार्जर"),store.list(20).get(0).checklist);
        assertTrue(store.delete(id));assertTrue(store.list(20).isEmpty());store.close();
    }
    @Test public void validatesRequiredFieldsModesDatesAndBounds(){
        TravelPlanStore store=new TravelPlanStore(RuntimeEnvironment.getApplication());
        assertThrows(IllegalArgumentException.class,()->store.create("","पुणे","2026-12-20","train","",Collections.emptyList()));
        assertThrows(IllegalArgumentException.class,()->store.create("लातूर","पुणे","20-12-2026","train","",Collections.emptyList()));
        assertThrows(IllegalArgumentException.class,()->store.create("लातूर","पुणे","2026-99-99","train","",Collections.emptyList()));
        assertThrows(IllegalArgumentException.class,()->store.create("लातूर","पुणे","2026-12-20","teleport","",Collections.emptyList()));
        assertThrows(IllegalArgumentException.class,()->store.create("लातूर","पुणे","2026-12-20","train","",Collections.nCopies(31,"वस्तू")));
        store.close();
    }
}
