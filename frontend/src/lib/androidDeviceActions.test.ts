import { beforeEach, describe, expect, it, vi } from 'vitest';

const { pluginMock, capacitorMock, registerPluginMock } = vi.hoisted(() => {
  const pluginMock = {
    launchApp: vi.fn(),
    adjustVolume: vi.fn(),
    setTorch: vi.fn(),
    openDialer: vi.fn(),
    composeSms: vi.fn(),
    openSettings: vi.fn(),
    lockScreen: vi.fn(),
    wakeScreen: vi.fn(),
  };
  return {
    pluginMock,
    capacitorMock: { isNativePlatform: vi.fn(), getPlatform: vi.fn() },
    registerPluginMock: vi.fn(() => pluginMock),
  };
});

vi.mock('@capacitor/core', () => ({
  Capacitor: capacitorMock,
  registerPlugin: registerPluginMock,
}));

import { androidDeviceActions } from './androidDeviceActions';

describe('SHIVAM Capacitor device bridge', () => {
  beforeEach(() => {
    Object.values(pluginMock).forEach((method) => method.mockReset());
    capacitorMock.isNativePlatform.mockReturnValue(true);
    capacitorMock.getPlatform.mockReturnValue('android');
  });

  it('registers the real native plugin', () => {
    expect(registerPluginMock).toHaveBeenCalledWith('ShivamDeviceActions');
    expect(androidDeviceActions.isNative()).toBe(true);
  });

  it('passes package names to the native launch command', async () => {
    await androidDeviceActions.launchApp('com.example.app');
    expect(pluginMock.launchApp).toHaveBeenCalledWith({ packageName: 'com.example.app' });
  });

  it('opens the system SMS composer without sending a message', async () => {
    await androidDeviceActions.composeSms('+919876543210', 'नमस्कार');
    expect(pluginMock.composeSms).toHaveBeenCalledWith({
      number: '+919876543210',
      message: 'नमस्कार',
    });
  });

  it('passes torch, settings and screen requests to the plugin', async () => {
    await androidDeviceActions.setTorch(true);
    await androidDeviceActions.openSettings('wifi');
    await androidDeviceActions.lockScreen();
    expect(pluginMock.setTorch).toHaveBeenCalledWith({ enabled: true });
    expect(pluginMock.openSettings).toHaveBeenCalledWith({ section: 'wifi' });
    expect(pluginMock.lockScreen).toHaveBeenCalledOnce();
  });

  it('does not identify a desktop Tauri window as Android', () => {
    capacitorMock.isNativePlatform.mockReturnValue(false);
    expect(androidDeviceActions.isNative()).toBe(false);
  });
});
