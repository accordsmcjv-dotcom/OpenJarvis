package com.openjarvis.app;

import android.Manifest;
import android.app.Activity;
import android.app.admin.DevicePolicyManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CameraManager;
import android.media.AudioManager;
import android.net.Uri;
import android.provider.Settings;
import android.view.WindowManager;

import androidx.activity.result.ActivityResult;

import com.getcapacitor.annotation.CapacitorPlugin;
import com.getcapacitor.PermissionState;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.annotation.ActivityCallback;
import com.getcapacitor.annotation.Permission;
import com.getcapacitor.annotation.PermissionCallback;
import com.getcapacitor.PluginMethod;

@CapacitorPlugin(
    name = "ShivamDeviceActions",
    permissions = {
        @Permission(alias = "camera", strings = { Manifest.permission.CAMERA })
    }
)
public final class ShivamDeviceActionsPlugin extends Plugin {

    @PluginMethod
    public void launchApp(PluginCall call) {
        String packageName = call.getString("packageName", "").trim();
        if (!DeviceActionValidation.isValidPackageName(packageName)) {
            call.reject("अवैध Android package नाव.");
            return;
        }
        try {
            Intent launchIntent = getContext().getPackageManager().getLaunchIntentForPackage(packageName);
            if (launchIntent == null) {
                call.reject("हे अॅप स्थापित नाही किंवा उघडता येत नाही.");
                return;
            }
            launchIntent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            getContext().startActivity(launchIntent);
            call.resolve();
        } catch (Exception error) {
            call.reject("अॅप उघडता आले नाही.", error);
        }
    }

    @PluginMethod
    public void adjustVolume(PluginCall call) {
        String direction = call.getString("direction", "");
        if (!"up".equals(direction) && !"down".equals(direction)) {
            call.reject("आवाजाची दिशा up किंवा down असावी.");
            return;
        }
        AudioManager audio = (AudioManager) getContext().getSystemService(Context.AUDIO_SERVICE);
        if (audio == null) {
            call.reject("Android आवाज नियंत्रण उपलब्ध नाही.");
            return;
        }
        audio.adjustStreamVolume(
            AudioManager.STREAM_MUSIC,
            "up".equals(direction) ? AudioManager.ADJUST_RAISE : AudioManager.ADJUST_LOWER,
            AudioManager.FLAG_SHOW_UI
        );
        call.resolve();
    }

    @PluginMethod
    public void setTorch(PluginCall call) {
        if (getPermissionState("camera") != PermissionState.GRANTED) {
            requestPermissionForAlias("camera", call, "torchPermissionCallback");
            return;
        }
        applyTorch(call);
    }

    @PermissionCallback
    private void torchPermissionCallback(PluginCall call) {
        if (getPermissionState("camera") == PermissionState.GRANTED) {
            applyTorch(call);
        } else {
            call.reject("फ्लॅशलाइटसाठी कॅमेरा परवानगी आवश्यक आहे.");
        }
    }

    private void applyTorch(PluginCall call) {
        Boolean enabled = call.getBoolean("enabled");
        if (enabled == null) {
            call.reject("फ्लॅशलाइटची स्थिती द्या.");
            return;
        }
        try {
            CameraManager camera = (CameraManager) getContext().getSystemService(Context.CAMERA_SERVICE);
            if (camera == null) {
                call.reject("या फोनमध्ये फ्लॅशलाइट उपलब्ध नाही.");
                return;
            }
            String selectedCamera = null;
            for (String id : camera.getCameraIdList()) {
                Boolean hasFlash = camera.getCameraCharacteristics(id)
                    .get(CameraCharacteristics.FLASH_INFO_AVAILABLE);
                if (Boolean.TRUE.equals(hasFlash)) {
                    selectedCamera = id;
                    break;
                }
            }
            if (selectedCamera == null) {
                call.reject("या फोनमध्ये फ्लॅशलाइट उपलब्ध नाही.");
                return;
            }
            camera.setTorchMode(selectedCamera, enabled);
            call.resolve();
        } catch (Exception error) {
            call.reject("फ्लॅशलाइट नियंत्रित करता आली नाही.", error);
        }
    }

    @PluginMethod
    public void openDialer(PluginCall call) {
        String number = call.getString("number", "").trim();
        if (!number.isEmpty() && !DeviceActionValidation.isValidPhoneNumber(number)) {
            call.reject("योग्य फोन नंबर द्या.");
            return;
        }
        Intent intent = new Intent(Intent.ACTION_DIAL).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        if (!number.isEmpty()) {
            intent.setData(Uri.fromParts("tel", number, null));
        }
        try {
            getContext().startActivity(intent);
            call.resolve();
        } catch (Exception error) {
            call.reject("फोन Dialer उघडता आला नाही.", error);
        }
    }

