import fs from 'node:fs';
import path from 'node:path';

const pluginPath = path.resolve('android/app/src/main/java/com/openjarvis/app/ShivamDeviceActionsPlugin.java');
if (!fs.existsSync(pluginPath)) throw new Error('ShivamDeviceActionsPlugin.java सापडला नाही.');
let source = fs.readFileSync(pluginPath, 'utf8');
if (!source.includes('void openSettings(')) {
  const methods = `
    @PluginMethod public void openSettings(PluginCall call) {
        String section = call.getString("section", "general");
        String action;
        switch (section) {
            case "wifi": action = android.provider.Settings.ACTION_WIFI_SETTINGS; break;
            case "bluetooth": action = android.provider.Settings.ACTION_BLUETOOTH_SETTINGS; break;
            case "display": action = android.provider.Settings.ACTION_DISPLAY_SETTINGS; break;
            case "sound": action = android.provider.Settings.ACTION_SOUND_SETTINGS; break;
            case "location": action = android.provider.Settings.ACTION_LOCATION_SOURCE_SETTINGS; break;
            case "general": action = android.provider.Settings.ACTION_SETTINGS; break;
            default: call.reject("असमर्थित Settings विभाग."); return;
        }
        try {
            getContext().startActivity(new Intent(action).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            call.resolve();
        } catch (Exception error) {
            call.reject("फोन Settings उघडता आली नाही.", error);
        }
    }
    @PluginMethod public void composeSms(PluginCall call) {
        String number = call.getString("number", "").trim();
        String message = call.getString("message", "").trim();
        if (!number.matches("\\\\+?[0-9]{7,15}") || message.isEmpty()) {
            call.reject("योग्य नंबर आणि संदेश आवश्यक आहे."); return;
        }
        try {
            Intent intent = new Intent(Intent.ACTION_SENDTO, Uri.parse("smsto:" + Uri.encode(number)));
            intent.putExtra("sms_body", message);
            getContext().startActivity(intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            call.resolve();
        } catch (Exception error) {
            call.reject("SMS अॅप उघडता आले नाही.", error);
        }
    }
`;
  source = source.replace(/\n}\s*$/, '\n' + methods + '\n}\n');
  fs.writeFileSync(pluginPath, source);
}
console.log('SHIVAM phone Settings आणि SMS composer native कृती जोडल्या.');
