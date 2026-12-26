import { Capacitor, registerPlugin } from '@capacitor/core';

type DeviceActionsPlugin = {
  launchApp(options: { packageName: string }): Promise<void>;
  adjustVolume(options: { direction: 'up' | 'down' }): Promise<void>;
  setTorch(options: { enabled: boolean }): Promise<void>;
  openDialer(options: { number?: string }): Promise<void>;
  composeSms(options: { number: string; message: string }): Promise<void>;
  openSettings(options: { section: 'general' | 'wifi' | 'bluetooth' | 'display' | 'sound' | 'location' }): Promise<void>;
  lockScreen(): Promise<void>;
  wakeScreen(): Promise<void>;
};

const plugin = registerPlugin<DeviceActionsPlugin>('ShivamDeviceActions');

export const androidDeviceActions = {
  isNative: () => Capacitor.isNativePlatform() && Capacitor.getPlatform() === 'android',
  launchApp: (packageName: string) => plugin.launchApp({ packageName }),
  adjustVolume: (direction: 'up' | 'down') => plugin.adjustVolume({ direction }),
  setTorch: (enabled: boolean) => plugin.setTorch({ enabled }),
  openDialer: (number?: string) => plugin.openDialer({ number }),
  composeSms: (number: string, message: string) => plugin.composeSms({ number, message }),
  openSettings: (section: 'general' | 'wifi' | 'bluetooth' | 'display' | 'sound' | 'location') =>
    plugin.openSettings({ section }),
  lockScreen: () => plugin.lockScreen(),
  wakeScreen: () => plugin.wakeScreen(),
};
