import fs from 'node:fs';
import path from 'node:path';

const appRoot = path.resolve('android/app/src/main');
const manifestPath = path.join(appRoot, 'AndroidManifest.xml');
if (!fs.existsSync(manifestPath)) throw new Error('Capacitor Android manifest सापडला नाही.');

const javaRoot = path.join(appRoot, 'java/com/openjarvis/app');
fs.mkdirSync(javaRoot, { recursive: true });

const plugin = String.raw`package com.openjarvis.app;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.app.role.RoleManager;
import android.content.Context;
import android.content.Intent;
import android.provider.Settings;
import android.os.Build;
import com.getcapacitor.*;
import com.getcapacitor.annotation.*;
import org.json.JSONArray;
import org.json.JSONObject;

@CapacitorPlugin(name = "ShivamAttention")
public class ShivamAttentionPlugin extends Plugin {
  private static final String PREFS = "shivam_attention_filter";

  @PluginMethod public void getStatus(PluginCall call) {
    Context c = getContext();
    String enabled = Settings.Secure.getString(c.getContentResolver(), "enabled_notification_listeners");
    boolean notificationAccess = enabled != null && enabled.contains(c.getPackageName());
    RoleManager roles = (RoleManager)c.getSystemService(Context.ROLE_SERVICE);
    boolean callRole = Build.VERSION.SDK_INT >= 29 && roles != null && roles.isRoleHeld(RoleManager.ROLE_CALL_SCREENING);
    android.content.SharedPreferences p = c.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    JSObject out = new JSObject();
    out.put("notificationAccess", notificationAccess);
    out.put("callScreeningRole", callRole);
    out.put("focusMode", p.getBoolean("focus_mode", false));
    out.put("focusScheduleEnabled", p.getBoolean("schedule_enabled", false));
    out.put("focusStart", p.getString("focus_start", "22:00"));
    out.put("focusEnd", p.getString("focus_end", "07:00"));
    out.put("notificationsJson", p.getString("notifications", "[]"));
    out.put("lastCall", p.getString("last_call", ""));
    out.put("vipNumbersJson", p.getString("vip_numbers", "[]"));
    out.put("hideNotifications", p.getBoolean("hide_notifications", false));
    out.put("vipRingBoost", p.getBoolean("vip_ring_boost", false));
    out.put("vipRingVolume", p.getInt("vip_ring_volume", 10));
    call.resolve(out);
  }

  @PluginMethod public void openNotificationAccessSettings(PluginCall call) {
    try {
      Intent i = new Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS);
      i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
      getContext().startActivity(i);
      call.resolve();
    } catch (Exception e) { call.reject("सूचना प्रवेश सेटिंग उघडता आली नाही.", e); }
  }

  @PluginMethod public void saveFilterRules(PluginCall call) {
    JSArray vip = call.getArray("vipKeywords");
    JSArray muted = call.getArray("mutedKeywords");
    JSArray urgent = call.getArray("urgentKeywords");
    android.content.SharedPreferences.Editor edit = getContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit();
    edit.putString("vip_keywords", vip == null ? "[]" : vip.toString());
    edit.putString("muted_keywords", muted == null ? "[]" : muted.toString());
    edit.putString("urgent_keywords", urgent == null ? "[]" : urgent.toString());
    edit.apply();
    call.resolve();
  }

  @PluginMethod public void setHideNotifications(PluginCall call) {
    Boolean enabled = call.getBoolean("enabled");
    if (enabled == null) { call.reject("सूचना लपवण्याची स्थिती द्या."); return; }
    getContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putBoolean("hide_notifications", enabled).apply();
    call.resolve();
  }

  @PluginMethod public void saveCallPrioritySettings(PluginCall call) {
    Boolean enabled = call.getBoolean("enabled");
    Integer level = call.getInt("ringVolume");
    if (enabled == null || level == null || level < 1 || level > 15) { call.reject("VIP Ring Volume 1 ते 15 दरम्यान द्या."); return; }
    getContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
      .putBoolean("vip_ring_boost", enabled).putInt("vip_ring_volume", level).apply();
    call.resolve();
  }

  @PluginMethod public void clearNotifications(PluginCall call) {
    getContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putString("notifications", "[]").apply();
    call.resolve();
  }

  @PluginMethod public void requestCallScreeningRole(PluginCall call) {
    if (Build.VERSION.SDK_INT < 29) { call.reject("फोन कॉल प्राधान्यासाठी Android 10 किंवा पुढील आवृत्ती आवश्यक आहे."); return; }
    try {
      RoleManager roles = (RoleManager)getContext().getSystemService(Context.ROLE_SERVICE);
      if (roles == null || !roles.isRoleAvailable(RoleManager.ROLE_CALL_SCREENING)) {
        call.reject("या फोनवर Call Screening भूमिका उपलब्ध नाही."); return;
      }
      getActivity().startActivity(roles.createRequestRoleIntent(RoleManager.ROLE_CALL_SCREENING));
      call.resolve();
    } catch (Exception e) { call.reject("Call Screening परवानगी उघडता आली नाही.", e); }
  }

  @PluginMethod public void saveVipNumbers(PluginCall call) {
    JSArray values = call.getArray("numbers");
    if (values == null) values = new JSArray();
    JSONArray cleaned = new JSONArray();
    for (int i = 0; i < values.length(); i++) {
      String value = values.optString(i, "").replaceAll("[^0-9+]", "");
      if (value.length() >= 7 && value.length() <= 16) cleaned.put(value);
    }
    getContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE)
      .edit().putString("vip_numbers", cleaned.toString()).apply();
    call.resolve();
  }

  @PluginMethod public void saveFocusSchedule(PluginCall call) {
    boolean enabled = call.getBoolean("enabled", false);
    String start = call.getString("start", "22:00");
    String end = call.getString("end", "07:00");
    if (!start.matches("([01][0-9]|2[0-3]):[0-5][0-9]") || !end.matches("([01][0-9]|2[0-3]):[0-5][0-9]") || start.equals(end)) {
      call.reject("Focus Mode साठी वेगवेगळ्या वेळा HH:mm स्वरूपात द्या."); return;
    }
    Context c = getContext();
    c.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
      .putBoolean("schedule_enabled", enabled).putString("focus_start", start)
      .putString("focus_end", end).apply();
    ShivamFocusScheduler.schedule(c);
    JSObject out = new JSObject(); out.put("enabled", enabled); out.put("start", start); out.put("end", end);
    call.resolve(out);
  }

  @PluginMethod public void setFocusMode(PluginCall call) {
    Boolean enabled = call.getBoolean("enabled");
    if (enabled == null) { call.reject("Focus Mode स्थिती द्या."); return; }
    getContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putBoolean("focus_mode", enabled).apply();
    call.resolve();
  }

  @PluginMethod public void getRecentCalls(PluginCall call) {
    String value = getContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString("last_call", "");
    call.resolve(new JSObject().put("lastCall", value));
  }
}

class ShivamNotificationListener extends android.service.notification.NotificationListenerService {
  @Override public void onNotificationPosted(android.service.notification.StatusBarNotification sbn) {
    if (sbn == null || getPackageName().equals(sbn.getPackageName())) return;
    android.app.Notification n = sbn.getNotification();
    if (n == null || n.extras == null) return;
    CharSequence titleValue = n.extras.getCharSequence(android.app.Notification.EXTRA_TITLE);
    String title = titleValue == null ? "" : titleValue.toString();
    CharSequence textValue = n.extras.getCharSequence(android.app.Notification.EXTRA_BIG_TEXT);
    if (textValue == null) textValue = n.extras.getCharSequence(android.app.Notification.EXTRA_TEXT);
    String body = textValue == null ? "" : textValue.toString();
    if (title.trim().isEmpty() && body.trim().isEmpty()) return;
    try {
      android.content.SharedPreferences p = getSharedPreferences("shivam_attention_filter", MODE_PRIVATE);
      JSONArray rows = new JSONArray(p.getString("notifications", "[]"));
      JSONObject item = new JSONObject();
      item.put("id", sbn.getKey());
      item.put("packageName", sbn.getPackageName());
      item.put("title", title.substring(0, Math.min(title.length(), 240)));
      item.put("body", body.substring(0, Math.min(body.length(), 1000)));
      item.put("postedAt", sbn.getPostTime());
      rows.put(item);
      while (rows.length() > 100) rows.remove(0);
      p.edit().putString("notifications", rows.toString()).apply();
      if (p.getBoolean("hide_notifications", false)) {
        String searchable = (title + " " + body).toLowerCase(java.util.Locale.ROOT);
        boolean vip = containsAny(searchable, p.getString("vip_keywords", "[]"));
        boolean urgent = containsAny(searchable, p.getString("urgent_keywords", "[]"));
        boolean muted = containsAny(searchable, p.getString("muted_keywords", "[]"));
        boolean focus = p.getBoolean("focus_mode", false);
        if (muted || (focus && !vip && !urgent)) cancelNotification(sbn.getKey());
      }
    } catch (Exception ignored) { }
  }
  private boolean containsAny(String text, String json) {
    try {
      JSONArray values = new JSONArray(json);
      for (int i = 0; i < values.length(); i++) {
        String term = values.optString(i, "").trim().toLowerCase(java.util.Locale.ROOT);
        if (!term.isEmpty() && text.contains(term)) return true;
      }
    } catch (Exception ignored) { }
    return false;
  }
}

class ShivamCallScreeningService extends android.telecom.CallScreeningService {
  @Override public void onScreenCall(android.telecom.Call.Details details) {
    String number = "";
    if (details != null && details.getHandle() != null) number = details.getHandle().getSchemeSpecificPart();
    String normalized = number.replaceAll("[^0-9+]", "");
    boolean vip = false;
    try {
      JSONArray rows = new JSONArray(getSharedPreferences("shivam_attention_filter", MODE_PRIVATE).getString("vip_numbers", "[]"));
      for (int i = 0; i < rows.length(); i++) {
        String saved = rows.optString(i, "").replaceAll("[^0-9+]", "");
        if (!saved.isEmpty() && (normalized.endsWith(saved) || saved.endsWith(normalized))) { vip = true; break; }
      }
      JSONObject last = new JSONObject();
      last.put("number", normalized);
      last.put("vip", vip);
      last.put("receivedAt", System.currentTimeMillis());
      getSharedPreferences("shivam_attention_filter", MODE_PRIVATE).edit().putString("last_call", last.toString()).apply();
    } catch (Exception ignored) { }
    if (vip) {
      android.content.SharedPreferences prefs = getSharedPreferences("shivam_attention_filter", MODE_PRIVATE);
      if (prefs.getBoolean("vip_ring_boost", false)) {
        android.media.AudioManager audio = (android.media.AudioManager)getSystemService(Context.AUDIO_SERVICE);
        if (audio != null) {
          int maximum = audio.getStreamMaxVolume(android.media.AudioManager.STREAM_RING);
          int target = Math.max(1, Math.min(maximum, prefs.getInt("vip_ring_volume", 10)));
          audio.setStreamVolume(android.media.AudioManager.STREAM_RING, target, android.media.AudioManager.FLAG_SHOW_UI);
        }
      }
    }
    CallResponse response = new CallResponse.Builder()
      .setDisallowCall(false).setRejectCall(false).setSkipCallLog(false)
      .setSkipNotification(false).setSilenceCall(false).build();
    respondToCall(details, response);
  }
}

class ShivamFocusScheduler {
  static void schedule(Context context) {
    android.content.SharedPreferences p = context.getSharedPreferences("shivam_attention_filter", Context.MODE_PRIVATE);
    AlarmManager manager = (AlarmManager)context.getSystemService(Context.ALARM_SERVICE);
    if (manager == null) return;
    manager.cancel(pending(context, 101, true));
    manager.cancel(pending(context, 102, false));
    if (!p.getBoolean("schedule_enabled", false)) return;
    String start = p.getString("focus_start", "22:00");
    String end = p.getString("focus_end", "07:00");
    String now = new java.text.SimpleDateFormat("HH:mm", java.util.Locale.ROOT).format(new java.util.Date());
    boolean active = start.compareTo(end) < 0
      ? now.compareTo(start) >= 0 && now.compareTo(end) < 0
      : now.compareTo(start) >= 0 || now.compareTo(end) < 0;
    p.edit().putBoolean("focus_mode", active).apply();
    scheduleOne(context, manager, start, true, 101);
    scheduleOne(context, manager, end, false, 102);
  }
  private static PendingIntent pending(Context c, int id, boolean enabled) {
    Intent i = new Intent(c, ShivamFocusScheduleReceiver.class);
    i.setAction("com.openjarvis.app.FOCUS_" + (enabled ? "ON" : "OFF"));
    return PendingIntent.getBroadcast(c, id, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
  }
  private static void scheduleOne(Context c, AlarmManager manager, String time, boolean enabled, int id) {
    try {
      String[] parts = time.split(":");
      java.util.Calendar when = java.util.Calendar.getInstance();
      when.set(java.util.Calendar.HOUR_OF_DAY, Integer.parseInt(parts[0]));
      when.set(java.util.Calendar.MINUTE, Integer.parseInt(parts[1]));
      when.set(java.util.Calendar.SECOND, 0);
      when.set(java.util.Calendar.MILLISECOND, 0);
      if (when.getTimeInMillis() <= System.currentTimeMillis()) when.add(java.util.Calendar.DAY_OF_YEAR, 1);
      manager.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, when.getTimeInMillis(), pending(c, id, enabled));
    } catch (Exception ignored) { }
  }
}

class ShivamFocusScheduleReceiver extends android.content.BroadcastReceiver {
  @Override public void onReceive(Context context, Intent intent) {
    if (intent == null) return;
    boolean enabled = intent.getAction() != null && intent.getAction().endsWith("FOCUS_ON");
    context.getSharedPreferences("shivam_attention_filter", Context.MODE_PRIVATE)
      .edit().putBoolean("focus_mode", enabled).apply();
    ShivamFocusScheduler.schedule(context);
  }
}

class ShivamAttentionBootReceiver extends android.content.BroadcastReceiver {
  @Override public void onReceive(Context context, Intent intent) {
    if (intent != null && (Intent.ACTION_BOOT_COMPLETED.equals(intent.getAction()) || Intent.ACTION_TIME_CHANGED.equals(intent.getAction()) || Intent.ACTION_TIMEZONE_CHANGED.equals(intent.getAction()))) ShivamFocusScheduler.schedule(context);
  }
}
`;

