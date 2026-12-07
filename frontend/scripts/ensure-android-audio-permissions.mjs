import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';

const manifestPath = resolve('android/app/src/main/AndroidManifest.xml');
let manifest = readFileSync(manifestPath, 'utf8');

if (!/<manifest\\b/.test(manifest) || !/<application\\b/.test(manifest)) {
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
  const declarations = missing
    .map((permission) => '    <uses-permission android:name="' + permission + '" />')
    .join('\\n');
  manifest = manifest.replace(/\\s*<application\\b/, '\\n' + declarations + '\\n\\n    <application');
  writeFileSync(manifestPath, manifest);
}

for (const permission of permissions) {
  if (!manifest.includes('android:name="' + permission + '"')) {
    throw new Error('Failed to declare ' + permission);
  }
}

console.log('Android microphone permissions are declared.');
