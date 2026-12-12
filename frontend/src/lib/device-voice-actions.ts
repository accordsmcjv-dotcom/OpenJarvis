export type SettingsSection = 'general' | 'wifi' | 'bluetooth' | 'display' | 'sound' | 'location';

export type DeviceVoiceAction =
  | { type: 'launch-app'; label: string; packageName: string }
  | { type: 'volume'; direction: 'up' | 'down'; label: string }
  | { type: 'torch'; enabled: boolean; label: string }
  | { type: 'screen'; action: 'lock' | 'wake'; label: string }
  | { type: 'dial'; number: string; label: string }
  | { type: 'sms'; number: string; message: string; label: string }
  | { type: 'settings'; section: SettingsSection; label: string };

const APP_ALIASES: Array<{ names: string[]; label: string; packageName: string }> = [
  { names: ['whatsapp', 'व्हॉट्सअॅप', 'व्हाट्सअप'], label: 'WhatsApp', packageName: 'com.whatsapp' },
  { names: ['youtube', 'यूट्यूब'], label: 'YouTube', packageName: 'com.google.android.youtube' },
  { names: ['maps', 'google maps', 'नकाशा', 'गूगल मॅप्स'], label: 'Google Maps', packageName: 'com.google.android.apps.maps' },
  { names: ['chrome', 'क्रोम'], label: 'Chrome', packageName: 'com.android.chrome' },
  { names: ['camera', 'कॅमेरा'], label: 'Camera', packageName: 'com.android.camera2' },
  { names: ['settings', 'सेटिंग', 'सेटिंग्ज'], label: 'Settings', packageName: 'com.android.settings' },
];

const clean = (value: string) => value.trim().replace(/[।.!?]+$/g, '').trim();

export function parseDeviceVoiceCommand(transcript: string): DeviceVoiceAction | null {
  const text = clean(transcript).toLocaleLowerCase('mr-IN');
  if (!text) return null;

  const sms = text.match(/^(?:संदेश|मेसेज|sms)\s+(?:पाठवा|तयार करा|लिहा)\s+([+\d][\d\s-]{5,})\s+(.+)$/iu);
  if (sms) {
    const number = sms[1].replace(/[\s-]/g, '');
    if (/^\+?\d{7,15}$/.test(number)) return { type: 'sms', number, message: sms[2].trim(), label: 'SMS संदेश तयार करणे' };
  }

  const dial = text.match(/^(?:कॉल|फोन|call)\s+(?:करा|लावा|लाव|to)?\s*([+\d][\d\s-]{5,})$/iu);
  if (dial) {
    const number = dial[1].replace(/[\s-]/g, '');
    if (/^\+?\d{7,15}$/.test(number)) return { type: 'dial', number, label: 'Dialer उघडणे' };
  }

  if (/(?:आवाज|व्हॉल्यूम).*(?:वाढवा|जास्त|up)|(?:volume)\s+up/u.test(text)) return { type: 'volume', direction: 'up', label: 'आवाज वाढवणे' };
  if (/(?:आवाज|व्हॉल्यूम).*(?:कमी|खाली|down)|(?:volume)\s+down/u.test(text)) return { type: 'volume', direction: 'down', label: 'आवाज कमी करणे' };
  if (/(?:फ्लॅशलाइट|टॉर्च).*(?:चालू|लावा|on)|(?:torch)\s+on/u.test(text)) return { type: 'torch', enabled: true, label: 'फ्लॅशलाइट सुरू करणे' };
  if (/(?:फ्लॅशलाइट|टॉर्च).*(?:बंद|off)|(?:torch)\s+off/u.test(text)) return { type: 'torch', enabled: false, label: 'फ्लॅशलाइट बंद करणे' };
  if (/(?:स्क्रीन|फोन).*(?:लॉक|बंद करा)/u.test(text)) return { type: 'screen', action: 'lock', label: 'स्क्रीन लॉक करणे' };
  if (/(?:स्क्रीन|फोन).*(?:जागी|जागा|उघडा|wake)/u.test(text)) return { type: 'screen', action: 'wake', label: 'स्क्रीन जागी करणे' };

  const settingPatterns: Array<[RegExp, SettingsSection]> = [
    [/(?:wifi|wi-fi|वायफाय)/u, 'wifi'],
    [/(?:bluetooth|ब्लूटूथ)/u, 'bluetooth'],
    [/(?:display|brightness|डिस्प्ले|ब्राइटनेस)/u, 'display'],
    [/(?:sound|आवाज सेटिंग)/u, 'sound'],
    [/(?:location|लोकेशन|स्थान)/u, 'location'],
  ];
  if (/(?:सेटिंग|settings)/u.test(text)) {
    const match = settingPatterns.find(([pattern]) => pattern.test(text));
    const section = match?.[1] ?? 'general';
    const labels = { general: 'फोन Settings उघडणे', wifi: 'Wi-Fi Settings उघडणे', bluetooth: 'Bluetooth Settings उघडणे', display: 'Display Settings उघडणे', sound: 'Sound Settings उघडणे', location: 'Location Settings उघडणे' };
    return { type: 'settings', section, label: labels[section] };
  }

  const open = text.match(/^(?:उघडा|ओपन करा|open)\s+(.+)$/u);
  const appName = (open?.[1] ?? text).replace(/\s+(?:उघडा|ओपन करा|open)$/u, '').trim();
  const app = APP_ALIASES.find((candidate) => candidate.names.some((name) => appName === name || appName.endsWith(' ' + name)));
  return app ? { type: 'launch-app', label: app.label + ' उघडणे', packageName: app.packageName } : null;
}
