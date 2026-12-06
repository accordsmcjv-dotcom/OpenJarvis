package com.shivam.assistant.data;

import static org.junit.Assert.*;
import android.content.Context;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;

@RunWith(RobolectricTestRunner.class)
public class AttentionFilterTest {
    private Context context() {
        Context context=RuntimeEnvironment.getApplication();
        context.getSharedPreferences("shivam_attention_filter",Context.MODE_PRIVATE).edit().clear().commit();
        return context;
    }

    @Test public void defaultsToDeliverForBothCategories() {
        Context context=context();
        assertTrue(AttentionFilter.shouldDeliver(context,"reminder"));
        assertTrue(AttentionFilter.shouldDeliver(context,"agent"));
    }

    @Test public void reminderAndAgentPreferencesAreIndependent() {
        Context context=context();
        AttentionFilter.setMuted(context,"reminder",true);
        assertFalse(AttentionFilter.shouldDeliver(context,"reminder"));
        assertTrue(AttentionFilter.shouldDeliver(context,"agent"));
        AttentionFilter.setMuted(context,"agent",true);
        assertFalse(AttentionFilter.shouldDeliver(context,"agent"));
    }

    @Test public void unmutingOneCategoryDoesNotChangeTheOther() {
        Context context=context();
        AttentionFilter.setMuted(context,"reminder",true);
        AttentionFilter.setMuted(context,"agent",true);
        AttentionFilter.setMuted(context,"reminder",false);
        assertTrue(AttentionFilter.shouldDeliver(context,"reminder"));
        assertFalse(AttentionFilter.shouldDeliver(context,"agent"));
    }

    @Test public void rejectsUnknownAndNullCategories() {
        Context context=context();
        try { AttentionFilter.isMuted(context,"other"); fail("unknown category must fail"); }
        catch(IllegalArgumentException expected) {}
        try { AttentionFilter.isMuted(context,null); fail("null category must fail"); }
        catch(IllegalArgumentException expected) {}
    }
}
