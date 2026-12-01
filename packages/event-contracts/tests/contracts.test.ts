import { describe, expect, it } from "vitest";
import schema from "../schemas/speech-event.v1.json";
import { EVENT_TYPES, PRIORITIES, validateSpeechEvent } from "../src/index";

describe("SpeechEvent v1.0 contract", () => {
  it("accepts a valid speech event and fills defaults", () => {
    const res = validateSpeechEvent({
      schema_version: "1.0",
      source_id: "codex",
      agent_id: "codex-engineer",
      event_type: "assistant.response",
      text: "The deployment completed successfully.",
    });
    expect(res.success).toBe(true);
    if (res.success) {
      expect(res.data.priority).toBe("normal");
      expect(res.data.playback_mode).toBe("manual");
      expect(res.data.interrupt_policy).toBe("none");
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
  });
});
