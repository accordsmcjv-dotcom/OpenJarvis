package com.shivam.assistant.data;

import android.app.AlarmManager;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.Build;

import androidx.core.app.NotificationCompat;
import androidx.core.app.NotificationManagerCompat;

/** Inexact, battery-conscious reminder notifications; no exact-alarm permission required. */
public final class ReminderScheduler {
    public static final String CHANNEL_ID = "shivam_reminders";
    private static final String ACTION = "com.shivam.assistant.REMINDER_DUE";

    private ReminderScheduler() {}

    public static void schedule(Context context,long reminderId,String title,String note,long dueAt) {
        if(reminderId<=0 || dueAt<=0 || title==null || title.trim().isEmpty())
            throw new IllegalArgumentException("आठवणीची माहिती अपुरी आहे.");
        createChannel(context);
        Intent intent=new Intent(context,ReminderReceiver.class).setAction(ACTION);
        intent.putExtra("id",(int)(reminderId & 0x7fffffff));
        intent.putExtra("title",title);
        intent.putExtra("note",note==null?"":note);
        PendingIntent pending=PendingIntent.getBroadcast(context,(int)(reminderId & 0x7fffffff),intent,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        AlarmManager alarms=(AlarmManager)context.getSystemService(Context.ALARM_SERVICE);
        if(alarms==null) throw new IllegalStateException("Alarm सेवा उपलब्ध नाही.");
        alarms.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP,dueAt,pending);
    }

    public static void cancel(Context context,long reminderId) {
        Intent intent=new Intent(context,ReminderReceiver.class).setAction(ACTION);
        PendingIntent pending=PendingIntent.getBroadcast(context,(int)(reminderId & 0x7fffffff),intent,
                PendingIntent.FLAG_NO_CREATE | PendingIntent.FLAG_IMMUTABLE);
        if(pending!=null) {
            AlarmManager alarms=(AlarmManager)context.getSystemService(Context.ALARM_SERVICE);
            if(alarms!=null) alarms.cancel(pending);
            pending.cancel();
        }
    }

    static void createChannel(Context context) {
        if(Build.VERSION.SDK_INT>=Build.VERSION_CODES.O) {
            NotificationManager manager=context.getSystemService(NotificationManager.class);
            if(manager!=null && manager.getNotificationChannel(CHANNEL_ID)==null) {
                NotificationChannel channel=new NotificationChannel(CHANNEL_ID,"SHIVAM आठवणी",
                        NotificationManager.IMPORTANCE_DEFAULT);
                channel.setDescription("तुम्ही ठरवलेल्या आठवणींच्या सूचना");
                manager.createNotificationChannel(channel);
            }
        }
    }

    static void notify(Context context,int id,String title,String note) {
        createChannel(context);
        NotificationCompat.Builder builder=new NotificationCompat.Builder(context,CHANNEL_ID)
                .setSmallIcon(android.R.drawable.ic_lock_idle_alarm)
                .setContentTitle(title)
                .setContentText(note==null || note.isEmpty()?"आठवणीची वेळ झाली आहे.":note)
                .setStyle(new NotificationCompat.BigTextStyle().bigText(note==null || note.isEmpty()?"आठवणीची वेळ झाली आहे.":note))
                .setPriority(NotificationCompat.PRIORITY_DEFAULT)
                .setAutoCancel(true);
        try { NotificationManagerCompat.from(context).notify(id,builder.build()); }
        catch(SecurityException ignored) { /* Android 13+ notification permission not granted. */ }
    }

    public static final class ReminderReceiver extends BroadcastReceiver {
        @Override public void onReceive(Context context,Intent intent) {
            if(intent==null || !ACTION.equals(intent.getAction())) return;
            int id=intent.getIntExtra("id",0);
            String title=intent.getStringExtra("title");
            String note=intent.getStringExtra("note");
            if(id>0 && title!=null) notify(context,id,title,note);
        }
    }
}
