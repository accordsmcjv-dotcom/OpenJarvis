import fs from 'node:fs';
import path from 'node:path';

const root = process.cwd();
const sourceRoot = path.join(root, 'android-native');
const appRoot = path.join(root, 'android/app/src/main');
const manifestPath = path.join(appRoot, 'AndroidManifest.xml');

if (!fs.existsSync(manifestPath)) {
  throw new Error('Capacitor AndroidManifest.xml सापडला नाही. आधी cap add android आणि cap sync android चालवा.');
}

const javaRoot = path.join(appRoot, 'java/com/openjarvis/app');
fs.mkdirSync(javaRoot, { recursive: true });

for (const filename of [
  'ShivamDeviceActionsPlugin.java',
  'ShivamDeviceAdminReceiver.java',
  'DeviceActionValidation.java',
  'ShivamWatchmanPlugin.java',
  'ShivamWatchmanService.java',
  'ShivamWatchmanBootReceiver.java',
]) {
  const source = path.join(sourceRoot, filename);
  if (!fs.existsSync(source)) throw new Error(`Checked-in native source सापडला नाही: ${source}`);
  fs.copyFileSync(source, path.join(javaRoot, filename));
}

const resRoot = path.join(appRoot, 'res');
for (const relative of ['xml/shivam_device_admin.xml', 'values/strings.xml']) {
  const source = path.join(sourceRoot, 'res', relative);
  const destination = path.join(resRoot, relative);
  fs.mkdirSync(path.dirname(destination), { recursive: true });
  if (relative.endsWith('strings.xml') && fs.existsSync(destination)) {
    const existing = fs.readFileSync(destination, 'utf8');
    if (!existing.includes('shivam_device_admin_description')) {
      const addition = '    <string name="shivam_device_admin_description">SHIVAM can lock the screen only after you explicitly activate Device Admin and request the lock action.</string>';
      fs.writeFileSync(destination, existing.replace('</resources>', addition + '\n</resources>'));
    }
  } else {
    fs.copyFileSync(source, destination);
  }
}

const testSource = path.join(sourceRoot, 'tests/DeviceActionValidationTest.java');
const testRoot = path.resolve(root, 'android/app/src/test/java/com/openjarvis/app');
fs.mkdirSync(testRoot, { recursive: true });
fs.copyFileSync(testSource, path.join(testRoot, 'DeviceActionValidationTest.java'));

const javaActivity = path.join(javaRoot, 'MainActivity.java');
const kotlinActivity = path.join(javaRoot, 'MainActivity.kt');
const activityPath = fs.existsSync(javaActivity) ? javaActivity : kotlinActivity;
if (!fs.existsSync(activityPath)) throw new Error('Capacitor MainActivity.java किंवा MainActivity.kt सापडला नाही.');

