import { describe, expect, it } from 'vitest';
import { parseDeviceVoiceCommand } from './device-voice-actions';

describe('parseDeviceVoiceCommand', () => {
  it.each([
    ['व्हॉट्सअॅप उघडा', { type: 'launch-app', packageName: 'com.whatsapp' }],
    ['open WhatsApp', { type: 'launch-app', packageName: 'com.whatsapp' }],
    ['YouTube उघडा', { type: 'launch-app', packageName: 'com.google.android.youtube' }],
    ['आवाज वाढवा', { type: 'volume', direction: 'up' }],
    ['आवाज कमी करा', { type: 'volume', direction: 'down' }],
    ['टॉर्च चालू करा', { type: 'torch', enabled: true }],
    ['फ्लॅशलाइट बंद करा', { type: 'torch', enabled: false }],
    ['स्क्रीन लॉक करा', { type: 'screen', action: 'lock' }],
    ['फोन जागा करा', { type: 'screen', action: 'wake' }],
    ['सेटिंग्ज उघडा', { type: 'settings', section: 'general' }],
    ['Wi-Fi सेटिंग्ज उघडा', { type: 'settings', section: 'wifi' }],
    ['Bluetooth सेटिंग उघडा', { type: 'settings', section: 'bluetooth' }],
    ['कॉल करा 9876543210', { type: 'dial', number: '9876543210' }],
    ['संदेश पाठवा 9876543210 नमस्कार उद्या भेटू', { type: 'sms', number: '9876543210', message: 'नमस्कार उद्या भेटू' }],
  ] as const)('parses %s', (input, expected) => {
    expect(parseDeviceVoiceCommand(input)).toMatchObject(expected);
  });

  it('rejects unsafe or incomplete phone numbers', () => {
    expect(parseDeviceVoiceCommand('कॉल करा 123')).toBeNull();
    expect(parseDeviceVoiceCommand('संदेश पाठवा 123 नमस्कार')).toBeNull();
  });

  it('does not treat ordinary conversation as a device action', () => {
    expect(parseDeviceVoiceCommand('आज हवामान कसे आहे')).toBeNull();
  });
});
