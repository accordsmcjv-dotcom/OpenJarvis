package com.openjarvis.shivamdeviceactions

import android.Manifest
import android.app.Activity
import android.app.admin.DevicePolicyManager
import android.content.ComponentName
import android.os.PowerManager
import android.content.Context
import android.content.Intent
import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraManager
import android.media.AudioManager
import android.net.Uri
import android.provider.Settings
import android.webkit.WebView
import androidx.activity.result.ActivityResult
import app.tauri.annotation.ActivityCallback
import app.tauri.annotation.Command
import app.tauri.annotation.InvokeArg
import app.tauri.annotation.Permission
import app.tauri.annotation.PermissionCallback
import app.tauri.annotation.TauriPlugin
import app.tauri.plugin.Invoke
import app.tauri.PermissionState
import app.tauri.plugin.Plugin

@InvokeArg
private class LaunchAppArgs {
    lateinit var packageName: String
}

@InvokeArg
private class VolumeArgs {
    lateinit var direction: String
}

@InvokeArg
private class TorchArgs {
    var enabled: Boolean = false
}

@InvokeArg
private class DialerArgs {
    var number: String? = null
}

@InvokeArg
private class SmsArgs {
    lateinit var number: String
    lateinit var message: String
}

@InvokeArg
private class SettingsArgs {
    var section: String? = null
}

@TauriPlugin(
    permissions = [
        Permission(strings = [Manifest.permission.CAMERA], alias = "camera")
    ]
)
class ShivamDeviceActionsPlugin(private val activity: Activity) : Plugin(activity) {

    @Command
    fun launchApp(invoke: Invoke) {
        try {
            val args = invoke.parseArgs(LaunchAppArgs::class.java)
            val packageName = args.packageName.trim()
            if (!DeviceActionValidation.isValidPackageName(packageName)) {
                invoke.reject("अवैध Android package नाव.")
                return
            }
            val intent = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
                .setPackage(packageName)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            if (activity.packageManager.queryIntentActivities(intent, 0).isEmpty()) {
                invoke.reject("हे अॅप स्थापित नाही किंवा उघडता येत नाही.")
                return
            }
            activity.startActivity(intent)
            invoke.resolve()
        } catch (error: Exception) {
            invoke.reject("अॅप उघडता आले नाही: ${error.message}")
        }
    }

    @Command
    fun adjustVolume(invoke: Invoke) {
        try {
            val args = invoke.parseArgs(VolumeArgs::class.java)
            val adjustment = when (args.direction) {
                "up" -> AudioManager.ADJUST_RAISE
                "down" -> AudioManager.ADJUST_LOWER
                else -> {
                    invoke.reject("आवाजाची दिशा up किंवा down असावी.")
                    return
                }
            }
            val audio = activity.getSystemService(Context.AUDIO_SERVICE) as? AudioManager
            if (audio == null) {
                invoke.reject("Android आवाज नियंत्रण उपलब्ध नाही.")
                return
            }
            audio.adjustStreamVolume(AudioManager.STREAM_MUSIC, adjustment, AudioManager.FLAG_SHOW_UI)
            invoke.resolve()
        } catch (error: Exception) {
            invoke.reject("आवाज बदलता आला नाही: ${error.message}")
        }
    }

    @Command
    fun setTorch(invoke: Invoke) {
        val args = try {
            invoke.parseArgs(TorchArgs::class.java)
        } catch (error: Exception) {
            invoke.reject("फ्लॅशलाइटची स्थिती द्या.")
            return
        }
        if (getPermissionState("camera") != PermissionState.GRANTED) {
            requestPermissionForAlias("camera", invoke, "torchPermissionCallback")
            return
        }
        applyTorch(invoke, args.enabled)
    }

    @PermissionCallback
    private fun torchPermissionCallback(invoke: Invoke) {
        val args = invoke.parseArgs(TorchArgs::class.java)
        if (getPermissionState("camera") == PermissionState.GRANTED) {
            applyTorch(invoke, args.enabled)
        } else {
            invoke.reject("फ्लॅशलाइटसाठी कॅमेरा परवानगी आवश्यक आहे.")
        }
    }

    private fun applyTorch(invoke: Invoke, enabled: Boolean) {
        try {
            val camera = activity.getSystemService(Context.CAMERA_SERVICE) as? CameraManager
            if (camera == null) {
                invoke.reject("या फोनमध्ये फ्लॅशलाइट उपलब्ध नाही.")
                return
            }
            val cameraId = camera.cameraIdList.firstOrNull { id ->
                camera.getCameraCharacteristics(id).get(CameraCharacteristics.FLASH_INFO_AVAILABLE) == true
            }
            if (cameraId == null) {
                invoke.reject("या फोनमध्ये फ्लॅशलाइट उपलब्ध नाही.")
                return
            }
            camera.setTorchMode(cameraId, enabled)
            invoke.resolve()
        } catch (error: Exception) {
            invoke.reject("फ्लॅशलाइट नियंत्रित करता आली नाही: ${error.message}")
        }
    }

