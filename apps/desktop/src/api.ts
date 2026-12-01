import type {
  AdapterRecord,
  ListeningMode,
  QueueItemSummary,
  SessionRecord,
  StatusSnapshot,
  VoiceProfile,
} from "@ajdigital/phone-event-contracts";

export interface SessionsPayload {
  listening_mode: ListeningMode;
  focused_session_id: string | null;
  sessions: SessionRecord[];
  agentops_active_sessions: { session_id: string; state: string; title: string; harness: string }[];
}

export interface GatewayConfig {
  endpoint: string;
  token: string;
}

export interface VoicesPayload {
  engine: string;
  voices: string[];
  profiles: VoiceProfile[];
  active_profile: string;
}

export interface ModelInfo {
  id: string;
  display_name: string;
  version: string;
  license: string;
  runtime: string;
  provenance: string;
  installed: boolean;
  verified: boolean;
  status: string;
  size_mb: number;
  default: boolean;
}

export interface QueuePayload {
  active: QueueItemSummary | null;
  pending: QueueItemSummary[];
  count: number;
}

export interface AudioDeviceInfo {
  id: string;
  name: string;
  channels: number;
  default_samplerate: number;
  is_default: boolean;
}

export class PhoneGatewayClient {
  constructor(private config: GatewayConfig) {}

  setConfig(config: GatewayConfig) {
    this.config = config;
  }

  private async request<T>(path: string, init?: RequestInit): Promise<T> {
    const res = await fetch(`${this.config.endpoint}${path}`, {
      ...init,
      headers: {
        Authorization: `Bearer ${this.config.token}`,
        "Content-Type": "application/json",
        ...(init?.headers ?? {}),
      },
    });
    if (!res.ok) {
      let detail = `${res.status} ${res.statusText}`;
      try {
        const body = (await res.json()) as { error?: { code?: string; message?: string } };
        if (body.error?.message) {
          detail = `${body.error.code ?? res.status}: ${body.error.message}`;
        }
      } catch {
        // fallback to status text
      }
      throw new Error(detail);
    }
    return (await res.json()) as T;
  }

  getStatus(): Promise<StatusSnapshot> {
    return this.request<StatusSnapshot>("/v1/status");
  }

  getVoices(): Promise<VoicesPayload> {
    return this.request<VoicesPayload>("/v1/voices");
  }

  getModels(): Promise<{ model_dir: string; models: ModelInfo[] }> {
    return this.request("/v1/models");
  }

  getQueue(): Promise<QueuePayload> {
    return this.request<QueuePayload>("/v1/queue");
  }

  getAdapters(): Promise<{ adapters: AdapterRecord[] }> {
    return this.request("/v1/adapters");
  }

  getAudioDevices(): Promise<{ active: string; devices: AudioDeviceInfo[] }> {
    return this.request("/v1/audio/devices");
  }

  speak(text: string, voiceProfileId?: string, priority: "normal" | "high" = "normal") {
    return this.request("/v1/speak", {
      method: "POST",
      body: JSON.stringify({
        schema_version: "1.0",
        source_id: "phone-desktop",
        event_type: "speech.test",
        priority,
        text,
        voice_profile_id: voiceProfileId ?? null,
        playback_mode: "manual",
      }),
    });
  }

  control(action: "pause" | "resume" | "stop" | "skip"): Promise<StatusSnapshot> {
    return this.request<StatusSnapshot>(`/v1/playback/${action}`, { method: "POST" });
  }

  stopAndClear(): Promise<{ cleared: number; status: StatusSnapshot }> {
    return this.request("/v1/playback/stop-and-clear", { method: "POST" });
  }

  setMode(
    listening_mode: ListeningMode,
    options?: { automatic_reading?: boolean; focused_session_id?: string | null },
  ): Promise<StatusSnapshot> {
    return this.request<StatusSnapshot>("/v1/mode", {
      method: "POST",
      body: JSON.stringify({ listening_mode, ...(options ?? {}) }),
    });
  }

  getSessions(): Promise<SessionsPayload> {
    return this.request<SessionsPayload>("/v1/sessions");
  }

  subscribeSession(sessionId: string): Promise<StatusSnapshot> {
    return this.request<StatusSnapshot>(`/v1/sessions/${encodeURIComponent(sessionId)}/subscribe`, {
      method: "POST",
    });
  }

  unsubscribeSession(sessionId: string): Promise<StatusSnapshot> {
    return this.request<StatusSnapshot>(`/v1/sessions/${encodeURIComponent(sessionId)}/unsubscribe`, {
      method: "POST",
    });
  }

  focusSession(sessionId: string): Promise<StatusSnapshot> {
    return this.request<StatusSnapshot>(`/v1/sessions/${encodeURIComponent(sessionId)}/focus`, {
      method: "POST",
    });
  }

  muteSession(sessionId: string, muted = true): Promise<StatusSnapshot> {
    return this.request<StatusSnapshot>(
      `/v1/sessions/${encodeURIComponent(sessionId)}/mute?muted=${muted ? "true" : "false"}`,
      { method: "POST" },
    );
  }

  muteSource(sourceId: string, muted = true): Promise<StatusSnapshot> {
    return this.request<StatusSnapshot>(
      `/v1/sources/${encodeURIComponent(sourceId)}/mute?muted=${muted ? "true" : "false"}`,
      { method: "POST" },
    );
  }

  shutdownRuntime(): Promise<{ shutting_down: boolean }> {
    return this.request("/v1/runtime/shutdown", { method: "POST" });
  }

  updateSettings(patch: {
    muted?: boolean;
    volume?: number;
    speed?: number;
    voice_profile_id?: string;
    output_device?: string;
    automatic_reading?: boolean;
    listening_mode?: ListeningMode;
  }): Promise<StatusSnapshot> {
    return this.request<StatusSnapshot>("/v1/playback/settings", {
      method: "POST",
      body: JSON.stringify(patch),
    });
  }

  clearQueue(): Promise<{ cleared: number }> {
    return this.request("/v1/queue", { method: "DELETE" });
  }

  connectEvents(onStatus: (status: StatusSnapshot) => void): WebSocket | null {
    if (!this.config.token) return null;
    try {
      const wsBase = this.config.endpoint.replace(/^http/, "ws");
      const ws = new WebSocket(`${wsBase}/v1/events?token=${encodeURIComponent(this.config.token)}`);
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data) as { status?: StatusSnapshot };
          if (msg.status) onStatus(msg.status);
        } catch {
          // ignore malformed frames
        }
      };
      return ws;
    } catch {
      return null;
    }
  }
}
