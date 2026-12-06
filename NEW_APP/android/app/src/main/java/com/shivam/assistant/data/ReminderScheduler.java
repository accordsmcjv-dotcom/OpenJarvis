package com.shivam.assistant.data;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.Build;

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
        int requestCode=(int)(reminderId & 0x7fffffff);
        intent.putExtra("id",requestCode).putExtra("title",title).putExtra("note",note==null?"":note);
        PendingIntent pending=PendingIntent.getBroadcast(context,requestCode,intent,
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

    private static void createChannel(Context context) {
        if(Build.VERSION.SDK_INT>=Build.VERSION_CODES.O) {
            NotificationManager manager=context.getSystemService(NotificationManager.class);
            if(manager!=null && manager.getNotificationChannel(CHANNEL_ID)==null) {
                NotificationChannel channel=new NotificationChannel(CHANNEL_ID,"SHIVAM आठवणी",NotificationManager.IMPORTANCE_DEFAULT);
                channel.setDescription("तुम्ही ठरवलेल्या आठवणींच्या सूचना");
                manager.createNotificationChannel(channel);
            }
        }
    }

    private static void postNotification(Context context,int id,String title,String note) {
        if(!AttentionFilter.shouldDeliver(context,"reminder"))return;
        createChannel(context);
        Notification.Builder builder=Build.VERSION.SDK_INT>=Build.VERSION_CODES.O
                ? new Notification.Builder(context,CHANNEL_ID) : new Notification.Builder(context);
        String message=note==null || note.isEmpty()?"आठवणीची वेळ झाली आहे.":note;
        builder.setSmallIcon(android.R.drawable.ic_lock_idle_alarm)
                .setContentTitle(title).setContentText(message)
                .setStyle(new Notification.BigTextStyle().bigText(message)).setAutoCancel(true);
        try {
            NotificationManager manager=context.getSystemService(NotificationManager.class);
            if(manager!=null) manager.notify(id,builder.build());
        } catch(SecurityException ignored) { /* Notification permission may be denied. */ }
    }

    public static final class ReminderReceiver extends BroadcastReceiver {
        @Override public void onReceive(Context context,Intent intent) {
            if(intent==null || !ACTION.equals(intent.getAction())) return;
            int id=intent.getIntExtra("id",0);
            String title=intent.getStringExtra("title");
            String note=intent.getStringExtra("note");
            if(id>0 && title!=null) ReminderScheduler.postNotification(context,id,title,note);
        }
    }
}
