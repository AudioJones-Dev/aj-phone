import type { DeliveryPolicy } from "@ajdigital/phone-event-contracts";

export type MobileOperatingMode = "standalone" | "desktop_companion" | "ecosystem";

export interface MobileDeviceConfig {
  deviceId: string;
  displayName: string;
  platform: "android" | "ios";
  operatingMode: MobileOperatingMode;
  deliveryPolicy: DeliveryPolicy;
  doNotDisturb: boolean;
  muted: boolean;
  speed: number;
  volume: number;
  defaultVoice: string;
  pairedEndpoint: string | null;
  pairedToken: string | null;
  retainTranscripts: false; // Enforced false by default (privacy invariant)
}

export interface MobileConfigStore {
  load(): Promise<MobileDeviceConfig>;
  save(config: MobileDeviceConfig): Promise<void>;
}

export const DEFAULT_MOBILE_CONFIG: MobileDeviceConfig = {
  deviceId: "android-companion-1",
  displayName: "PHŌNĒ Mobile",
  platform: "android",
  operatingMode: "standalone",
  deliveryPolicy: "preferred_device",
  doNotDisturb: false,
  muted: false,
  speed: 1.0,
  volume: 0.9,
  defaultVoice: "af_heart",
  pairedEndpoint: null,
  pairedToken: null,
  retainTranscripts: false,
};

export class InMemoryMobileConfigStore implements MobileConfigStore {
  private current: MobileDeviceConfig;

  constructor(initial?: Partial<MobileDeviceConfig>) {
    this.current = { ...DEFAULT_MOBILE_CONFIG, ...initial, retainTranscripts: false };
  }

  async load(): Promise<MobileDeviceConfig> {
    return { ...this.current };
  }

  async save(config: MobileDeviceConfig): Promise<void> {
    this.current = { ...config, retainTranscripts: false };
  }
}
