type NativeNotification = {
  id: string;
  packageName: string;
  title: string;
  body: string;
  postedAt: number;
};
type NativeStatus = {
  notificationAccess: boolean;
  callScreeningRole: boolean;
  focusMode: boolean;
  focusScheduleEnabled: boolean;
  focusStart: string;
  focusEnd: string;
  notifications: NativeNotification[];
  lastCall: string;
  vipNumbers: string[];
};
type NativeAttentionPlugin = {
  getStatus(): Promise<NativeStatus>;
  openNotificationAccessSettings(): Promise<void>;
  requestCallScreeningRole(): Promise<void>;
  saveVipNumbers(options: { numbers: string[] }): Promise<void>;
  setFocusMode(options: { enabled: boolean }): Promise<void>;
  saveFocusSchedule(options: { enabled: boolean; start: string; end: string }): Promise<{ enabled: boolean; start: string; end: string }>;
  getRecentCalls(): Promise<{ lastCall: string }>;
};
type CapacitorBridge = {
  isNativePlatform?: () => boolean;
  getPlatform?: () => string;
  Plugins?: { ShivamAttention?: NativeAttentionPlugin };
};
declare global {
  interface Window {
    Capacitor?: CapacitorBridge;
  }
}
const getPlugin = (): NativeAttentionPlugin => {
  const plugin = window.Capacitor?.Plugins?.ShivamAttention;
  if (!plugin) throw new Error('SHIVAM Android Attention सेवा उपलब्ध नाही.');
  return plugin;
};
export const androidAttention = {
  isNative: () => window.Capacitor?.isNativePlatform?.() === true && window.Capacitor?.getPlatform?.() === 'android',
  getStatus: () => getPlugin().getStatus(),
  openNotificationAccessSettings: () => getPlugin().openNotificationAccessSettings(),
  requestCallScreeningRole: () => getPlugin().requestCallScreeningRole(),
  saveVipNumbers: (numbers: string[]) => getPlugin().saveVipNumbers({ numbers }),
  setFocusMode: (enabled: boolean) => getPlugin().setFocusMode({ enabled }),
  saveFocusSchedule: (enabled: boolean, start: string, end: string) => getPlugin().saveFocusSchedule({ enabled, start, end }),
  getRecentCalls: () => getPlugin().getRecentCalls(),
};