let activity = fs.readFileSync(activityPath, 'utf8');
if (!activity.includes('ShivamDeviceActionsPlugin')) {
  if (activityPath.endsWith('.java')) {
    const onCreatePattern = /((?:@Override\s*)?(?:public|protected) void onCreate\s*\([^)]*\)\s*\{)/;
    if (onCreatePattern.test(activity)) {
      activity = activity.replace(onCreatePattern, `$1
        registerPlugin(ShivamDeviceActionsPlugin.class);
`);
    } else {
      const classPattern = /(class MainActivity extends BridgeActivity\s*\{)/;
      if (!classPattern.test(activity)) throw new Error('Java MainActivity ची अपेक्षित BridgeActivity रचना सापडली नाही.');
      activity = activity.replace(classPattern, `$1
    @Override
    protected void onCreate(android.os.Bundle savedInstanceState) {
        registerPlugin(ShivamDeviceActionsPlugin.class);
        super.onCreate(savedInstanceState);
    }
`);
    }
  } else {
    const onCreatePattern = /(override fun onCreate\s*\([^)]*\)\s*\{)/;
    if (onCreatePattern.test(activity)) {
      activity = activity.replace(onCreatePattern, `$1
        registerPlugin(ShivamDeviceActionsPlugin::class.java)
`);
    } else {
      const classPattern = /(class MainActivity\s*:\s*BridgeActivity\(\)\s*\{)/;
      if (!classPattern.test(activity)) throw new Error('Kotlin MainActivity ची अपेक्षित BridgeActivity रचना सापडली नाही.');
      activity = activity.replace(classPattern, `$1
    override fun onCreate(savedInstanceState: android.os.Bundle?) {
        registerPlugin(ShivamDeviceActionsPlugin::class.java)
        super.onCreate(savedInstanceState)
    }
`);
    }
  }
  fs.writeFileSync(activityPath, activity);
}


if (!activity.includes('ShivamWatchmanPlugin')) {
  if (activityPath.endsWith('.java')) {
    if (!activity.includes('registerPlugin(ShivamDeviceActionsPlugin.class);')) {
      throw new Error('ShivamDeviceActionsPlugin नोंदणी सापडली नाही; Watchman plugin सुरक्षितपणे जोडता आला नाही.');
    }
    activity = activity.replace(
      'registerPlugin(ShivamDeviceActionsPlugin.class);',
      'registerPlugin(ShivamDeviceActionsPlugin.class);\n        registerPlugin(ShivamWatchmanPlugin.class);',
    );
  } else {
    if (!activity.includes('registerPlugin(ShivamDeviceActionsPlugin::class.java)')) {
      throw new Error('ShivamDeviceActionsPlugin नोंदणी सापडली नाही; Watchman plugin सुरक्षितपणे जोडता आला नाही.');
    }
    activity = activity.replace(
      'registerPlugin(ShivamDeviceActionsPlugin::class.java)',
      'registerPlugin(ShivamDeviceActionsPlugin::class.java)\n        registerPlugin(ShivamWatchmanPlugin::class.java)',
    );
  }
  fs.writeFileSync(activityPath, activity);
}

let manifest = fs.readFileSync(manifestPath, 'utf8');
const permissions = [
  'android.permission.ACCESS_NETWORK_STATE',
  'android.permission.ACCESS_WIFI_STATE',
  'android.permission.CAMERA',
  'android.permission.FOREGROUND_SERVICE',
  'android.permission.FOREGROUND_SERVICE_SPECIAL_USE',
  'android.permission.POST_NOTIFICATIONS',
  'android.permission.RECEIVE_BOOT_COMPLETED',
];
const appStart = manifest.indexOf('<application');
if (appStart < 0) throw new Error('AndroidManifest.xml मध्ये application विभाग सापडला नाही.');

const missingPermissions = permissions.filter(
  (permission) => !manifest.includes(`android:name="${permission}"`),
);
if (missingPermissions.length) {
  const declarations = missingPermissions
    .map((permission) => `    <uses-permission android:name="${permission}" />`)
    .join('\n');
  manifest = manifest.slice(0, appStart) + declarations + '\n' + manifest.slice(appStart);
}

if (!manifest.includes('<queries>')) {
  const applicationIndex = manifest.indexOf('<application');
  manifest = manifest.slice(0, applicationIndex) + `    <queries>
        <intent>
            <action android:name="android.intent.action.MAIN" />
            <category android:name="android.intent.category.LAUNCHER" />
        </intent>
    </queries>
` + manifest.slice(applicationIndex);
}

if (!manifest.includes('ShivamDeviceAdminReceiver')) {
  manifest = manifest.replace('</application>', `        <receiver
            android:name=".ShivamDeviceAdminReceiver"
            android:description="@string/shivam_device_admin_description"
            android:label="SHIVAM Screen Lock"
            android:permission="android.permission.BIND_DEVICE_ADMIN"
            android:exported="true">
            <meta-data
                android:name="android.app.device_admin"
                android:resource="@xml/shivam_device_admin" />
            <intent-filter>
                <action android:name="android.app.action.DEVICE_ADMIN_ENABLED" />
            </intent-filter>
        </receiver>
    </application>`);
}

if (!manifest.includes('ShivamWatchmanService')) {
  manifest = manifest.replace('</application>', `        <service
            android:name=".ShivamWatchmanService"
            android:enabled="true"
            android:exported="false"
            android:foregroundServiceType="specialUse">
            <property
                android:name="android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE"
                android:value="opt-in device health monitoring and safety alerts" />
        </service>
        <receiver
            android:name=".ShivamWatchmanBootReceiver"
            android:enabled="true"
            android:exported="false">
            <intent-filter>
                <action android:name="android.intent.action.BOOT_COMPLETED" />
                <action android:name="android.intent.action.MY_PACKAGE_REPLACED" />
            </intent-filter>
        </receiver>
    </application>`);
}

fs.writeFileSync(manifestPath, manifest);

const gradlePath = path.resolve(root, 'android/app/build.gradle');
if (fs.existsSync(gradlePath)) {
  let gradle = fs.readFileSync(gradlePath, 'utf8');
  if (!gradle.includes('junit:junit')) {
    gradle = gradle.replace(/dependencies\s*\{/, (match) => `${match}\n    testImplementation 'junit:junit:4.13.2'`);
    fs.writeFileSync(gradlePath, gradle);
  }
}

console.log('SHIVAM Capacitor Native Plugin source, MainActivity registration, Manifest आणि native tests जोडले.');