const notificationStart = plugin.indexOf('class ShivamNotificationListener');
const callStart = plugin.indexOf('class ShivamCallScreeningService');
const schedulerStart = plugin.indexOf('class ShivamFocusScheduler');
const receiverStart = plugin.indexOf('class ShivamFocusScheduleReceiver');
const bootStart = plugin.indexOf('class ShivamAttentionBootReceiver');
if ([notificationStart, callStart, schedulerStart, receiverStart, bootStart].some((index) => index < 0)) {
  throw new Error('Native Attention class boundary सापडली नाही.');
}
const writeJava = (name, body) => fs.writeFileSync(
  path.join(javaRoot, name + '.java'),
  'package com.openjarvis.app;\n' + body.trim() + '\n'
);
writeJava('ShivamAttentionPlugin', plugin.slice(0, notificationStart).replace('package com.openjarvis.app;\n\n', ''));
writeJava('ShivamNotificationListener', `import org.json.JSONArray;\nimport org.json.JSONObject;\n` + plugin.slice(notificationStart, callStart).replace('class ShivamNotificationListener', 'public class ShivamNotificationListener'));
writeJava('ShivamCallScreeningService', `import android.content.Context;
import org.json.JSONArray;
import org.json.JSONObject;
` + plugin.slice(callStart, schedulerStart).replace('class ShivamCallScreeningService', 'public class ShivamCallScreeningService'));
writeJava('ShivamFocusScheduler', `import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
` + plugin.slice(schedulerStart, receiverStart).replace('class ShivamFocusScheduler', 'public class ShivamFocusScheduler'));
writeJava('ShivamFocusScheduleReceiver', `import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
` + plugin.slice(receiverStart, bootStart).replace('class ShivamFocusScheduleReceiver', 'public class ShivamFocusScheduleReceiver'));
writeJava('ShivamAttentionBootReceiver', `import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
` + plugin.slice(bootStart).replace('class ShivamAttentionBootReceiver', 'public class ShivamAttentionBootReceiver'));

