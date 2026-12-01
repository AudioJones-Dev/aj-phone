import { describe, expect, it } from "vitest";
import deviceSchema from "../schemas/device-registration.v1.json";
import schema from "../schemas/speech-event.v1.json";
import {
  DELIVERY_POLICIES,
  DEVICE_PLATFORMS,
  EVENT_TYPES,
  PRIORITIES,
  validateDeviceRegistration,
  validateSpeechEvent,
} from "../src/index";

describe("SpeechEvent v1.0 contract", () => {
  it("accepts a valid speech event and fills defaults", () => {
    const res = validateSpeechEvent({
      schema_version: "1.0",
      source_id: "codex",
      agent_id: "codex-engineer",
      event_type: "assistant.response",
      text: "The deployment completed successfully.",
      routing: {
        delivery_policy: "preferred_device",
        target_device_id: "pixel-9",
      },
    });
    expect(res.success).toBe(true);
    if (res.success) {
      expect(res.data.priority).toBe("normal");
      expect(res.data.playback_mode).toBe("manual");
      expect(res.data.interrupt_policy).toBe("none");
      expect(res.data.routing?.delivery_policy).toBe("preferred_device");
    }
  });

  it("rejects unsupported schema versions", () => {
    const res = validateSpeechEvent({
      schema_version: "2.0",
      source_id: "codex",
      event_type: "assistant.response",
      text: "Hello",
    });
    expect(res.success).toBe(false);
  });

  it("rejects unknown top-level properties (strict compatibility)", () => {
    const res = validateSpeechEvent({
      schema_version: "1.0",
      source_id: "codex",
      event_type: "assistant.response",
      text: "Hello",
      unexpected_flag: true,
    });
    expect(res.success).toBe(false);
  });

  it("keeps JSON schema enums aligned with TypeScript constants", () => {
    expect(schema.properties.event_type.enum).toEqual([...EVENT_TYPES]);
    expect(schema.properties.priority.enum).toEqual([...PRIORITIES]);
    expect(schema.properties.routing.properties.delivery_policy.enum).toEqual([
      ...DELIVERY_POLICIES,
    ]);
    expect(deviceSchema.properties.platform.enum).toEqual([...DEVICE_PLATFORMS]);
  });

  it("validates cross-device registration payloads", () => {
    const ok = validateDeviceRegistration({
      schema_version: "1.0",
      device_id: "android-pixel-9",
      display_name: "AJ Pixel 9",
      platform: "android",
      form_factor: "mobile",
      push_provider: "fcm",
      capabilities: {
        local_tts: true,
        sherpa_onnx: true,
        background_audio: true,
        bluetooth_audio: true,
        lock_screen_controls: true,
        push_notifications: true,
      },
    });
    expect(ok.success).toBe(true);
  });
});
