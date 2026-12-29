import { isTauri } from './api';

/** Ask only from an explicit user action; never prompt while checking reminders. */
export async function requestSystemNotificationPermission(): Promise<boolean> {
  if (isTauri()) {
    try {
      const { isPermissionGranted, requestPermission } = await import('@tauri-apps/plugin-notification');
      if (await isPermissionGranted()) return true;
      return (await requestPermission()) === 'granted';
    } catch {
      return false;
    }
  }
  if (typeof Notification === 'undefined') return false;
  try {
    return (await Notification.requestPermission()) === 'granted';
  } catch {
    return false;
  }
}

export async function hasSystemNotificationPermission(): Promise<boolean> {
  if (isTauri()) {
    try {
      const { isPermissionGranted } = await import('@tauri-apps/plugin-notification');
      return await isPermissionGranted();
    } catch {
      return false;
    }
  }
  return typeof Notification !== 'undefined' && Notification.permission === 'granted';
}

export async function sendSystemNotification(title: string, body: string, tag?: string): Promise<boolean> {
  if (!(await hasSystemNotificationPermission())) return false;
  if (isTauri()) {
    try {
      const { sendNotification } = await import('@tauri-apps/plugin-notification');
      sendNotification({ title, body });
      return true;
    } catch {
      return false;
    }
  }
  if (typeof Notification === 'undefined') return false;
  try {
    new Notification(title, { body, tag });
    return true;
  } catch {
    return false;
  }
}
