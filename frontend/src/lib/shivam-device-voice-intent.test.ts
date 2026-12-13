import { describe, expect, it } from 'vitest';
import { parseShivamDeviceVoiceIntent } from './shivam-device-voice-intent';

describe('parseShivamDeviceVoiceIntent', () => {
  it.each([
    ['आवाज वाढव', { type: 'volume', direction: 'up' }],
    ['volume down', { type: 'volume', direction: 'down' }],
    ['आवाज म्यूट कर', { type: 'volume', direction: 'mute' }],
    ['Wi-Fi सेटिंग उघड', { type: 'panel', panel: 'wifi' }],
    ['Bluetooth चालू कर', { type: 'panel', panel: 'bluetooth' }],
    ['bluetooth chalu kar', { type: 'panel', panel: 'bluetooth' }],
    ['इंटरनेट सेटिंग उघडा', { type: 'panel', panel: 'internet' }],
    ['display settings open', { type: 'panel', panel: 'display' }],
    ['notifications settings उघड', { type: 'panel', panel: 'notifications' }],
    ['sound settings open', { type: 'panel', panel: 'sound' }],
  ] as const)('maps "%s" to a supported device action', (phrase, expected) => {
    expect(parseShivamDeviceVoiceIntent(phrase)).toEqual(expected);
  });

  it.each(['फोनची स्थिती सांग', 'गाण्याचा आवाज किती आहे?', 'नमस्कार'])(
    'does not treat "%s" as a device-control command',
    (phrase) => expect(parseShivamDeviceVoiceIntent(phrase)).toBeNull(),
  );
});
