import { Capacitor, registerPlugin } from '@capacitor/core';

interface ShivamDeviceActionsPlugin {
  launchApp(options: { packageName: string }): Promise<void>;
  adjustVolume(options: { direction: 'up' | 'down' }): Promise<void>;
  setTorch(options: { enabled: boolean }): Promise<void>;
  openDialer(options: { number?: string }): Promise<void>;
  lockScreen(): Promise<void>;
  wakeScreen(): Promise<void>;
}

const NativeActions = registerPlugin<ShivamDeviceActionsPlugin>('ShivamDeviceActions');

export const androidDeviceActions = {
  isNative: () => Capacitor.isNativePlatform() && Capacitor.getPlatform() === 'android',
  launchApp: (packageName: string) => NativeActions.launchApp({ packageName }),
  adjustVolume: (direction: 'up' | 'down') => NativeActions.adjustVolume({ direction }),
  setTorch: (enabled: boolean) => NativeActions.setTorch({ enabled }),
  openDialer: (number?: string) => NativeActions.openDialer({ number }),
  lockScreen: () => NativeActions.lockScreen(),
  wakeScreen: () => NativeActions.wakeScreen(),
};
