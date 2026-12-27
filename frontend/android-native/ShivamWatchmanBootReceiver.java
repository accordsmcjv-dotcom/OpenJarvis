package com.openjarvis.app;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.util.Log;

/** Restores Smart Watchman only when the user had explicitly enabled it. */
public class ShivamWatchmanBootReceiver extends BroadcastReceiver {
    @Override public void onReceive(Context context, Intent intent) {
        if (intent == null) return;
        String action = intent.getAction();
        if (!Intent.ACTION_BOOT_COMPLETED.equals(action)
                && !Intent.ACTION_MY_PACKAGE_REPLACED.equals(action)) return;
        boolean enabled = context.getSharedPreferences("shivam_watchman", Context.MODE_PRIVATE)
                .getBoolean("user_enabled", false);
        if (!enabled) return;
        Intent service = new Intent(context, ShivamWatchmanService.class);
        service.setAction(ShivamWatchmanService.ACTION_START);
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                context.startForegroundService(service);
            } else {
                context.startService(service);
            }
        } catch (Exception error) {
            // Android/OEM background-start restrictions may defer restoration.
            Log.w("SHIVAM", "Smart Watchman could not restart after boot", error);
        }
    }
}
