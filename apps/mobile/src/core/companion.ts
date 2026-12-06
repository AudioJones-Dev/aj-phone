import {
  type EventType,
  type Priority,
  type SpeechEvent,
  validateSpeechEvent,
} from "@ajdigital/phone-event-contracts";
import { PhoneClient } from "@ajdigital/phone-sdk";
import { type MobileEngineBackend, type MobileSpeechEngine } from "./engine";
import { type PlatformMediaSession, type RemoteMediaCommand } from "./mediaSession";
import { type MobileConfigStore, type MobileDeviceConfig } from "./storage";

export interface MinimalPushNotification {
  event_id: string;
  source_id: string;
  event_type: EventType;
  priority: Priority;
  title: string;
  requires_fetch: boolean;
}

export interface PlaybackOutcome {
  spoken: boolean;
  backend?: MobileEngineBackend;
  reason?: string;
}

const AGENT_VOICE_MAP: Record<string, string> = {
  codex: "am_echo",
  claude: "af_bella",
  atlas: "bm_lewis",
  antigravity: "af_nova",
  agentops: "af_kore",
  elenchos: "bf_isabella",
  aro: "am_adam",
};

/**
 * Cross-device mobile controller covering:
 * - Mode 1: Standalone offline speech (shared text, documents)
 * - Mode 2: Desktop-connected companion (encrypted pairing + cross-device claim dedup)
 * - Mode 3: Ecosystem notifications (privacy-minimal push wake + authorized fetch)
 */
export class MobileCompanionController {
  private config: MobileDeviceConfig | null = null;
  private client: PhoneClient | null = null;
  private queue: SpeechEvent[] = [];
  private activeState: "idle" | "speaking" | "paused" | "muted" = "idle";
  private unsubscribeMedia: (() => void) | null = null;

  constructor(
    private readonly engine: MobileSpeechEngine,
    private readonly mediaSession: PlatformMediaSession,
    private readonly store: MobileConfigStore,
    private readonly fetchImpl?: typeof fetch,
  ) {}

  async initialize(): Promise<MobileDeviceConfig> {
    this.config = await this.store.load();
    this.reconnectClient();
    this.unsubscribeMedia?.();
    this.unsubscribeMedia = this.mediaSession.onRemoteCommand((cmd) => {
      void this.handleRemoteCommand(cmd);
    });
    return this.config;
  }

  dispose(): void {
    this.unsubscribeMedia?.();
    this.unsubscribeMedia = null;
  }

  private reconnectClient(): void {
    if (this.config?.pairedEndpoint && this.config.pairedToken) {
      this.client = new PhoneClient({
        endpoint: this.config.pairedEndpoint,
        token: this.config.pairedToken,
        fetchImpl: this.fetchImpl,
        allowInsecureLan: true,
      });
    } else {
      this.client = null;
    }
  }

  async pairWithGateway(
    endpoint: string,
    adminToken: string,
    allowInsecureLan = false,
  ): Promise<MobileDeviceConfig> {
    const cfg = this.config ?? (await this.initialize());
    const bootstrapClient = new PhoneClient({
      endpoint,
      token: adminToken,
      fetchImpl: this.fetchImpl,
      allowInsecureLan,
    });
    const { token: scopedToken } = await bootstrapClient.registerDevice({
      schema_version: "1.0",
      device_id: cfg.deviceId,
      display_name: cfg.displayName,
      platform: cfg.platform,
      form_factor: "mobile",
      operating_mode: "desktop_companion",
      preferred: false,
      do_not_disturb: cfg.doNotDisturb,
      online: true,
      push_provider: cfg.platform === "android" ? "fcm" : "apns",
      capabilities: {
        local_tts: true,
        kokoro_onnx: false,
        sherpa_onnx: true,
        os_tts_fallback: true,
        background_audio: true,
        bluetooth_audio: true,
        lock_screen_controls: true,
        push_notifications: true,
        speech_to_text: false,
      },
    });
    this.config = {
      ...cfg,
      operatingMode: "desktop_companion",
      pairedEndpoint: endpoint,
      pairedToken: scopedToken,
    };
    await this.store.save(this.config);
    this.reconnectClient();
    return this.config;
  }

  async setDoNotDisturb(enabled: boolean): Promise<void> {
    const cfg = this.config ?? (await this.initialize());
    this.config = { ...cfg, doNotDisturb: enabled };
    await this.store.save(this.config);
    if (this.client) {
      await this.client.updateDeviceState(cfg.deviceId, { do_not_disturb: enabled });
    }
  }

