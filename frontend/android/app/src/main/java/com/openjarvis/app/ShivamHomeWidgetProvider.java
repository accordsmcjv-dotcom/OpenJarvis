package com.openjarvis.app;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.widget.RemoteViews;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

/** SHIVAM home widget with a live clock and battery snapshot. */
public class ShivamHomeWidgetProvider extends AppWidgetProvider {
    @Override
    public void onUpdate(Context context, AppWidgetManager manager, int[] appWidgetIds) {
        Intent batteryIntent = context.registerReceiver(
            null, new IntentFilter(Intent.ACTION_BATTERY_CHANGED)
        );
        int batteryPercent = -1;
        if (batteryIntent != null) {
            int level = batteryIntent.getIntExtra("level", -1);
            int scale = batteryIntent.getIntExtra("scale", -1);
            if (level >= 0 && scale > 0) batteryPercent = Math.round(level * 100f / scale);
        }

        String time = new SimpleDateFormat("HH:mm", Locale.getDefault()).format(new Date());
        String batteryText = batteryPercent >= 0
            ? "● READY · " + batteryPercent + "%"
            : "● READY";

        for (int id : appWidgetIds) {
            RemoteViews views = new RemoteViews(context.getPackageName(), R.layout.widget_shivam_home);
            views.setTextViewText(R.id.shivam_widget_time, time);
            views.setTextViewText(R.id.shivam_widget_battery, batteryText);

            Intent launch = new Intent(context, MainActivity.class);
            launch.setAction(Intent.ACTION_MAIN);
            launch.addCategory(Intent.CATEGORY_LAUNCHER);
            launch.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            PendingIntent pending = PendingIntent.getActivity(
                context, id, launch,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
            );
            views.setOnClickPendingIntent(R.id.shivam_widget_root, pending);
            manager.updateAppWidget(id, views);
        }
    }
}