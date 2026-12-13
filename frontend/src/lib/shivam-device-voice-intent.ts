export type ShivamDeviceVoiceIntent =
  | { type: 'panel'; panel: 'internet' | 'wifi' | 'bluetooth' | 'volume' | 'sound' | 'display' | 'notifications' }
  | { type: 'volume'; direction: 'up' | 'down' | 'mute' };

export function parseShivamDeviceVoiceIntent(text: string): ShivamDeviceVoiceIntent | null {
  const value = String(text ?? '').normalize('NFKC').toLocaleLowerCase('mr-IN').replace(/\\s+/g, ' ').trim();
  if (!value) return null;

  if (/(आवाज वाढव|व्हॉल्यूम वाढव|volume up|increase volume|awaj vadhav|awaz vadhav|volume vadhav)/.test(value)) {
    return { type: 'volume', direction: 'up' };
  }
  if (/(आवाज कमी कर|व्हॉल्यूम कमी कर|volume down|decrease volume|awaj kami kar|awaz kami kar|volume kami kar)/.test(value)) {
    return { type: 'volume', direction: 'down' };
  }
  if (/(आवाज म्यूट|व्हॉल्यूम म्यूट|माध्यमांचा आवाज बंद|mute volume|media volume off|volume mute|awaj band kar|awaz band kar)/.test(value)) {
    return { type: 'volume', direction: 'mute' };
  }

  const requestsSettings = /(सेटिंग|settings?|पॅनेल|panel|उघड|उघडा|open|चालू कर|बंद कर|सुरू कर|start|on|off|dakhav|दाखव|chalu kar|suru kar|open kar|ughad|band kar)/.test(value);
  if (!requestsSettings) return null;

  if (/(bluetooth|ब्लूटूथ|ब्लुटूथ)/.test(value)) return { type: 'panel', panel: 'bluetooth' };
  if (/(wifi|wi-fi|वाय ?फाय|वाय-फाय)/.test(value)) return { type: 'panel', panel: 'wifi' };
  if (/(इंटरनेट|internet|नेटवर्क|network)/.test(value)) return { type: 'panel', panel: 'internet' };
  if (/(डिस्प्ले|display|brightness|ब्राइटनेस|स्क्रीन सेटिंग)/.test(value)) return { type: 'panel', panel: 'display' };
  if (/(सूचना सेटिंग|notifications?|नोटिफिकेशन|notification panel)/.test(value)) return { type: 'panel', panel: 'notifications' };
  if (/(आवाज सेटिंग|ध्वनी सेटिंग|sound settings?|volume settings?|व्हॉल्यूम सेटिंग)/.test(value)) return { type: 'panel', panel: 'sound' };
  return null;
}
