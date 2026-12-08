package com.openjarvis.app;

import android.Manifest;
import android.content.Intent;
import android.media.AudioManager;
import android.net.Uri;
import android.hardware.camera2.CameraManager;
import android.content.Context;
import com.getcapacitor.*;
import com.getcapacitor.annotation.*;

@CapacitorPlugin(
    name = "ShivamDeviceActions",
    permissions = { @Permission(alias = "camera", strings = { Manifest.permission.CAMERA }) }
)
public class ShivamDeviceActionsPlugin extends Plugin {
    @PluginMethod
    public void launchApp(PluginCall call) {
        String packageName = call.getString("packageName", "").trim();
        if (!packageName.matches("[A-Za-z][A-Za-z0-9_]*(\\.[A-Za-z][A-Za-z0-9_]*)+")) {
            call.reject("अवैध Android package नाव.");
            return;
        }
        try {
            Intent intent = new Intent(Intent.ACTION_MAIN);
            intent.addCategory(Intent.CATEGORY_LAUNCHER);
            intent.setPackage(packageName);
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            getContext().startActivity(intent);
            call.resolve();
        } catch (Exception error) {
            call.reject("हे अॅप स्थापित नाही किंवा उघडता येत नाही.", error);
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
        audio.adjustStreamVolume(AudioManager.STREAM_MUSIC,
            "up".equals(direction) ? AudioManager.ADJUST_RAISE : AudioManager.ADJUST_LOWER,
            AudioManager.FLAG_SHOW_UI);
        call.resolve();
    }

    @PluginMethod
    public void openDialer(PluginCall call) {
        String number = call.getString("number", "").trim();
        Intent intent = new Intent(Intent.ACTION_DIAL);
        if (!number.isEmpty()) intent.setData(Uri.parse("tel:" + Uri.encode(number)));
        try {
            getContext().startActivity(intent);
            call.resolve();
        } catch (Exception error) {
            call.reject("फोन Dialer उघडता आला नाही.", error);
        }
    }

    @PluginMethod
    public void setTorch(PluginCall call) {
        if (!getPermissionState("camera").equals(PermissionState.GRANTED)) {
            requestPermissionForAlias("camera", call, "torchPermissionCallback");
            return;
        }
        applyTorch(call);
    }

    @PermissionCallback
    private void torchPermissionCallback(PluginCall call) {
        if (getPermissionState("camera").equals(PermissionState.GRANTED)) applyTorch(call);
        else call.reject("फ्लॅशलाइटसाठी कॅमेरा परवानगी आवश्यक आहे.");
    }

    private void applyTorch(PluginCall call) {
        Boolean enabled = call.getBoolean("enabled");
        if (enabled == null) {
            call.reject("फ्लॅशलाइटची स्थिती द्या.");
            return;
        }
        try {
            CameraManager camera = (CameraManager) getContext().getSystemService(Context.CAMERA_SERVICE);
            for (String id : camera.getCameraIdList()) {
                if (camera.getCameraCharacteristics(id).get(android.hardware.camera2.CameraCharacteristics.FLASH_INFO_AVAILABLE) == Boolean.TRUE) {
                    camera.setTorchMode(id, enabled);
                    call.resolve();
                    return;
                }
            }
            call.reject("या फोनमध्ये फ्लॅशलाइट उपलब्ध नाही.");
        } catch (Exception error) {
            call.reject("फ्लॅशलाइट नियंत्रित करता आली नाही.", error);
        }
    }
}