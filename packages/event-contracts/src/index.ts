import { z } from "zod";

export const SCHEMA_VERSION = "1.0" as const;

export const EVENT_TYPES = [
  "assistant.response",
  "assistant.question",
  "assistant.partial_response",
  "agent.approval_required",
  "agent.task_started",
  "agent.task_completed",
  "agent.task_failed",
  "agent.status_update",
  "system.alert",
  "document.read",
  "notification.read",
  "user.selected_text",
  "speech.test",
] as const;

export const PRIORITIES = ["critical", "high", "normal", "low", "deferred"] as const;
export const READING_MODES = ["verbatim", "conversational", "notifications"] as const;
export const PLAYBACK_MODES = ["manual", "automatic"] as const;
export const INTERRUPT_POLICIES = [
  "none",
  "pause_current",
  "stop_current",
  "clear_queue",
] as const;

export const PLAYBACK_STATES = [
  "idle",
  "synthesizing",
  "speaking",
  "paused",
  "paused_by_hex",
  "muted",
  "error",
] as const;

export const OVERLAY_STATES = [
  "hidden",
  "idle",
  "capturing",
  "processing",
  "speaking",
  "paused",
  "queued",
  "muted",
  "error",
  "approval_required",
  "model_loading",
  "hex_recording",
] as const;

export const SpeechEventSchema = z
  .object({
    schema_version: z.literal(SCHEMA_VERSION),
    event_id: z.string().min(1).max(128).optional(),
    source_id: z
      .string()
      .min(1)
      .max(64)
      .regex(/^[a-z0-9._-]+$/),
    agent_id: z.string().max(64).nullable().optional(),
    session_id: z.string().max(128).nullable().optional(),
    event_type: z.enum(EVENT_TYPES),
    priority: z.enum(PRIORITIES).default("normal"),
    text: z.string().min(1).max(8000),
    voice_profile_id: z.string().max(64).nullable().optional(),
    reading_mode: z.enum(READING_MODES).nullable().optional(),
    playback_mode: z.enum(PLAYBACK_MODES).default("manual"),
    interrupt_policy: z.enum(INTERRUPT_POLICIES).default("none"),
    created_at: z.string().datetime().nullable().optional(),
    expires_at: z.string().datetime().nullable().optional(),
    metadata: z.record(z.string(), z.unknown()).default({}),
  })
  .strict();

export type SpeechEvent = z.infer<typeof SpeechEventSchema>;
export type EventType = (typeof EVENT_TYPES)[number];
export type Priority = (typeof PRIORITIES)[number];
export type ReadingMode = (typeof READING_MODES)[number];
export type PlaybackState = (typeof PLAYBACK_STATES)[number];
export type OverlayState = (typeof OVERLAY_STATES)[number];

export interface VoiceProfile {
  id: string;
  display_name: string;
  engine: string;
  voice: string;
  language: string;
  speed: number;
  volume: number;
  announce_source: boolean;
  output_device_id: string | null;
}

export interface QueueItemSummary {
  event_id: string;
  source_id: string;
  agent_id: string | null;
  event_type: EventType;
  priority: Priority;
  voice_profile_id: string;
  created_at: string;
  char_count: number;
  chunk_count: number;
  text_preview: string | null;
}

export interface StatusSnapshot {
  version: string;
  playback_state: PlaybackState;
  overlay_state: OverlayState;
  engine_ready: boolean;
  engine_name: string;
  model_id: string;
  model_verified: boolean;
  active_voice_profile: string;
  output_device: string;
  muted: boolean;
  volume: number;
  speed: number;
  automatic_reading: boolean;
  queue_depth: number;
  active_event: QueueItemSummary | null;
  diagnostics: {
    last_synth_ms: number | null;
    last_cancel_ms: number | null;
    events_spoken: number;
    events_dropped: number;
    events_deduplicated: number;
    events_failed: number;
    rss_mb: number | null;
  };
}

export interface AdapterRecord {
  id: string;
  name: string;
  kind: string;
  status: "connected" | "available" | "planned" | "disconnected";
  automatic_reading: boolean;
  capabilities: {
    manual_capture: boolean;
    automatic_capture: boolean;
    streaming: boolean;
    completion_detection: boolean;
    approval_notifications: boolean;
  };
}

export function validateSpeechEvent(input: unknown) {
  return SpeechEventSchema.safeParse(input);
}
