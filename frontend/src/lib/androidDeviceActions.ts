import { invoke } from '@tauri-apps/api/core';

const PLUGIN = 'plugin:shivam-device-actions';

const call = <T>(command: string, args?: Record<string, unknown>) =>
  invoke<T>(`${PLUGIN}|${command}`, args);

export const androidDeviceActions = {
  // Tauri 2 injects this marker only inside its native webview.
  isNative: () => typeof window !== 'undefined' && '__TAURI_INTERNALS__' in window,
  launchApp: (packageName: string) => call<void>('launch_app', { packageName }),
  adjustVolume: (direction: 'up' | 'down') => call<void>('adjust_volume', { direction }),
  setTorch: (enabled: boolean) => call<void>('set_torch', { enabled }),
  openDialer: (number?: string) => call<void>('open_dialer', { number }),
  composeSms: (number: string, message: string) => call<void>('compose_sms', { number, message }),
  openSettings: (section: 'general' | 'wifi' | 'bluetooth' | 'display' | 'sound' | 'location') =>
    call<void>('open_settings', { section }),
  lockScreen: () => call<void>('lock_screen'),
  wakeScreen: () => call<void>('wake_screen'),
};
