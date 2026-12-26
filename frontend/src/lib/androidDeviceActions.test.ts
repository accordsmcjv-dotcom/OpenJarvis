import { beforeEach, describe, expect, it, vi } from 'vitest';

const { invokeMock } = vi.hoisted(() => ({ invokeMock: vi.fn() }));
vi.mock('@tauri-apps/api/core', () => ({ invoke: (...args: unknown[]) => invokeMock(...args) }));

import { androidDeviceActions } from './androidDeviceActions';

describe('SHIVAM Tauri Android device bridge', () => {
  beforeEach(() => invokeMock.mockReset());

  it('routes launch requests through the registered Tauri plugin', async () => {
    invokeMock.mockResolvedValue(undefined);
    await androidDeviceActions.launchApp('com.example.app');
    expect(invokeMock).toHaveBeenCalledWith(
      'plugin:shivam-device-actions|launch_app',
      { packageName: 'com.example.app' },
    );
  });

  it('routes SMS to the system composer command, not a send action', async () => {
    invokeMock.mockResolvedValue(undefined);
    await androidDeviceActions.composeSms('+919876543210', 'नमस्कार');
    expect(invokeMock).toHaveBeenCalledWith(
      'plugin:shivam-device-actions|compose_sms',
      { number: '+919876543210', message: 'नमस्कार' },
    );
  });

  it('routes torch and settings commands to the native plugin', async () => {
    invokeMock.mockResolvedValue(undefined);
    await androidDeviceActions.setTorch(true);
    await androidDeviceActions.openSettings('wifi');
    expect(invokeMock).toHaveBeenNthCalledWith(1, 'plugin:shivam-device-actions|set_torch', { enabled: true });
    expect(invokeMock).toHaveBeenNthCalledWith(2, 'plugin:shivam-device-actions|open_settings', { section: 'wifi' });
  });
});