let manifest = fs.readFileSync(manifestPath, 'utf8');
const permissions = [
  'android.permission.RECEIVE_BOOT_COMPLETED',
  'android.permission.WAKE_LOCK',
  'android.permission.MODIFY_AUDIO_SETTINGS'
];
for (const permission of permissions) {
  if (!manifest.includes(permission)) manifest = manifest.replace(/(<manifest[^>]*>)/, '$1\n    <uses-permission android:name="' + permission + '" />');
}
const declarations = [
  '<service android:name=".ShivamNotificationListener" android:label="SHIVAM Notification Access" android:permission="android.permission.BIND_NOTIFICATION_LISTENER_SERVICE" android:exported="true"><intent-filter><action android:name="android.service.notification.NotificationListenerService" /></intent-filter></service>',
  '<service android:name=".ShivamCallScreeningService" android:label="SHIVAM Call Priority" android:permission="android.permission.BIND_SCREENING_SERVICE" android:exported="true"><intent-filter><action android:name="android.telecom.CallScreeningService" /></intent-filter></service>',
  '<receiver android:name=".ShivamFocusScheduleReceiver" android:exported="false" />',
  '<receiver android:name=".ShivamAttentionBootReceiver" android:enabled="true" android:exported="false"><intent-filter><action android:name="android.intent.action.BOOT_COMPLETED" /><action android:name="android.intent.action.TIME_SET" /><action android:name="android.intent.action.TIMEZONE_CHANGED" /></intent-filter></receiver>'
];
for (const declaration of declarations) {
  const name = declaration.match(/android:name="([^"]+)"/)[1];
  if (!manifest.includes(name)) manifest = manifest.replace('</application>', declaration + '\n</application>');
}
fs.writeFileSync(manifestPath, manifest);

