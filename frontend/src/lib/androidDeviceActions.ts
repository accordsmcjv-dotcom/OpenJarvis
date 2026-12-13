type DeviceActionsPlugin = {
  launchApp(options: { packageName: string }): Promise<void>;
  adjustVolume(options: { direction: 'up' | 'down' }): Promise<void>;
  setTorch(options: { enabled: boolean }): Promise<void>;
  openDialer(options: { number?: string }): Promise<void>;
  lockScreen(): Promise<void>;
  wakeScreen(): Promise<void>;
};

type CapacitorBridge = {
  isNativePlatform?: () => boolean;
  getPlatform?: () => string;
  Plugins?: Record<string, unknown>;
};

declare global {
  interface Window {
    Capacitor?: CapacitorBridge;
  }
}

const getPlugin = (): DeviceActionsPlugin => {
  const plugin = window.Capacitor?.Plugins?.ShivamDeviceActions as DeviceActionsPlugin | undefined;
  if (!plugin) throw new Error('SHIVAM Android native plugin उपलब्ध नाही.');
  return plugin;
};

export const androidDeviceActions = {
  isNative: () => window.Capacitor?.isNativePlatform?.() === true && window.Capacitor?.getPlatform?.() === 'android',
  launchApp: (packageName: string) => getPlugin().launchApp({ packageName }),
  adjustVolume: (direction: 'up' | 'down') => getPlugin().adjustVolume({ direction }),
  setTorch: (enabled: boolean) => getPlugin().setTorch({ enabled }),
  openDialer: (number?: string) => getPlugin().openDialer({ number }),
  lockScreen: () => getPlugin().lockScreen(),
  wakeScreen: () => getPlugin().wakeScreen(),
};
