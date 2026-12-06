package com.shivam.assistant.data;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.Context;
import android.os.Build;

/** Delivers a result only through the user's explicitly enabled Android notification channel. */
public final class AgentNotification {
    private AgentNotification(){}
    public static void sendIfEnabled(Context context,AgentStore store,long agentId,String title,String body){
        boolean enabled=false;
        for(AgentStore.Channel channel:store.channels(agentId))
            if("android_notification".equals(channel.type)&&channel.enabled){enabled=true;break;}
        if(!enabled)return;
        if(!AttentionFilter.shouldDeliver(context,"agent"))return;
        NotificationManager manager=(NotificationManager)context.getSystemService(Context.NOTIFICATION_SERVICE);
        if(manager==null)return;
        String channelId="shivam_agent_results";
        if(Build.VERSION.SDK_INT>=26&&manager.getNotificationChannel(channelId)==null)
            manager.createNotificationChannel(new NotificationChannel(channelId,"SHIVAM Agent निकाल",NotificationManager.IMPORTANCE_DEFAULT));
        Notification.Builder builder=Build.VERSION.SDK_INT>=26?new Notification.Builder(context,channelId):new Notification.Builder(context);
        builder.setSmallIcon(android.R.drawable.ic_dialog_info).setContentTitle(title).setContentText(body).setAutoCancel(true);
        try{manager.notify((int)(System.currentTimeMillis()&0x7fffffff),builder.build());}catch(SecurityException ignored){}
    }
}
