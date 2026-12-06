package com.shivam.assistant.data;

import android.content.Context;
import androidx.work.Data;
import androidx.work.ExistingWorkPolicy;
import androidx.work.OneTimeWorkRequest;
import androidx.work.WorkManager;
import java.util.concurrent.TimeUnit;

/** Persistent, reboot-safe scheduling for explicitly created Agent jobs. */
public final class AgentScheduleManager {
    private AgentScheduleManager(){}
    public static void enqueue(Context context,long scheduleId,long dueAt){
        long delay=Math.max(0,dueAt-System.currentTimeMillis());
        Data input=new Data.Builder().putLong("schedule_id",scheduleId).build();
        OneTimeWorkRequest request=new OneTimeWorkRequest.Builder(AgentScheduledWorker.class)
                .setInputData(input).setInitialDelay(delay,TimeUnit.MILLISECONDS).addTag("shivam_agent_schedule_tag_"+scheduleId).build();
        WorkManager.getInstance(context.getApplicationContext()).enqueueUniqueWork(
                "shivam_agent_schedule_"+scheduleId+"_"+dueAt,ExistingWorkPolicy.REPLACE,request);
    }
    public static void cancel(Context context,long scheduleId){
        WorkManager.getInstance(context.getApplicationContext()).cancelAllWorkByTag("shivam_agent_schedule_tag_"+scheduleId);
    }
}
