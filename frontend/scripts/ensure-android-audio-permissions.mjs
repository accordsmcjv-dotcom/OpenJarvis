import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';

const manifestPath = resolve('android/app/src/main/AndroidManifest.xml');
let manifest = readFileSync(manifestPath, 'utf8');
const appStart = manifest.indexOf('<application');

if (manifest.indexOf('<manifest') === -1 || appStart === -1) {
  throw new Error('AndroidManifest.xml has an unexpected structure');
}

const permissions = [
  'android.permission.RECORD_AUDIO',
  'android.permission.MODIFY_AUDIO_SETTINGS',
];
const missing = permissions.filter(
  (permission) => !manifest.includes('android:name="' + permission + '"'),
);

if (missing.length > 0) {
  const newline = String.fromCharCode(10);
  const declarations = missing
    .map((permission) => '    <uses-permission android:name="' + permission + '" />')
    .join(newline);
  manifest =
    manifest.slice(0, appStart) +
    declarations +
    newline +
    newline +
    manifest.slice(appStart);
  writeFileSync(manifestPath, manifest);
}

for (const permission of permissions) {
  if (!manifest.includes('android:name="' + permission + '"')) {
    throw new Error('Failed to declare ' + permission);
  }
}

console.log('Android microphone permissions are declared.');
