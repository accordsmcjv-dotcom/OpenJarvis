package com.shivam.assistant.data;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** Re-arms locally stored pending reminders after the device finishes booting. */
public final class ReminderBootReceiver extends BroadcastReceiver {
    @Override public void onReceive(Context context,Intent intent) {
        if(intent==null || !Intent.ACTION_BOOT_COMPLETED.equals(intent.getAction())) return;
        ReminderStore store=new ReminderStore(context);
        try {
            for(ReminderStore.Reminder reminder:store.upcoming(System.currentTimeMillis(),500)) {
                ReminderScheduler.schedule(context,reminder.id,reminder.title,reminder.note,reminder.dueAt);
            }
        } finally { store.close(); }
    }
}
