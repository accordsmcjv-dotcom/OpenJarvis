package com.shivam.assistant.data;

import static org.junit.Assert.*;
import android.app.NotificationManager;
import android.content.Context;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.RuntimeEnvironment;
import org.robolectric.annotation.Config;

@RunWith(RobolectricTestRunner.class)
@Config(sdk=35)
public class ReminderSchedulerTest {
    @Test public void schedulesReminderAndCreatesNotificationChannel() {
        Context context=RuntimeEnvironment.getApplication();
        long dueAt=System.currentTimeMillis()+60_000L;
        ReminderScheduler.schedule(context,71001L,"चाचणी आठवण","वेळ झाली",dueAt);
        NotificationManager manager=context.getSystemService(NotificationManager.class);
        assertNotNull(manager);
        assertNotNull(manager.getNotificationChannel(ReminderScheduler.CHANNEL_ID));
    }
    @Test public void rejectsIncompleteReminderDetails() {
        Context context=RuntimeEnvironment.getApplication();
        try { ReminderScheduler.schedule(context,0L,"शीर्षक","",System.currentTimeMillis()+1000L); fail("invalid id accepted"); }
        catch(IllegalArgumentException expected) {}
        try { ReminderScheduler.schedule(context,71002L," ","",System.currentTimeMillis()+1000L); fail("empty title accepted"); }
        catch(IllegalArgumentException expected) {}
        try { ReminderScheduler.schedule(context,71003L,"शीर्षक","",0L); fail("invalid due date accepted"); }
        catch(IllegalArgumentException expected) {}
    }
    @Test public void cancelIsSafeWhenNoAlarmExists() {
        ReminderScheduler.cancel(RuntimeEnvironment.getApplication(),71004L);
    }
}
