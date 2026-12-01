import { type SpeechEvent, validateSpeechEvent } from "@ajdigital/phone-event-contracts";
import { type CapturedAssistantMessage } from "./adapters";

export const NATIVE_HOST_NAME = "com.ajdigital.phone";

export interface NativeMessagingPort {
  postMessage(message: unknown): void;
  disconnect(): void;
}

export type NativeMessageEnvelope =
  | { type: "speak"; event: SpeechEvent }
  | { type: "control"; action: "pause" | "resume" | "stop" | "skip" }
  | { type: "status" };

/**
 * Extension background bridge: never exposes tokens or native ports to webpage DOM JS.
 * Translates captured browser responses and context-menu selections into validated
 * SpeechEvent v1.0 messages sent exclusively over Chrome/Edge Native Messaging.
 */
export class ExtensionNativeBridge {
  private port: NativeMessagingPort | null = null;

  constructor(private readonly connectNative: (host: string) => NativeMessagingPort) {}

  isConnected(): boolean {
    return this.port !== null;
  }

  connect(): boolean {
    try {
      this.port = this.connectNative(NATIVE_HOST_NAME);
      return true;
    } catch {
      this.port = null;
      return false;
    }
  }

  disconnect(): void {
    this.port?.disconnect();
    this.port = null;
  }

  sendCapturedResponse(
    msg: CapturedAssistantMessage,
    voiceProfileId?: string,
  ): { sent: boolean; reason?: string } {
    const parsed = validateSpeechEvent({
      schema_version: "1.0",
      source_id: msg.sourceId,
      event_type: "assistant.response",
      priority: "normal",
      text: msg.text,
      voice_profile_id: voiceProfileId ?? null,
      playback_mode: "automatic",
      interrupt_policy: "none",
      routing: {
        delivery_policy: "preferred_device",
        dedup_key: `${msg.adapterId}:${msg.messageId}`,
      },
      metadata: {
        browser_adapter: msg.adapterId,
        message_id: msg.messageId,
      },
    });
    if (!parsed.success) {
      return { sent: false, reason: "invalid_speech_event" };
    }
    return this.post({ type: "speak", event: parsed.data });
  }

  sendSelectedText(text: string): { sent: boolean; reason?: string } {
    const parsed = validateSpeechEvent({
      schema_version: "1.0",
      source_id: "browser-selection",
      event_type: "user.selected_text",
      priority: "normal",
      text: text.trim(),
      reading_mode: "verbatim",
      playback_mode: "manual",
      interrupt_policy: "none",
      metadata: {},
    });
    if (!parsed.success) {
      return { sent: false, reason: "invalid_selection" };
    }
    return this.post({ type: "speak", event: parsed.data });
  }

  sendControl(action: "pause" | "resume" | "stop" | "skip"): { sent: boolean; reason?: string } {
    return this.post({ type: "control", action });
  }

  private post(envelope: NativeMessageEnvelope): { sent: boolean; reason?: string } {
    if (!this.port && !this.connect()) {
      return { sent: false, reason: "desktop_service_unavailable" };
    }
    try {
      this.port!.postMessage(envelope);
      return { sent: true };
    } catch {
      this.port = null;
      return { sent: false, reason: "native_port_disconnected" };
    }
  }
}