    @PluginMethod
    public void composeSms(PluginCall call) {
        String number = call.getString("number", "").trim();
        String message = call.getString("message", "");
        if (!DeviceActionValidation.isValidPhoneNumber(number) || message.trim().isEmpty()) {
            call.reject("योग्य नंबर आणि संदेश आवश्यक आहे.");
            return;
        }
        Intent intent = new Intent(Intent.ACTION_SENDTO, Uri.fromParts("smsto", number, null))
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        intent.putExtra("sms_body", message);
        try {
            getContext().startActivity(intent);
            call.resolve();
        } catch (Exception error) {
            call.reject("SMS composer उघडता आले नाही.", error);
        }
    }

    @PluginMethod
    public void openSettings(PluginCall call) {
        String section = call.getString("section", "general");
        if (!DeviceActionValidation.isValidSettingsSection(section)) {
            call.reject("असमर्थित Settings विभाग.");
            return;
        }
        String action;
        switch (section) {
            case "wifi": action = Settings.ACTION_WIFI_SETTINGS; break;
            case "bluetooth": action = Settings.ACTION_BLUETOOTH_SETTINGS; break;
            case "display": action = Settings.ACTION_DISPLAY_SETTINGS; break;
            case "sound": action = Settings.ACTION_SOUND_SETTINGS; break;
            case "location": action = Settings.ACTION_LOCATION_SOURCE_SETTINGS; break;
            default: action = Settings.ACTION_SETTINGS;
        }
        try {
            getContext().startActivity(new Intent(action).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            call.resolve();
        } catch (Exception error) {
            call.reject("फोन Settings उघडता आली नाही.", error);
        }
    }

    @PluginMethod
    public void lockScreen(PluginCall call) {
        DevicePolicyManager policy = (DevicePolicyManager) getContext()
            .getSystemService(Context.DEVICE_POLICY_SERVICE);
        ComponentName admin = new ComponentName(getContext(), ShivamDeviceAdminReceiver.class);
        if (policy == null) {
            call.reject("Android Device Admin सेवा उपलब्ध नाही.");
            return;
        }
        if (!policy.isAdminActive(admin)) {
            Intent intent = new Intent(DevicePolicyManager.ACTION_ADD_DEVICE_ADMIN);
            intent.putExtra(DevicePolicyManager.EXTRA_DEVICE_ADMIN, admin);
            intent.putExtra(
                DevicePolicyManager.EXTRA_ADD_EXPLANATION,
                "SHIVAM ला स्क्रीन लॉक करण्यासाठी Device Admin परवानगी आवश्यक आहे."
            );
            startActivityForResult(call, intent, "onDeviceAdminResult");
            return;
        }
        lockNow(call, policy);
    }

    @ActivityCallback
    private void onDeviceAdminResult(PluginCall call, ActivityResult result) {
        if (call == null) return;
        DevicePolicyManager policy = (DevicePolicyManager) getContext()
            .getSystemService(Context.DEVICE_POLICY_SERVICE);
        ComponentName admin = new ComponentName(getContext(), ShivamDeviceAdminReceiver.class);
        if (policy == null || !policy.isAdminActive(admin)) {
            call.reject("Device Admin परवानगी दिली नाही; स्क्रीन लॉक केलेली नाही.");
            return;
        }
        lockNow(call, policy);
    }

    private void lockNow(PluginCall call, DevicePolicyManager policy) {
        try {
            policy.lockNow();
            call.resolve();
        } catch (SecurityException error) {
            call.reject("स्क्रीन लॉक करण्याची परवानगी नाकारली गेली.", error);
        }
    }

    @PluginMethod
    public void wakeScreen(PluginCall call) {
        Activity activity = getActivity();
        if (activity == null) {
            call.reject("SHIVAM स्क्रीन जागी करण्यासाठी सक्रिय असणे आवश्यक आहे.");
            return;
        }
        activity.runOnUiThread(() -> {
            activity.getWindow().addFlags(WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON);
            call.resolve();
        });
    }
    @PluginMethod
    public void startWatchman(PluginCall call) {
        try {
            Intent service = new Intent(getContext(), ShivamWatchmanService.class);
            service.setAction(ShivamWatchmanService.ACTION_START);
            if (android.os.Build.VERSION.SDK_INT >= android.os.Build.VERSION_CODES.O) getContext().startForegroundService(service);
            else getContext().startService(service);
            call.resolve(new com.getcapacitor.JSObject().put("started", true));
        } catch (Exception error) { call.reject("Smart Watchman सुरू करता आला नाही.", error); }
    }
    @PluginMethod
    public void stopWatchman(PluginCall call) {
        try {
            Intent service = new Intent(getContext(), ShivamWatchmanService.class);
            service.setAction(ShivamWatchmanService.ACTION_STOP);
            getContext().startService(service);
            call.resolve(new com.getcapacitor.JSObject().put("stopping", true));
        } catch (Exception error) { call.reject("Smart Watchman बंद करता आला नाही.", error); }
    }
    @PluginMethod
    public void getWatchmanStatus(PluginCall call) {
        boolean enabled = getContext().getSharedPreferences("shivam_watchman", Context.MODE_PRIVATE).getBoolean("user_enabled", false);
        call.resolve(new com.getcapacitor.JSObject().put("enabled", enabled));
    }
}
