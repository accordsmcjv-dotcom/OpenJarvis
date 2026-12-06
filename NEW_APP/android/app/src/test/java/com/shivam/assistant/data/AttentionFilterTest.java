package com.shivam.assistant.data;

import static org.junit.Assert.*;
import android.content.Context;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;

@RunWith(RobolectricTestRunner.class)
public class AttentionFilterTest {
    @Test public void defaultsToDeliverAndCanMuteIndependently() {
        Context context=RuntimeEnvironment.getApplication();
        assertTrue(AttentionFilter.shouldDeliver(context,"reminder"));
        assertTrue(AttentionFilter.shouldDeliver(context,"agent"));
        AttentionFilter.setMuted(context,"reminder",true);
        assertFalse(AttentionFilter.shouldDeliver(context,"reminder"));
        assertTrue(AttentionFilter.shouldDeliver(context,"agent"));
        AttentionFilter.setMuted(context,"reminder",false);
        assertTrue(AttentionFilter.shouldDeliver(context,"reminder"));
    }

    @Test public void rejectsUnknownCategories() {
        try { AttentionFilter.isMuted(RuntimeEnvironment.getApplication(),"other"); fail("unknown category must fail"); }
        catch(IllegalArgumentException expected) {}
    }
}