  /** Mode 1: Read shared text or document excerpt 100% locally offline. */
  async speakSharedText(text: string, sourceLabel = "android-share"): Promise<PlaybackOutcome> {
    return this.handleIncomingEvent({
      schema_version: "1.0",
      source_id: sourceLabel,
      event_type: "user.selected_text",
      priority: "normal",
      text,
      playback_mode: "manual",
      interrupt_policy: "none",
      metadata: {},
    });
  }

  /**
   * Handles a speech event across all 3 modes:
   * - Validates against canonical SpeechEvent v1.0 contract
   * - Enforces mute / Do Not Disturb (allowing critical alerts only)
   * - Acquires cross-device claim lease when paired to prevent duplicate speech
   * - Updates Media3 / AVFoundation lock-screen metadata without exposing confidential prose
   * - Never executes approvals automatically
   */
  async handleIncomingEvent(rawEvent: unknown): Promise<PlaybackOutcome> {
    const cfg = this.config ?? (await this.initialize());
    const parsed = validateSpeechEvent(rawEvent);
    if (!parsed.success) {
      return { spoken: false, reason: "invalid_event_contract" };
    }
    const event = parsed.data;

    if (cfg.muted) {
      return { spoken: false, reason: "muted" };
    }
    if (cfg.doNotDisturb && event.priority !== "critical") {
      return { spoken: false, reason: "do_not_disturb" };
    }
    if (event.routing?.delivery_policy === "desktop_only") {
      return { spoken: false, reason: "desktop_only_policy" };
    }

    // Mode 2/3 cross-device duplicate-speech prevention via claim lease
    const dedupKey = event.routing?.dedup_key;
    if (
      this.client &&
      dedupKey &&
      event.routing?.delivery_policy !== "all_authorized"
    ) {
      const claim = await this.client.claimEvent(cfg.deviceId, dedupKey);
      if (!claim.acquired) {
        return { spoken: false, reason: `already_claimed_by_${claim.owner_device_id}` };
      }
    }

    const isApproval = event.event_type === "agent.approval_required";
    const voice =
      (event.voice_profile_id && AGENT_VOICE_MAP[event.voice_profile_id]) ||
      AGENT_VOICE_MAP[event.source_id] ||
      cfg.defaultVoice;

    // Lock-screen metadata carries ONLY source/type title — never private message prose.
    this.mediaSession.updateNowPlaying({
      title: isApproval ? "Approval required" : "PHŌNĒ",
      artist: (event.agent_id ?? event.source_id).toUpperCase(),
      isApproval,
    });
    this.activeState = "speaking";
    this.mediaSession.setPlaybackState("speaking");

    const backend = await this.engine.speak({
      requestId: event.event_id ?? `mob_${Date.now()}`,
      text: event.text,
      voice,
      language: "en-us",
      speed: cfg.speed,
      volume: cfg.volume,
    });

    this.activeState = "idle";
    this.mediaSession.setPlaybackState("idle");
    return { spoken: true, backend };
  }

  /**
   * Mode 3: Handles privacy-minimal APNs/FCM wake envelopes.
   * Never assumes background speech is guaranteed; surfaces an alert and fetches
   * authorized text only when the app is active and paired.
   */
  async handleMinimalPush(
    push: MinimalPushNotification,
    appIsActive: boolean,
  ): Promise<{ action: "defer_to_foreground" | "ready_to_fetch" | "suppressed"; title: string }> {
    const cfg = this.config ?? (await this.initialize());
    if (cfg.doNotDisturb && push.priority !== "critical") {
      return { action: "suppressed", title: push.title };
    }
    if (!appIsActive) {
      return { action: "defer_to_foreground", title: push.title };
    }
    return { action: "ready_to_fetch", title: push.title };
  }

  async handleRemoteCommand(command: RemoteMediaCommand): Promise<void> {
    if (command === "pause") {
      await this.engine.pause();
      this.activeState = "paused";
      this.mediaSession.setPlaybackState("paused");
    } else if (command === "play") {
      await this.engine.resume();
      this.activeState = "speaking";
      this.mediaSession.setPlaybackState("speaking");
    } else if (command === "stop" || command === "skip") {
      await this.engine.stop();
      this.queue = [];
      this.activeState = "idle";
      this.mediaSession.setPlaybackState("idle");
    }
  }

  getState() {
    return {
      activeState: this.activeState,
      queueDepth: this.queue.length,
      config: this.config,
    };
  }
}
