import { registerPlugin } from "@capacitor/core";
export type ShivamDeviceApp = { name: string; packageName: string };
interface ShivamAppDrawerPlugin {
  getApps(): Promise<{ apps: ShivamDeviceApp[] }>;
  launchApp(options: { packageName: string }): Promise<void>;
}
export const ShivamAppDrawer = registerPlugin<ShivamAppDrawerPlugin>("ShivamAppDrawer");
