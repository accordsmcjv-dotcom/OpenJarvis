package com.shivam.assistant.wake;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.Service;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.IBinder;

/**
 * Foreground-service lifecycle shell for the new wake engine.
 * It intentionally refuses to open the microphone until a trained, validated
 * KeywordModel adapter is supplied. No silent fake detector is permitted.
 */
public final class ShivamWakeForegroundService extends Service {
    public static final String ACTION_START = "com.shivam.assistant.wake.START";
    public static final String ACTION_STOP = "com.shivam.assistant.wake.STOP";
    private static final String CHANNEL = "shivam_wake_status";
    private static final int NOTIFICATION_ID = 8206;
    private WakeDiagnostics diagnostics;

    @Override public void onCreate() {
        super.onCreate();
        diagnostics = new WakeDiagnostics(this);
    }

    @Override public int onStartCommand(Intent intent,int flags,int startId) {
        if(intent!=null && ACTION_STOP.equals(intent.getAction())) {
            diagnostics.state(WakeState.OFF);
            stopForeground(true);
            stopSelf(startId);
            return START_NOT_STICKY;
        }

        diagnostics.state(WakeState.STARTING);
        if(checkSelfPermission(android.Manifest.permission.RECORD_AUDIO)!=PackageManager.PERMISSION_GRANTED) {
            // On Android 14+, a microphone FGS cannot be promoted without this runtime permission.
            diagnostics.state(WakeState.PERMISSION_REQUIRED);
            stopSelf(startId);
            return START_NOT_STICKY;
        }
        createChannel();
        startForeground(NOTIFICATION_ID,buildNotification("SHIVAM Wake Word तपासणीमध्ये"));

        // Do not start AudioRecord until the separately trained model adapter is present.
        diagnostics.state(WakeState.MODEL_REQUIRED);
        stopForeground(true);
        stopSelf(startId);
        return START_NOT_STICKY;
    }

    private void createChannel() {
        if(Build.VERSION.SDK_INT>=Build.VERSION_CODES.O) {
            NotificationManager manager=getSystemService(NotificationManager.class);
            if(manager!=null && manager.getNotificationChannel(CHANNEL)==null) {
                NotificationChannel channel=new NotificationChannel(CHANNEL,"SHIVAM Wake Word",
                        NotificationManager.IMPORTANCE_LOW);
                channel.setDescription("SHIVAM च्या ऐकण्याच्या सेवेची स्थिती");
                manager.createNotificationChannel(channel);
            }
        }
    }

    private Notification buildNotification(String message) {
        Notification.Builder builder=Build.VERSION.SDK_INT>=Build.VERSION_CODES.O
                ? new Notification.Builder(this,CHANNEL) : new Notification.Builder(this);
        return builder.setSmallIcon(android.R.drawable.ic_btn_speak_now)
                .setContentTitle("SHIVAM").setContentText(message)
                .setOngoing(true).build();
    }

    @Override public void onDestroy() {
        // Keep terminal diagnostics (PERMISSION_REQUIRED / MODEL_REQUIRED / ERROR)
        // intact. Explicit ACTION_STOP already records OFF before destruction.
        super.onDestroy();
    }

    @Override public IBinder onBind(Intent intent) { return null; }
}
