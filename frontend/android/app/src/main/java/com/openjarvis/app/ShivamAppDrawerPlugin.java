package com.openjarvis.app;

import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.os.Build;

import com.getcapacitor.JSArray;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

import java.util.HashSet;
import java.util.List;
import java.util.Set;

/** Lists launcher-visible apps only and opens a selected app. */
@CapacitorPlugin(name = "ShivamAppDrawer")
public class ShivamAppDrawerPlugin extends Plugin {
    @PluginMethod
    public void getApps(PluginCall call) {
        try {
            PackageManager pm = getContext().getPackageManager();
            Intent query = new Intent(Intent.ACTION_MAIN, null);
            query.addCategory(Intent.CATEGORY_LAUNCHER);
            List<ResolveInfo> activities;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                activities = pm.queryIntentActivities(query, PackageManager.ResolveInfoFlags.of(0));
            } else {
                activities = pm.queryIntentActivities(query, 0);
            }
            Set<String> seen = new HashSet<>();
            JSArray apps = new JSArray();
            for (ResolveInfo info : activities) {
                String packageName = info.activityInfo == null ? null : info.activityInfo.packageName;
                if (packageName == null || packageName.equals(getContext().getPackageName()) || !seen.add(packageName)) continue;
                JSObject app = new JSObject();
                app.put("name", info.loadLabel(pm).toString());
                app.put("packageName", packageName);
                apps.put(app);
            }
            JSObject result = new JSObject();
            result.put("apps", apps);
            call.resolve(result);
        } catch (Exception error) {
            call.reject("फोनवरील अॅप्सची यादी मिळवता आली नाही.", error);
        }
    }

    @PluginMethod
    public void launchApp(PluginCall call) {
        String packageName = call.getString("packageName");
        if (packageName == null || packageName.trim().isEmpty()) {
            call.reject("अॅप निवडलेले नाही.");
            return;
        }
        try {
            Intent launch = getContext().getPackageManager().getLaunchIntentForPackage(packageName);
            if (launch == null) {
                call.reject("हे अॅप उघडता येत नाही.");
                return;
            }
            launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            getContext().startActivity(launch);
            call.resolve();
        } catch (Exception error) {
            call.reject("अॅप उघडता आले नाही.", error);
        }
    }
}