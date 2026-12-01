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
export const LISTENING_MODES = [
  "manual",
  "focused",
  "subscribed",
  "notifications",
  "broadcast",
] as const;
export const AUDIENCES = ["human_operator", "agent_to_agent", "internal", "unknown"] as const;
export const INTERRUPT_POLICIES = [
  "none",
  "pause_current",
  "stop_current",
  "clear_queue",
] as const;

export const PLAYBACK_STATES = [
  "disabled",
  "idle",
  "queued",
  "synthesizing",
  "speaking",
  "paused",
  "paused_by_hex",
  "stopping",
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

export const DELIVERY_POLICIES = [
  "desktop_only",
  "mobile_only",
  "preferred_device",
  "all_authorized",
  "critical_only",
  "do_not_disturb",
] as const;

export const DEVICE_PLATFORMS = [
  "windows",
  "macos",
  "linux",
  "web",
  "android",
  "ios",
] as const;

export const DEVICE_FORM_FACTORS = ["desktop", "mobile", "browser"] as const;
export const OPERATING_MODES = ["standalone", "desktop_companion", "ecosystem"] as const;
export const PUSH_PROVIDERS = ["none", "apns", "fcm"] as const;

export const RoutingDirectiveSchema = z
  .object({
    delivery_policy: z.enum(DELIVERY_POLICIES).default("preferred_device"),
    target_device_id: z.string().max(64).nullable().optional(),
    origin_device_id: z.string().max(64).nullable().optional(),
    dedup_key: z.string().max(128).nullable().optional(),
  })
  .strict();

export const DeviceCapabilitiesSchema = z
  .object({
    local_tts: z.boolean().default(true),
    kokoro_onnx: z.boolean().default(false),
    sherpa_onnx: z.boolean().default(false),
    os_tts_fallback: z.boolean().default(true),
    background_audio: z.boolean().default(false),
    bluetooth_audio: z.boolean().default(true),
    lock_screen_controls: z.boolean().default(false),
    push_notifications: z.boolean().default(false),
    speech_to_text: z.boolean().default(false),
  })
  .strict();

export const DeviceRegistrationSchema = z
  .object({
    schema_version: z.literal(SCHEMA_VERSION),
    device_id: z
      .string()
      .min(2)
      .max(64)
      .regex(/^[a-z0-9._-]+$/),
    display_name: z.string().min(1).max(80),
    platform: z.enum(DEVICE_PLATFORMS),
    form_factor: z.enum(DEVICE_FORM_FACTORS),
    operating_mode: z.enum(OPERATING_MODES).default("desktop_companion"),
    preferred: z.boolean().default(false),
    do_not_disturb: z.boolean().default(false),
    online: z.boolean().default(true),
    push_provider: z.enum(PUSH_PROVIDERS).default("none"),
    capabilities: DeviceCapabilitiesSchema.default({}),
  })
  .strict();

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
    runtime_id: z.string().max(64).nullable().optional(),
    session_id: z.string().max(128).nullable().optional(),
    repository_id: z.string().max(128).nullable().optional(),
    work_item_id: z.string().max(128).nullable().optional(),
    event_type: z.enum(EVENT_TYPES),
    audience: z.enum(AUDIENCES).default("unknown"),
    classification: z.string().max(32).default("internal"),
    origin: z.string().max(128).nullable().optional(),
    dedup_key: z.string().max(128).nullable().optional(),
    correlation_id: z.string().max(128).nullable().optional(),
    priority: z.enum(PRIORITIES).default("normal"),
    text: z.string().min(1).max(8000),
    voice_profile_id: z.string().max(64).nullable().optional(),
    reading_mode: z.enum(READING_MODES).nullable().optional(),
    playback_mode: z.enum(PLAYBACK_MODES).default("manual"),
    interrupt_policy: z.enum(INTERRUPT_POLICIES).default("none"),
    created_at: z.string().datetime().nullable().optional(),
    expires_at: z.string().datetime().nullable().optional(),
    routing: RoutingDirectiveSchema.nullable().optional(),
    metadata: z.record(z.string(), z.unknown()).default({}),
  })
  .strict();

export type SpeechEvent = z.infer<typeof SpeechEventSchema>;
export type RoutingDirective = z.infer<typeof RoutingDirectiveSchema>;
export type DeviceRegistration = z.infer<typeof DeviceRegistrationSchema>;
export type DeliveryPolicy = (typeof DELIVERY_POLICIES)[number];
export type DevicePlatform = (typeof DEVICE_PLATFORMS)[number];
export type DeviceFormFactor = (typeof DEVICE_FORM_FACTORS)[number];
export type EventType = (typeof EVENT_TYPES)[number];
export type Priority = (typeof PRIORITIES)[number];
export type ReadingMode = (typeof READING_MODES)[number];
export type ListeningMode = (typeof LISTENING_MODES)[number];
export type Audience = (typeof AUDIENCES)[number];
export type PlaybackState = (typeof PLAYBACK_STATES)[number];
export type OverlayState = (typeof OVERLAY_STATES)[number];

export interface SessionRecord {
  session_id: string;
  source_id: string;
  agent_id: string | null;
  runtime_id: string | null;
  repository_id: string | null;
  subscribed: boolean;
  focused: boolean;
  muted: boolean;
  last_seen_at: string;
  events_seen: number;
  events_admitted: number;
  events_suppressed: number;
  last_suppression_reason: string | null;
  agentops_linked: boolean;
}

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
  session_id?: string | null;
  event_type: EventType;
  audience?: Audience;
  classification?: string;
  priority: Priority;
  voice_profile_id: string;
  created_at: string;
  char_count: number;
  chunk_count: number;
  estimated_duration_s?: number;
  admission_reason?: string;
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
  listening_mode?: ListeningMode;
  focused_session_id?: string | null;
  subscribed_sessions?: string[];
  muted_sessions?: string[];
  muted_sources?: string[];
  muted_agents?: string[];
  queue_depth: number;
  active_event: QueueItemSummary | null;
  diagnostics: {
    last_synth_ms: number | null;
    last_cancel_ms: number | null;
    events_spoken: number;
    events_dropped: number;
    events_deduplicated: number;
    events_suppressed?: number;
    events_failed: number;
    rss_mb: number | null;
    private_mb?: number | null;
    handle_count?: number | null;
    thread_count?: number | null;
    queued_text_bytes?: number;
    queued_estimated_duration_s?: number;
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

export function validateDeviceRegistration(input: unknown) {
  return DeviceRegistrationSchema.safeParse(input);
}
