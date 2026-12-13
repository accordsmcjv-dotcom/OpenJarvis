import { registerPlugin } from "@capacitor/core";

export type ShivamControlPanel =
  | "internet"
  | "wifi"
  | "bluetooth"
  | "volume"
  | "sound"
  | "display"
  | "notifications";

export interface ShivamMediaVolume {
  volume: number;
  maximum: number;
  muted: boolean;
}

interface ShivamDeviceControlPlugin {
  openControlPanel(options: { panel: ShivamControlPanel }): Promise<{
    opened: boolean;
    panel: ShivamControlPanel;
  }>;
  adjustMediaVolume(options: {
    direction: "up" | "down" | "mute";
  }): Promise<ShivamMediaVolume>;
}

export const ShivamDeviceControl =
  registerPlugin<ShivamDeviceControlPlugin>("ShivamDevice");