const javaMain = path.join(javaRoot, 'MainActivity.java');
const kotlinMain = path.join(javaRoot, 'MainActivity.kt');
const mainPath = fs.existsSync(javaMain) ? javaMain : kotlinMain;
if (!fs.existsSync(mainPath)) throw new Error('Capacitor MainActivity सापडला नाही.');
let main = fs.readFileSync(mainPath, 'utf8');
const importLine = 'import com.openjarvis.app.ShivamAttentionPlugin;';
if (!main.includes(importLine)) main = main.replace(/(import com\.getcapacitor\.BridgeActivity;)/, '$1\n' + importLine);
if (mainPath.endsWith('.java')) {
  const registration = 'registerPlugin(ShivamAttentionPlugin.class);';
  if (!main.includes(registration)) main = main.replace('registerPlugin(ShivamDeviceActionsPlugin.class);', 'registerPlugin(ShivamDeviceActionsPlugin.class);\n    ' + registration);
} else {
  const kotlinImport = 'import com.openjarvis.app.ShivamAttentionPlugin';
  main = main.replace(importLine, kotlinImport);
  const registration = 'registerPlugin(ShivamAttentionPlugin::class.java)';
  if (!main.includes(registration)) main = main.replace('registerPlugin(ShivamDeviceActionsPlugin::class.java)', 'registerPlugin(ShivamDeviceActionsPlugin::class.java)\n    ' + registration);
}
fs.writeFileSync(mainPath, main);
console.log('SHIVAM Notification Listener, Call Screening आणि वेळापत्रक तयार.');
