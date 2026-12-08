import fs from 'node:fs';
import path from 'node:path';

const androidRoot = path.resolve('android');
const appRoot = path.join(androidRoot, 'app/src/main');
const manifestPath = path.join(appRoot, 'AndroidManifest.xml');
if (!fs.existsSync(manifestPath)) throw new Error('Capacitor Android manifest सापडला नाही.');

const javaRoot = path.join(appRoot, 'java/com/openjarvis/app');
fs.mkdirSync(javaRoot, { recursive: true });
fs.writeFileSync(path.join(javaRoot, 'ShivamDeviceActionsPlugin.java'), "package com.openjarvis.app;\n\nimport android.Manifest;\nimport android.content.Intent;\nimport android.media.AudioManager;\nimport android.net.Uri;\nimport android.hardware.camera2.CameraManager;\nimport android.content.Context;\nimport com.getcapacitor.*;\nimport com.getcapacitor.annotation.*;\n\n@CapacitorPlugin(\n    name = \"ShivamDeviceActions\",\n    permissions = { @Permission(alias = \"camera\", strings = { Manifest.permission.CAMERA }) }\n)\npublic class ShivamDeviceActionsPlugin extends Plugin {\n    @PluginMethod\n    public void launchApp(PluginCall call) {\n        String packageName = call.getString(\"packageName\", \"\").trim();\n        if (!packageName.matches(\"[A-Za-z][A-Za-z0-9_]*(\\\\.[A-Za-z][A-Za-z0-9_]*)+\")) {\n            call.reject(\"अवैध Android package नाव.\");\n            return;\n        }\n        try {\n            Intent intent = new Intent(Intent.ACTION_MAIN);\n            intent.addCategory(Intent.CATEGORY_LAUNCHER);\n            intent.setPackage(packageName);\n            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);\n            getContext().startActivity(intent);\n            call.resolve();\n        } catch (Exception error) {\n            call.reject(\"हे अॅप स्थापित नाही किंवा उघडता येत नाही.\", error);\n        }\n    }\n\n    @PluginMethod\n    public void adjustVolume(PluginCall call) {\n        String direction = call.getString(\"direction\", \"\");\n        if (!\"up\".equals(direction) && !\"down\".equals(direction)) {\n            call.reject(\"आवाजाची दिशा up किंवा down असावी.\");\n            return;\n        }\n        AudioManager audio = (AudioManager) getContext().getSystemService(Context.AUDIO_SERVICE);\n        if (audio == null) {\n            call.reject(\"Android आवाज नियंत्रण उपलब्ध नाही.\");\n            return;\n        }\n        audio.adjustStreamVolume(AudioManager.STREAM_MUSIC,\n            \"up\".equals(direction) ? AudioManager.ADJUST_RAISE : AudioManager.ADJUST_LOWER,\n            AudioManager.FLAG_SHOW_UI);\n        call.resolve();\n    }\n\n    @PluginMethod\n    public void openDialer(PluginCall call) {\n        String number = call.getString(\"number\", \"\").trim();\n        Intent intent = new Intent(Intent.ACTION_DIAL);\n        if (!number.isEmpty()) intent.setData(Uri.parse(\"tel:\" + Uri.encode(number)));\n        try {\n            getContext().startActivity(intent);\n            call.resolve();\n        } catch (Exception error) {\n            call.reject(\"फोन Dialer उघडता आला नाही.\", error);\n        }\n    }\n\n    @PluginMethod\n    public void setTorch(PluginCall call) {\n        if (!getPermissionState(\"camera\").equals(PermissionState.GRANTED)) {\n            requestPermissionForAlias(\"camera\", call, \"torchPermissionCallback\");\n            return;\n        }\n        applyTorch(call);\n    }\n\n    @PermissionCallback\n    private void torchPermissionCallback(PluginCall call) {\n        if (getPermissionState(\"camera\").equals(PermissionState.GRANTED)) applyTorch(call);\n        else call.reject(\"फ्लॅशलाइटसाठी कॅमेरा परवानगी आवश्यक आहे.\");\n    }\n\n    private void applyTorch(PluginCall call) {\n        Boolean enabled = call.getBoolean(\"enabled\");\n        if (enabled == null) {\n            call.reject(\"फ्लॅशलाइटची स्थिती द्या.\");\n            return;\n        }\n        try {\n            CameraManager camera = (CameraManager) getContext().getSystemService(Context.CAMERA_SERVICE);\n            for (String id : camera.getCameraIdList()) {\n                if (camera.getCameraCharacteristics(id).get(android.hardware.camera2.CameraCharacteristics.FLASH_INFO_AVAILABLE) == Boolean.TRUE) {\n                    camera.setTorchMode(id, enabled);\n                    call.resolve();\n                    return;\n                }\n            }\n            call.reject(\"या फोनमध्ये फ्लॅशलाइट उपलब्ध नाही.\");\n        } catch (Exception error) {\n            call.reject(\"फ्लॅशलाइट नियंत्रित करता आली नाही.\", error);\n        }\n    }\n}" + '\n');

const activityPath = path.join(javaRoot, 'MainActivity.java');
const kotlinPath = path.join(javaRoot, 'MainActivity.kt');
const target = fs.existsSync(activityPath) ? activityPath : kotlinPath;
if (!fs.existsSync(target)) throw new Error('Capacitor MainActivity सापडला नाही.');
let activity = fs.readFileSync(target, 'utf8');
const importLine = 'import com.getcapacitor.BridgeActivity;';
const pluginImport = 'import com.openjarvis.app.ShivamDeviceActionsPlugin;';
if (!activity.includes(pluginImport)) activity = activity.replace(importLine, importLine + '\n' + pluginImport);
if (!activity.includes('registerPlugin(ShivamDeviceActionsPlugin.class)')) {
  if (activity.includes('class MainActivity extends BridgeActivity {')) {
    activity = activity.replace('class MainActivity extends BridgeActivity {', 'class MainActivity extends BridgeActivity {\n    @Override\n    public void onCreate(android.os.Bundle savedInstanceState) {\n        registerPlugin(ShivamDeviceActionsPlugin.class);\n        super.onCreate(savedInstanceState);\n    }');
  } else if (activity.includes('class MainActivity : BridgeActivity() {')) {
    activity = activity.replace('class MainActivity : BridgeActivity() {', 'class MainActivity : BridgeActivity() {\n    override fun onCreate(savedInstanceState: android.os.Bundle?) {\n        registerPlugin(ShivamDeviceActionsPlugin::class.java)\n        super.onCreate(savedInstanceState)\n    }');
    activity = activity.replace(pluginImport, 'import com.openjarvis.app.ShivamDeviceActionsPlugin');
  } else throw new Error('MainActivity मध्ये सुरक्षित plugin registration जागा सापडली नाही.');
}
fs.writeFileSync(target, activity);

let manifest = fs.readFileSync(manifestPath, 'utf8');
if (!manifest.includes('android.permission.CAMERA')) {
  manifest = manifest.replace('<manifest', '<manifest');
  manifest = manifest.replace(/(<manifest[^>]*>)/, '$1\n    <uses-permission android:name="android.permission.CAMERA" />');
  fs.writeFileSync(manifestPath, manifest);
}
console.log('SHIVAM Android device actions native bridge तयार.');
