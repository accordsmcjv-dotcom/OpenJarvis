package com.openjarvis.app;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.os.BatteryManager;
import android.os.PowerManager;
import android.widget.RemoteViews;

public class ShivamHomeWidgetProvider extends AppWidgetProvider {
    private static final String ACTION_OPEN = "com.openjarvis.app.WIDGET_OPEN";
    private static final String ACTION_REFRESH = "com.openjarvis.app.WIDGET_REFRESH";

    @Override public void onUpdate(Context context, AppWidgetManager manager, int[] ids) {
        for (int id : ids) updateOne(context, manager, id);
    }

    @Override public void onReceive(Context context, Intent intent) {
        super.onReceive(context, intent);
        if (ACTION_OPEN.equals(intent.getAction())) {
            Intent launch = context.getPackageManager().getLaunchIntentForPackage(context.getPackageName());
            if (launch != null) { launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK); context.startActivity(launch); }
        } else if (ACTION_REFRESH.equals(intent.getAction())) {
            AppWidgetManager manager = AppWidgetManager.getInstance(context);
            int[] ids = manager.getAppWidgetIds(new ComponentName(context, ShivamHomeWidgetProvider.class));
            onUpdate(context, manager, ids);
        }
    }

    private void updateOne(Context context, AppWidgetManager manager, int id) {
        RemoteViews views = new RemoteViews(context.getPackageName(), R.layout.shivam_home_widget);
        Intent open = new Intent(context, ShivamHomeWidgetProvider.class).setAction(ACTION_OPEN);
        Intent refresh = new Intent(context, ShivamHomeWidgetProvider.class).setAction(ACTION_REFRESH);
        views.setOnClickPendingIntent(R.id.widget_open,
            PendingIntent.getBroadcast(context, id * 2, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
        views.setOnClickPendingIntent(R.id.widget_refresh,
            PendingIntent.getBroadcast(context, id * 2 + 1, refresh, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));

        Intent batteryIntent = context.registerReceiver(null, new android.content.IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        int level = 100;
        if (batteryIntent != null) {
            int raw = batteryIntent.getIntExtra(BatteryManager.EXTRA_LEVEL, 100);
            int scale = batteryIntent.getIntExtra(BatteryManager.EXTRA_SCALE, 100);
            if (scale > 0) level = Math.round(raw * 100f / scale);
        }
        PowerManager pm = (PowerManager) context.getSystemService(Context.POWER_SERVICE);
        boolean saver = (pm != null && pm.isPowerSaveMode()) || level <= 25;
        views.setTextViewText(R.id.widget_battery, "BATTERY  " + level + "%");
        views.setTextViewText(R.id.widget_power, saver ? "POWER SAVE  •  ON" : "POWER SAVE  •  READY");
        manager.updateAppWidget(id, views);
    }
}
