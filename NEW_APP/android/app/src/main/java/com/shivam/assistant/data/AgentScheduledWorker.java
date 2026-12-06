package com.shivam.assistant.data;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.Context;
import android.os.Build;
import androidx.work.Worker;
import androidx.work.WorkerParameters;
import com.shivam.assistant.net.GeminiClient;
import com.shivam.assistant.security.CredentialStore;
import java.util.ArrayList;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicReference;

/** Executes a user-approved scheduled text task and records its result locally. */
public final class AgentScheduledWorker extends Worker {
    public AgentScheduledWorker(Context context,WorkerParameters params){super(context,params);}
    @Override public Result doWork(){
        long scheduleId=getInputData().getLong("schedule_id",0);
        if(scheduleId<=0)return Result.failure();
        AgentStore store=new AgentStore(getApplicationContext());
        long runId=0;AgentStore.Schedule schedule=store.schedule(scheduleId);
        try{
            if(schedule==null||!schedule.enabled)return Result.success();
            AgentStore.Agent agent=store.get(schedule.agentId);
            if(agent==null||!agent.enabled)throw new IllegalStateException("Agent बंद आहे किंवा उपलब्ध नाही.");
            String key=new CredentialStore(getApplicationContext()).get("gemini_api_key");
            if(key==null||key.trim().isEmpty())throw new IllegalStateException("Gemini API Key जतन केलेली नाही.");
            runId=store.startRun(agent.id,0,schedule.prompt);
            store.addTrace(agent.id,runId,"scheduled_started","वेळापत्रकातून काम सुरू झाले.");
            CountDownLatch latch=new CountDownLatch(1);
            AtomicReference<String> answer=new AtomicReference<>(),error=new AtomicReference<>();
            ArrayList<GeminiClient.Turn> turns=new ArrayList<>();
            turns.add(new GeminiClient.Turn("user",schedule.prompt));
            GeminiClient.sendAgent(key,agent.instructions,turns,(a,e)->{answer.set(a);error.set(e);latch.countDown();});
            if(!latch.await(55,TimeUnit.SECONDS))throw new IllegalStateException("Agent उत्तरासाठी वेळ संपला.");
            if(error.get()!=null)throw new IllegalStateException(error.get());
            store.finishRun(runId,answer.get(),null);
            store.addTrace(agent.id,runId,"scheduled_completed","वेळापत्रकातील काम पूर्ण झाले.");
            notifyResult(agent.name,"वेळापत्रकातील Agent काम पूर्ण झाले.");
            advanceSchedule(schedule,store);
            return Result.success();
        }catch(Exception e){
            String message=e.getMessage()==null?"काम अयशस्वी झाले.":e.getMessage();
            if(runId>0){store.finishRun(runId,null,message);store.addTrace(schedule.agentId,runId,"scheduled_failed",message);}
            notifyResult("SHIVAM Agent","वेळापत्रकातील काम पूर्ण झाले नाही: "+message);
            if(schedule!=null)advanceSchedule(schedule,store);
            return Result.failure();
        }finally{store.close();}
    }
    private void advanceSchedule(AgentStore.Schedule s,AgentStore store){
        long now=System.currentTimeMillis();
        long next=s.intervalMs>0?now+s.intervalMs:0;
        store.markScheduleRun(s.id,next,now);
        if(next>0)AgentScheduleManager.enqueue(getApplicationContext(),s.id,next);
    }
    private void notifyResult(String title,String body){
        Context c=getApplicationContext();String channel="shivam_agent_schedule";
        NotificationManager manager=(NotificationManager)c.getSystemService(Context.NOTIFICATION_SERVICE);
        if(manager==null)return;
        if(Build.VERSION.SDK_INT>=26&&manager.getNotificationChannel(channel)==null)
            manager.createNotificationChannel(new NotificationChannel(channel,"SHIVAM Agent वेळापत्रक",NotificationManager.IMPORTANCE_DEFAULT));
        Notification.Builder builder=Build.VERSION.SDK_INT>=26?new Notification.Builder(c,channel):new Notification.Builder(c);
        builder.setSmallIcon(android.R.drawable.ic_dialog_info).setContentTitle(title).setContentText(body).setAutoCancel(true);
        try{manager.notify((int)(System.currentTimeMillis()&0x7fffffff),builder.build());}catch(SecurityException ignored){}
    }
}
