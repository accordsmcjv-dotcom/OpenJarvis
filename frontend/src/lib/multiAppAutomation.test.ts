import { describe, expect, it } from 'vitest';
import { buildLaunchSequence, type AppLaunchTarget } from './multiAppAutomation';

const apps: AppLaunchTarget[] = [
  { id: 'whatsapp', label: 'WhatsApp', packageName: 'com.whatsapp', fallback: 'https://www.whatsapp.com/' },
  { id: 'maps', label: 'Google Maps', packageName: 'com.google.android.apps.maps', fallback: 'https://maps.google.com/' },
];

describe('buildLaunchSequence', () => {
  it('preserves the order selected by the user', () => {
    expect(buildLaunchSequence(['maps', 'whatsapp'], apps).map((app) => app.id))
      .toEqual(['maps', 'whatsapp']);
  });

  it('ignores unknown and duplicate selections', () => {
    expect(buildLaunchSequence(['maps', 'missing', 'maps'], apps).map((app) => app.id))
      .toEqual(['maps']);
  });

  it('rejects malformed Android package names', () => {
    const invalid = [{ ...apps[0], packageName: 'com..bad' }];
    expect(buildLaunchSequence(['whatsapp'], invalid)).toEqual([]);
  });

  it('returns an empty sequence when nothing is selected', () => {
    expect(buildLaunchSequence([], apps)).toEqual([]);
  });
});
