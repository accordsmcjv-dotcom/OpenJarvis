package com.openjarvis.app;

import android.Manifest;
import android.content.Context;
import android.content.Intent;
import android.os.Build;

import androidx.core.content.ContextCompat;

import com.getcapacitor.JSObject;
import com.getcapacitor.PermissionState;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.getcapacitor.annotation.Permission;
import com.getcapacitor.annotation.PermissionCallback;

@CapacitorPlugin(
    name = "ShivamWatchman",
    permissions = {
        @Permission(alias = "notifications", strings = { Manifest.permission.POST_NOTIFICATIONS })
    }
)
public final class ShivamWatchmanPlugin extends Plugin {
    @PluginMethod
    public void startWatchman(PluginCall call) {
        if (Build.VERSION.SDK_INT >= 33 && getPermissionState("notifications") != PermissionState.GRANTED) {
            requestPermissionForAlias("notifications", call, "watchmanNotificationPermissionCallback");
            return;
        }
        startService(call);
    }

    @PermissionCallback
    private void watchmanNotificationPermissionCallback(PluginCall call) {
        if (getPermissionState("notifications") != PermissionState.GRANTED) {
            call.reject("Smart Watchman सूचनांसाठी Notification परवानगी आवश्यक आहे.");
            return;
        }
        startService(call);
    }

    private void startService(PluginCall call) {
        try {
            Intent service = new Intent(getContext(), ShivamWatchmanService.class);
            service.setAction(ShivamWatchmanService.ACTION_START);
            ContextCompat.startForegroundService(getContext(), service);
            JSObject result = new JSObject();
            result.put("started", true);
            call.resolve(result);
        } catch (Exception error) {
            call.reject("Smart Watchman सुरू करता आला नाही. Notification परवानगी तपासा.", error);
        }
    }

    @PluginMethod
    public void stopWatchman(PluginCall call) {
        try {
            Intent service = new Intent(getContext(), ShivamWatchmanService.class);
            service.setAction(ShivamWatchmanService.ACTION_STOP);
            getContext().startService(service);
            JSObject result = new JSObject();
            result.put("stopping", true);
            call.resolve(result);
        } catch (Exception error) {
            call.reject("Smart Watchman बंद करता आला नाही.", error);
        }
    }

    @PluginMethod
    public void getWatchmanStatus(PluginCall call) {
        boolean enabled = getContext().getSharedPreferences("shivam_watchman", Context.MODE_PRIVATE)
            .getBoolean("user_enabled", false);
        JSObject result = new JSObject();
        result.put("enabled", enabled);
        call.resolve(result);
    }
}
