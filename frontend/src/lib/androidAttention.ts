type NativeNotification = {
  id: string;
  packageName: string;
  title: string;
  body: string;
  postedAt: number;
};
type NativeStatusPayload = {
  notificationAccess: boolean;
  callScreeningRole: boolean;
  focusMode: boolean;
  focusScheduleEnabled: boolean;
  focusStart: string;
  focusEnd: string;
  notificationsJson: string;
  lastCall: string;
  vipNumbersJson: string;
  hideNotifications: boolean;
  vipRingBoost: boolean;
  vipRingVolume: number;
};
type NativeStatus = Omit<NativeStatusPayload, 'notificationsJson' | 'vipNumbersJson'> & {
  notifications: NativeNotification[];
  vipNumbers: string[];
};
type NativeAttentionPlugin = {
  getStatus(): Promise<NativeStatusPayload>;
  openNotificationAccessSettings(): Promise<void>;
  clearNotifications(): Promise<void>;
  saveFilterRules(options: { vipKeywords: string[]; mutedKeywords: string[]; urgentKeywords: string[] }): Promise<void>;
  setHideNotifications(options: { enabled: boolean }): Promise<void>;
  saveCallPrioritySettings(options: { enabled: boolean; ringVolume: number }): Promise<void>;
  requestCallScreeningRole(): Promise<void>;
  saveVipNumbers(options: { numbers: string[] }): Promise<void>;
  setFocusMode(options: { enabled: boolean }): Promise<void>;
  saveFocusSchedule(options: { enabled: boolean; start: string; end: string }): Promise<{ enabled: boolean; start: string; end: string }>;
  getRecentCalls(): Promise<{ lastCall: string }>;
};
const getPlugin = (): NativeAttentionPlugin => {
  const plugin = window.Capacitor?.Plugins?.ShivamAttention as NativeAttentionPlugin | undefined;
  if (!plugin) throw new Error('SHIVAM Android Attention सेवा उपलब्ध नाही.');
  return plugin;
};
const parseArray = <T,>(value: string): T[] => {
  try {
    const parsed: unknown = JSON.parse(value);
    return Array.isArray(parsed) ? parsed as T[] : [];
  } catch {
    return [];
  }
};
export const androidAttention = {
  isNative: () => window.Capacitor?.isNativePlatform?.() === true && window.Capacitor?.getPlatform?.() === 'android',
  getStatus: async (): Promise<NativeStatus> => {
    const status = await getPlugin().getStatus();
    const { notificationsJson, vipNumbersJson, ...rest } = status;
    return {
      ...rest,
      notifications: parseArray<NativeNotification>(notificationsJson),
      vipNumbers: parseArray<string>(vipNumbersJson),
    };
  },
  openNotificationAccessSettings: () => getPlugin().openNotificationAccessSettings(),
  clearNotifications: () => getPlugin().clearNotifications(),
  saveFilterRules: (options: { vipKeywords: string[]; mutedKeywords: string[]; urgentKeywords: string[] }) => getPlugin().saveFilterRules(options),
  setHideNotifications: (enabled: boolean) => getPlugin().setHideNotifications({ enabled }),
  saveCallPrioritySettings: (enabled: boolean, ringVolume: number) => getPlugin().saveCallPrioritySettings({ enabled, ringVolume }),
  requestCallScreeningRole: () => getPlugin().requestCallScreeningRole(),
  saveVipNumbers: (numbers: string[]) => getPlugin().saveVipNumbers({ numbers }),
  setFocusMode: (enabled: boolean) => getPlugin().setFocusMode({ enabled }),
  saveFocusSchedule: (enabled: boolean, start: string, end: string) => getPlugin().saveFocusSchedule({ enabled, start, end }),
  getRecentCalls: () => getPlugin().getRecentCalls(),
};
