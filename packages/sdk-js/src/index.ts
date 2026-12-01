import {
  type AdapterRecord,
  type DeliveryPolicy,
  type DeviceRegistration,
  type EventType,
  type Priority,
  type QueueItemSummary,
  type ReadingMode,
  type StatusSnapshot,
  type VoiceProfile,
  validateDeviceRegistration,
  validateSpeechEvent,
} from "@ajdigital/phone-event-contracts";

export interface PhoneClientOptions {
  endpoint: string;
  token: string;
  fetchImpl?: typeof fetch;
  allowInsecureLan?: boolean;
}

export interface SpeakOptions {
  text: string;
  sourceId?: string;
  agentId?: string | null;
  sessionId?: string | null;
  eventType?: EventType;
  priority?: Priority;
  voiceProfileId?: string | null;
  readingMode?: ReadingMode | null;
  playbackMode?: "manual" | "automatic";
  interruptPolicy?: "none" | "pause_current" | "stop_current" | "clear_queue";
  routing?: {
    delivery_policy?: DeliveryPolicy;
    target_device_id?: string | null;
    origin_device_id?: string | null;
    dedup_key?: string | null;
  } | null;
  metadata?: Record<string, unknown>;
}

export interface SpeakResponse {
  request_id: string;
  event_id: string;
  status: "queued" | "deduplicated" | "filtered" | "dropped" | "routed_remote";
  queue_position: number | null;
  reason?: string | null;
  routed_devices?: string[];
}

export interface RegisteredDevice extends DeviceRegistration {
  registered_at: string;
}

export interface ClaimResult {
  acquired: boolean;
  owner_device_id: string;
  dedup_key: string;
}

export class PhoneApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
    message: string,
    public readonly requestId?: string,
  ) {
    super(message);
    this.name = "PhoneApiError";
  }
}

export function assertSafeEndpoint(endpoint: string, allowInsecureLan = false): string {
  const url = new URL(endpoint);
  const host = url.hostname.toLowerCase();
  const isLoopback = host === "127.0.0.1" || host === "localhost" || host === "::1";
  const isPrivateLan =
    /^10\./.test(host) ||
    /^192\.168\./.test(host) ||
    /^172\.(1[6-9]|2\d|3[01])\./.test(host) ||
    /^100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\./.test(host); // Tailscale CGNAT 100.64.0.0/10

  if (url.protocol === "https:") {
    return endpoint.replace(/\/+$/, "");
  }
  if (url.protocol === "http:" && (isLoopback || (allowInsecureLan && isPrivateLan))) {
    return endpoint.replace(/\/+$/, "");
  }
  throw new Error(
    `Refusing insecure non-loopback PHŌNĒ endpoint '${endpoint}'. Use HTTPS (or encrypted Tailscale/LAN).`,
  );
}

export class PhoneClient {
  private readonly endpoint: string;
  private readonly token: string;
  private readonly fetchImpl: typeof fetch;

  constructor(options: PhoneClientOptions) {
    this.endpoint = assertSafeEndpoint(options.endpoint, options.allowInsecureLan ?? false);
    this.token = options.token;
    this.fetchImpl = options.fetchImpl ?? fetch;
  }

  private async request<T>(path: string, init?: RequestInit): Promise<T> {
    const res = await this.fetchImpl(`${this.endpoint}${path}`, {
      ...init,
      headers: {
        Authorization: `Bearer ${this.token}`,
        "Content-Type": "application/json",
        ...(init?.headers ?? {}),
      },
    });
    if (!res.ok) {
      let code = `HTTP_${res.status}`;
      let message = `${res.status} ${res.statusText}`;
      let requestId: string | undefined;
      try {
        const body = (await res.json()) as {
          error?: { code?: string; message?: string; request_id?: string };
        };
        if (body.error) {
          code = body.error.code ?? code;
          message = body.error.message ?? message;
          requestId = body.error.request_id;
        }
      } catch {
        // leave default error message
      }
      throw new PhoneApiError(res.status, code, message, requestId);
    }
    return (await res.json()) as T;
  }

  async health(): Promise<{ status: string; version: string; engine_ready: boolean; engine_name: string }> {
    const res = await this.fetchImpl(`${this.endpoint}/health`);
    if (!res.ok) {
      throw new PhoneApiError(res.status, "HEALTH_FAILED", `Health check failed (${res.status})`);
    }
    return (await res.json()) as {
      status: string;
      version: string;
      engine_ready: boolean;
      engine_name: string;
    };
  }