    @Command
    fun openDialer(invoke: Invoke) {
        try {
            val args = invoke.parseArgs(DialerArgs::class.java)
            val intent = Intent(Intent.ACTION_DIAL)
            args.number?.trim()?.takeIf { it.isNotEmpty() }?.let {
                if (!DeviceActionValidation.isValidPhoneNumber(it)) {
                    invoke.reject("योग्य फोन नंबर द्या.")
                    return
                }
                intent.data = Uri.fromParts("tel", it, null)
            }
            activity.startActivity(intent)
            invoke.resolve()
        } catch (error: Exception) {
            invoke.reject("फोन Dialer उघडता आला नाही: ${error.message}")
        }
    }

    @Command
    fun composeSms(invoke: Invoke) {
        try {
            val args = invoke.parseArgs(SmsArgs::class.java)
            val number = args.number.trim()
            if (!DeviceActionValidation.isValidPhoneNumber(number) || args.message.isBlank()) {
                invoke.reject("योग्य नंबर आणि संदेश आवश्यक आहे.")
                return
            }
            val intent = Intent(Intent.ACTION_SENDTO, Uri.fromParts("smsto", number, null))
                .putExtra("sms_body", args.message)
            activity.startActivity(intent)
            invoke.resolve()
        } catch (error: Exception) {
            invoke.reject("SMS अॅप उघडता आले नाही: ${error.message}")
        }
    }

    @Command
    fun openSettings(invoke: Invoke) {
        try {
            val args = invoke.parseArgs(SettingsArgs::class.java)
            val section = args.section ?: "general"
            if (!DeviceActionValidation.isValidSettingsSection(section)) {
                invoke.reject("असमर्थित Settings विभाग.")
                return
            }
            val action = when (section) {
                "general" -> Settings.ACTION_SETTINGS
                "wifi" -> Settings.ACTION_WIFI_SETTINGS
                "bluetooth" -> Settings.ACTION_BLUETOOTH_SETTINGS
                "display" -> Settings.ACTION_DISPLAY_SETTINGS
                "sound" -> Settings.ACTION_SOUND_SETTINGS
                "location" -> Settings.ACTION_LOCATION_SOURCE_SETTINGS
                else -> {
                    invoke.reject("असमर्थित Settings विभाग.")
                    return
                }
            }
            activity.startActivity(Intent(action).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
            invoke.resolve()
        } catch (error: Exception) {
            invoke.reject("फोन Settings उघडता आली नाही: ${error.message}")
        }
    }

    @Command
    fun lockScreen(invoke: Invoke) {
        val policy = activity.getSystemService(Context.DEVICE_POLICY_SERVICE) as DevicePolicyManager
        val admin = ComponentName(activity, ShivamDeviceAdminReceiver::class.java)
        if (!policy.isAdminActive(admin)) {
            val intent = Intent(DevicePolicyManager.ACTION_ADD_DEVICE_ADMIN)
                .putExtra(DevicePolicyManager.EXTRA_DEVICE_ADMIN, admin)
                .putExtra(DevicePolicyManager.EXTRA_ADD_EXPLANATION, "SHIVAM ला तुमच्या स्पष्ट विनंतीवर फोन लॉक करण्यासाठी Device Admin परवानगी आवश्यक आहे.")
            startActivityForResult(invoke, intent, "onDeviceAdminResult")
            return
        }
        try {
            policy.lockNow()
            invoke.resolve()
        } catch (error: SecurityException) {
            invoke.reject("स्क्रीन लॉक करण्याची Device Admin परवानगी उपलब्ध नाही.")
        }
    }

    @ActivityCallback
    private fun onDeviceAdminResult(invoke: Invoke, result: ActivityResult) {
        val policy = activity.getSystemService(Context.DEVICE_POLICY_SERVICE) as DevicePolicyManager
        val admin = ComponentName(activity, ShivamDeviceAdminReceiver::class.java)
        if (!policy.isAdminActive(admin)) {
            invoke.reject("Device Admin परवानगी दिली नाही; स्क्रीन लॉक केलेली नाही.")
            return
        }
        try {
            policy.lockNow()
            invoke.resolve()
        } catch (error: SecurityException) {
            invoke.reject("स्क्रीन लॉक करण्याची परवानगी नाकारली गेली.")
        }
    }

    @Command
    fun wakeScreen(invoke: Invoke) {
        try {
            val power = activity.getSystemService(Context.POWER_SERVICE) as PowerManager
            @Suppress("DEPRECATION")
            val wakeLock = power.newWakeLock(
                PowerManager.SCREEN_BRIGHT_WAKE_LOCK or
                    PowerManager.ACQUIRE_CAUSES_WAKEUP or
                    PowerManager.ON_AFTER_RELEASE,
                "SHIVAM:WakeScreen"
            )
            wakeLock.acquire(1_000L)
            wakeLock.release()
            invoke.resolve()
        } catch (error: Exception) {
            invoke.reject("स्क्रीन जागी करता आली नाही: ${error.message}")
        }
    }

    override fun load(webView: WebView) {
        super.load(webView)
    }

}