  async speak(options: SpeakOptions): Promise<SpeakResponse> {
    const candidate = {
      schema_version: "1.0" as const,
      source_id: options.sourceId ?? "phone-sdk",
      agent_id: options.agentId ?? null,
      session_id: options.sessionId ?? null,
      event_type: options.eventType ?? "assistant.response",
      priority: options.priority ?? "normal",
      text: options.text,
      voice_profile_id: options.voiceProfileId ?? null,
      reading_mode: options.readingMode ?? null,
      playback_mode: options.playbackMode ?? "manual",
      interrupt_policy: options.interruptPolicy ?? "none",
      routing: options.routing ?? null,
      metadata: options.metadata ?? {},
    };
    const parsed = validateSpeechEvent(candidate);
    if (!parsed.success) {
      throw new PhoneApiError(400, "INVALID_EVENT", parsed.error.issues[0]?.message ?? "Invalid event");
    }
    return this.request<SpeakResponse>("/v1/speak", {
      method: "POST",
      body: JSON.stringify(parsed.data),
    });
  }

  pause(): Promise<StatusSnapshot> {
    return this.request<StatusSnapshot>("/v1/playback/pause", { method: "POST" });
  }

  resume(): Promise<StatusSnapshot> {
    return this.request<StatusSnapshot>("/v1/playback/resume", { method: "POST" });
  }

  stop(): Promise<StatusSnapshot> {
    return this.request<StatusSnapshot>("/v1/playback/stop", { method: "POST" });
  }

  skip(): Promise<StatusSnapshot> {
    return this.request<StatusSnapshot>("/v1/playback/skip", { method: "POST" });
  }

  updateSettings(patch: {
    muted?: boolean;
    volume?: number;
    speed?: number;
    voice_profile_id?: string;
    output_device?: string;
    automatic_reading?: boolean;
  }): Promise<StatusSnapshot> {
    return this.request<StatusSnapshot>("/v1/playback/settings", {
      method: "POST",
      body: JSON.stringify(patch),
    });
  }

  getStatus(): Promise<StatusSnapshot> {
    return this.request<StatusSnapshot>("/v1/status");
  }

  getVoices(): Promise<{
    engine: string;
    voices: string[];
    profiles: VoiceProfile[];
    active_profile: string;
  }> {
    return this.request("/v1/voices");
  }

  getQueue(): Promise<{ active: QueueItemSummary | null; pending: QueueItemSummary[]; count: number }> {
    return this.request("/v1/queue");
  }

  clearQueue(): Promise<{ cleared: number }> {
    return this.request("/v1/queue", { method: "DELETE" });
  }

  getAdapters(): Promise<{ adapters: AdapterRecord[] }> {
    return this.request("/v1/adapters");
  }

  listDevices(): Promise<{ devices: RegisteredDevice[] }> {
    return this.request("/v1/devices");
  }

  async registerDevice(
    registration: DeviceRegistration,
  ): Promise<{ device: RegisteredDevice; token: string }> {
    const parsed = validateDeviceRegistration(registration);
    if (!parsed.success) {
      throw new PhoneApiError(
        400,
        "INVALID_DEVICE",
        parsed.error.issues[0]?.message ?? "Invalid device registration",
      );
    }
    return this.request("/v1/devices/register", {
      method: "POST",
      body: JSON.stringify(parsed.data),
    });
  }

  updateDeviceState(
    deviceId: string,
    patch: { online?: boolean; preferred?: boolean; do_not_disturb?: boolean },
  ): Promise<{ device: RegisteredDevice }> {
    return this.request(`/v1/devices/${encodeURIComponent(deviceId)}/state`, {
      method: "POST",
      body: JSON.stringify(patch),
    });
  }

  claimEvent(deviceId: string, dedupKey: string): Promise<ClaimResult> {
    return this.request(`/v1/devices/${encodeURIComponent(deviceId)}/claim`, {
      method: "POST",
      body: JSON.stringify({ dedup_key: dedupKey }),
    });
  }

  revokeDevice(deviceId: string): Promise<{ revoked: boolean; device_id: string }> {
    return this.request(`/v1/devices/${encodeURIComponent(deviceId)}`, {
      method: "DELETE",
    });
  }

  eventsWebSocketUrl(): string {
    const wsBase = this.endpoint.replace(/^http/, "ws");
    return `${wsBase}/v1/events?token=${encodeURIComponent(this.token)}`;
  }
}
