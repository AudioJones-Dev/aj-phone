import type {
  AdapterRecord,
  ListeningMode,
  StatusSnapshot,
} from "@ajdigital/phone-event-contracts";
import {
  Activity,
  AppWindow,
  Cpu,
  Headphones,
  Info,
  Keyboard,
  Layers,
  ListMusic,
  Mic,
  Moon,
  Pause,
  Play,
  Radio,
  Shield,
  SkipForward,
  Sliders,
  Square,
  Sun,
  Terminal,
  Users,
  Volume2,
  VolumeX,
  Wrench,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import {
  type AudioDeviceInfo,
  type ModelInfo,
  PhoneGatewayClient,
  type QueuePayload,
  type SessionsPayload,
  type VoicesPayload,
} from "./api";
import { FloatingOverlay } from "./components/FloatingOverlay";

type ScreenId =
  | "overview"
  | "modes"
  | "sessions"
  | "applications"
  | "voices"
  | "models"
  | "queue"
  | "audio"
  | "shortcuts"
  | "rules"
  | "hex"
  | "api"
  | "mcp"
  | "diagnostics"
  | "privacy"
  | "settings"
  | "about";

const LISTENING_MODE_META: {
  id: ListeningMode;
  label: string;
  desc: string;
  caution?: string;
}[] = [
  {
    id: "manual",
    label: "Manual (Default — Silence by Default)",
    desc: "Speaks only explicitly requested text (Speak button, CLI, Ctrl+Alt+R). All automatic agent hooks are suppressed.",
  },
  {
    id: "focused",
    label: "Focused (Single Session)",
    desc: "Speaks completed responses exclusively from one operator-selected session.",
  },
  {
    id: "subscribed",
    label: "Subscribed (Selected Sessions)",
    desc: "Speaks responses only from sessions explicitly subscribed in the Sessions tab.",
  },
  {
    id: "notifications",
    label: "Notifications Only",
    desc: "Speaks only high-priority approvals, task failures, and critical system alerts.",
  },
  {
    id: "broadcast",
    label: "Broadcast (Human-Operator Only)",
    desc: "Speaks eligible human_operator events across sessions. Agent-to-agent, internal, and unknown-audience traffic remain suppressed.",
    caution: "Explicit opt-in only. Never enabled automatically at startup.",
  },
];

const NAV_GROUPS: { heading: string; items: { id: ScreenId; label: string; icon: typeof Activity }[] }[] = [
  {
    heading: "CONTROL",
    items: [
      { id: "overview", label: "Overview", icon: Activity },
      { id: "modes", label: "Listening Modes", icon: Radio },
      { id: "sessions", label: "Sessions", icon: Users },
      { id: "queue", label: "Speech Queue", icon: ListMusic },
      { id: "applications", label: "Integrations", icon: AppWindow },
    ],
  },
  {
    heading: "AUDIO & VOICE",
    items: [
      { id: "voices", label: "Voices", icon: Volume2 },
      { id: "audio", label: "Audio", icon: Headphones },
      { id: "models", label: "Models", icon: Cpu },
      { id: "shortcuts", label: "Shortcuts", icon: Keyboard },
      { id: "rules", label: "Reading Rules", icon: Sliders },
      { id: "hex", label: "Hex Integration", icon: Mic },
    ],
  },
  {
    heading: "SYSTEM",
    items: [
      { id: "diagnostics", label: "Diagnostics", icon: Wrench },
      { id: "settings", label: "Settings", icon: Sliders },
      { id: "api", label: "API & SDK", icon: Terminal },
      { id: "mcp", label: "MCP", icon: Layers },
      { id: "privacy", label: "Privacy", icon: Shield },
      { id: "about", label: "About", icon: Info },
    ],
  },
];

const DEFAULT_SHORTCUTS = [
  { chord: "Ctrl + Alt + R", action: "Read selected text" },
  { chord: "Ctrl + Alt + P", action: "Pause or resume" },
  { chord: "Ctrl + Alt + S", action: "Stop speech immediately" },
  { chord: "Ctrl + Alt + N", action: "Skip to next message" },
  { chord: "Ctrl + Alt + M", action: "Mute or unmute" },
];

export interface AppProps {
  initialEndpoint?: string;
  initialToken?: string;
}

interface TauriGlobal {
  core?: {
    invoke: <T>(cmd: string, args?: Record<string, unknown>) => Promise<T>;
  };
}

function getTauriInvoke() {
  const win = window as unknown as { __TAURI__?: TauriGlobal };
  return win.__TAURI__?.core?.invoke ?? null;
}

export function App({
  initialEndpoint = "http://127.0.0.1:7865",
  initialToken = "",
}: AppProps) {
  const isOverlayOnly = useMemo(
    () => new URLSearchParams(window.location.search).get("view") === "overlay",
    [],
  );
  const [screen, setScreen] = useState<ScreenId>("overview");
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const [endpoint, setEndpoint] = useState(
    () => localStorage.getItem("phone_endpoint") ?? initialEndpoint,
  );
  const [token, setToken] = useState(
    () => localStorage.getItem("phone_token") ?? initialToken,
  );
  const [testText, setTestText] = useState(
    "PHŌNĒ local speech infrastructure is operational.",
  );

  useEffect(() => {
    const invoke = getTauriInvoke();
    if (!invoke) return;
    void invoke<{ endpoint: string; token: string }>("get_gateway_bootstrap")
      .then((boot) => {
        if (boot.endpoint) setEndpoint(boot.endpoint);
        if (boot.token) setToken(boot.token);
      })
      .catch(() => {
        // standalone web mode or pairing file not yet generated
      });
  }, []);

  const [status, setStatus] = useState<StatusSnapshot | null>(null);
  const [voices, setVoices] = useState<VoicesPayload | null>(null);
  const [models, setModels] = useState<{ model_dir: string; models: ModelInfo[] } | null>(null);
  const [queue, setQueue] = useState<QueuePayload | null>(null);
  const [sessions, setSessions] = useState<SessionsPayload | null>(null);
  const [adapters, setAdapters] = useState<AdapterRecord[]>([]);
  const [devices, setDevices] = useState<{ active: string; devices: AudioDeviceInfo[] } | null>(
    null,
  );
  const [error, setError] = useState<string | null>(null);

  const client = useMemo(
    () => new PhoneGatewayClient({ endpoint, token }),
    [endpoint, token],
  );

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
  }, [theme]);

  async function refreshAll() {
    if (!token) {
      setError("Enter your local pairing token in Settings (run 'ajphone token').");
      return;
    }
    try {
      setError(null);
      const [st, v, m, q, ad, dev, ses] = await Promise.all([
        client.getStatus(),
        client.getVoices(),
        client.getModels(),
        client.getQueue(),
        client.getAdapters(),
        client.getAudioDevices(),
        client.getSessions().catch(() => null),
      ]);
      setStatus(st);
      setVoices(v);
      setModels(m);
      setQueue(q);
      setAdapters(ad.adapters);
      setDevices(dev);
      if (ses) setSessions(ses);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to reach PHŌNĒ gateway");
    }
  }

  useEffect(() => {
    void refreshAll();
    const ws = client.connectEvents((nextStatus) => {
      setStatus(nextStatus);
    });
    return () => {
      ws?.close();
    };
  }, [client]);

  function saveConnection(nextEndpoint: string, nextToken: string) {
    localStorage.setItem("phone_endpoint", nextEndpoint);
    localStorage.setItem("phone_token", nextToken);
    setEndpoint(nextEndpoint);
    setToken(nextToken);
  }

  async function handleSpeakTest() {
    try {
      setError(null);
      await client.speak(testText, status?.active_voice_profile);
      await refreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to enqueue test speech");
    }
  }

  async function handleControl(action: "pause" | "resume" | "stop" | "skip") {
    try {
      const next = await client.control(action);
      setStatus(next);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Control command failed");
    }
  }

  async function handleToggleMute() {
    if (!status) return;
    const next = await client.updateSettings({ muted: !status.muted });
    setStatus(next);
  }

  async function handleStopAndClear() {
    try {
      const res = await client.stopAndClear();
      setStatus(res.status);
      await refreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Stop and clear failed");
    }
  }

  async function handleSetMode(mode: ListeningMode) {
    try {
      const next = await client.setMode(mode);
      setStatus(next);
      await refreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Mode update failed");
    }
  }

  async function handleToggleAuto() {
    if (!status) return;
    try {
      const next = await client.updateSettings({ automatic_reading: !status.automatic_reading });
      setStatus(next);
      await refreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to toggle automatic playback");
    }
  }

  if (isOverlayOnly) {
    return (
      <div
        style={{
          background: "transparent",
          padding: 4,
          display: "flex",
          justifyContent: "center",
          alignItems: "center",
          height: "100vh",
        }}
      >
        <FloatingOverlay
          state={status?.overlay_state ?? "idle"}
          sourceLabel={status?.active_event?.source_id ?? "PHŌNĒ"}
          queueDepth={status?.queue_depth ?? 0}
          onPauseToggle={() =>
            void handleControl(status?.playback_state === "paused" ? "resume" : "pause")
          }
          onSkip={() => void handleControl("skip")}
          onStop={() => void handleControl("stop")}
        />
      </div>
    );
  }

  return (
    <div
      className="phone-shell"
      data-phone-screen={screen}
      data-phone-ready={String(Boolean(status?.engine_ready))}
      data-phone-state={status?.playback_state ?? "disconnected"}
    >
      <nav className="phone-sidebar" aria-label="PHŌNĒ navigation">
        <div className="phone-brand">
          <span className="phone-brand-title">PHŌNĒ</span>
          <span className="phone-brand-tag">v0.1.0</span>
        </div>

        {NAV_GROUPS.map((group) => (
          <div className="phone-nav-group" key={group.heading}>
            <div className="phone-nav-heading">{group.heading}</div>
            {group.items.map((item) => {
              const Icon = item.icon;
              return (
                <button
                  key={item.id}
                  type="button"
                  className="phone-nav-item"
                  aria-current={screen === item.id ? "page" : undefined}
                  onClick={() => setScreen(item.id)}
                >
                  <Icon size={15} />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </div>
        ))}
      </nav>

      <main className="phone-main">
        <section className="phone-panel">
          <header className="phone-header">
            <div>
              <h1 className="phone-title">
                {NAV_GROUPS.flatMap((g) => g.items).find((i) => i.id === screen)?.label}
              </h1>
              <p className="phone-subtitle">
                Local-first speech infrastructure ·{" "}
                <span className="phone-mono">{endpoint}</span> ·{" "}
                <span className="phone-mono" data-phone-role="mode-indicator">
                  MODE: {(status?.listening_mode ?? "manual").toUpperCase()}
                </span>
              </p>
            </div>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
              <button
                type="button"
                className={`phone-btn ${status?.muted ? "phone-btn-muted-active" : ""}`}
                onClick={() => void handleToggleMute()}
                aria-pressed={Boolean(status?.muted)}
                data-phone-role="master-mute"
              >
                {status?.muted ? <VolumeX size={14} /> : <Volume2 size={14} />}
                <span>{status?.muted ? "MASTER MUTED" : "Master Mute"}</span>
              </button>
              <button
                type="button"
                className="phone-btn phone-btn-danger"
                onClick={() => void handleStopAndClear()}
                data-phone-role="stop-and-clear"
              >
                <Square size={12} />
                <span>Stop &amp; Clear ({status?.queue_depth ?? 0})</span>
              </button>
              <button
                type="button"
                className={`phone-btn ${status?.automatic_reading ? "phone-btn-auto-on" : ""}`}
                onClick={() => void handleToggleAuto()}
                aria-pressed={Boolean(status?.automatic_reading)}
                data-phone-role="auto-toggle"
              >
                <span>Auto: {status?.automatic_reading ? "ON" : "OFF"}</span>
              </button>
              <button
                type="button"
                className="phone-btn"
                onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
                aria-label="Toggle color theme"
              >
                {theme === "dark" ? <Sun size={14} /> : <Moon size={14} />}
              </button>
              <button type="button" className="phone-btn" onClick={() => void refreshAll()}>
                Refresh
              </button>
            </div>
          </header>

          {error && (
            <div className="phone-banner-error" role="alert">
              {error}
            </div>
          )}

          {screen === "overview" && (
            <>
              <div className="phone-grid-3">
                <div className="phone-card">
                  <div className="phone-stat-label">Speech Engine</div>
                  <div className="phone-stat-value">
                    <span
                      className="phone-dot"
                      data-tone={status?.engine_ready ? "success" : "warning"}
                    />
                    <span>{status?.engine_ready ? "Operational" : "Offline"}</span>
                  </div>
                  <div className="phone-mono" style={{ color: "var(--phone-text-secondary)" }}>
                    {status ? `${status.engine_name} · ${status.model_id}` : "Not connected"}
                  </div>
                </div>

                <div className="phone-card">
                  <div className="phone-stat-label">Voice &amp; Output</div>
                  <div className="phone-stat-value">
                    {status?.active_voice_profile ?? "default"}
                  </div>
                  <div className="phone-subtitle">{status?.output_device ?? "System Default"}</div>
                </div>

                <div className="phone-card">
                  <div className="phone-stat-label">Playback &amp; Queue</div>
                  <div className="phone-stat-value">
                    {status?.playback_state ?? "disconnected"} · {status?.queue_depth ?? 0} queued
                  </div>
                  <div className="phone-mono" style={{ color: "var(--phone-text-secondary)" }}>
                    Last synth: {status?.diagnostics.last_synth_ms ?? "—"} ms
                  </div>
                </div>
              </div>

              <div className="phone-card" data-phone-role="currently-speaking">
                <div className="phone-stat-label">Currently Speaking &amp; Admission Source</div>
                {status?.active_event ? (
                  <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                    <div className="phone-row" style={{ borderBottom: "none", padding: 0 }}>
                      <div>
                        <div style={{ fontWeight: 600 }}>
                          {status.active_event.source_id}
                          {status.active_event.agent_id ? ` · ${status.active_event.agent_id}` : ""}
                        </div>
                        <div className="phone-mono" style={{ color: "var(--phone-text-secondary)" }}>
                          session: {status.active_event.session_id ?? "none"} · voice:{" "}
                          {status.active_event.voice_profile_id} · class:{" "}
                          {status.active_event.classification ?? "internal"} · est:{" "}
                          {status.active_event.estimated_duration_s ?? 0}s · reason:{" "}
                          {status.active_event.admission_reason ?? "manual"}
                        </div>
                      </div>
                      <div style={{ display: "flex", gap: 6 }}>
                        <button
                          type="button"
                          className="phone-btn"
                          onClick={() =>
                            void handleControl(status.playback_state === "paused" ? "resume" : "pause")
                          }
                        >
                          <Pause size={13} />
                          <span>{status.playback_state === "paused" ? "Resume" : "Pause"}</span>
                        </button>
                        <button
                          type="button"
                          className="phone-btn"
                          onClick={() => void handleControl("skip")}
                        >
                          <SkipForward size={13} />
                          <span>Skip</span>
                        </button>
                        <button
                          type="button"
                          className="phone-btn phone-btn-danger"
                          onClick={() => void handleControl("stop")}
                        >
                          <Square size={12} />
                          <span>Stop</span>
                        </button>
                        <button
                          type="button"
                          className="phone-btn"
                          onClick={() =>
                            void client
                              .muteSource(status.active_event!.source_id, true)
                              .then(setStatus)
                          }
                        >
                          <VolumeX size={13} />
                          <span>Mute Source</span>
                        </button>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="phone-subtitle">
                    Silent · Mode: <strong>{(status?.listening_mode ?? "manual").toUpperCase()}</strong>{" "}
                    · Suppressed events: {status?.diagnostics.events_suppressed ?? 0} ·{" "}
                    {status?.muted
                      ? "MASTER MUTE ACTIVE (no backlog accumulating)"
                      : "Silence by default until explicit playback or subscribed session."}
                  </div>
                )}
              </div>

              <div className="phone-card">
                <div className="phone-stat-label">Quick Local Speech Test (Offline Kokoro-82M)</div>
                <div style={{ display: "flex", gap: 8 }}>
                  <input
                    className="phone-input phone-input-full"
                    value={testText}
                    onChange={(e) => setTestText(e.target.value)}
                    aria-label="Test speech text"
                  />
                  <button
                    type="button"
                    className="phone-btn phone-btn-primary"
                    onClick={() => void handleSpeakTest()}
                  >
                    <Play size={13} />
                    <span>Speak</span>
                  </button>
                  <button
                    type="button"
                    className="phone-btn phone-btn-danger"
                    onClick={() => void handleControl("stop")}
                  >
                    <Square size={12} />
                    <span>Stop</span>
                  </button>
                  <button
                    type="button"
                    className="phone-btn"
                    onClick={() => void handleToggleMute()}
                  >
                    {status?.muted ? <VolumeX size={14} /> : <Volume2 size={14} />}
                    <span>{status?.muted ? "Unmute" : "Mute"}</span>
                  </button>
                </div>
              </div>
            </>
          )}

          {screen === "modes" && (
            <div className="phone-card">
              <div className="phone-stat-label">
                Operator Listening Mode (Always Starts in Manual Mode)
              </div>
              {LISTENING_MODE_META.map((m) => {
                const active = (status?.listening_mode ?? "manual") === m.id;
                return (
                  <div className="phone-row" key={m.id}>
                    <div>
                      <div style={{ fontWeight: 600 }}>
                        {m.label}{" "}
                        {active && (
                          <span className="phone-mono" style={{ color: "var(--phone-accent)" }}>
                            [ACTIVE]
                          </span>
                        )}
                      </div>
                      <div className="phone-subtitle">{m.desc}</div>
                      {m.caution && (
                        <div className="phone-mono" style={{ color: "var(--phone-warning)" }}>
                          {m.caution}
                        </div>
                      )}
                    </div>
                    <button
                      type="button"
                      className={`phone-btn ${active ? "phone-btn-primary" : ""}`}
                      onClick={() => void handleSetMode(m.id)}
                    >
                      {active ? "Active" : "Select"}
                    </button>
                  </div>
                );
              })}
            </div>
          )}

          {screen === "sessions" && (
            <div className="phone-card">
              <div className="phone-stat-label">
                Discovered Agent Sessions (Explicit Opt-In Subscription Required)
              </div>
              {!sessions || sessions.sessions.length === 0 ? (
                <div className="phone-subtitle" style={{ padding: "8px 0" }}>
                  No agent sessions observed yet. Incoming hooks from Codex or Claude Code appear
                  here safely suppressed until you click Focus or Subscribe.
                </div>
              ) : (
                sessions.sessions.map((ses) => (
                  <div className="phone-row" key={ses.session_id}>
                    <div>
                      <div style={{ fontWeight: 600 }}>
                        <span className="phone-mono">{ses.session_id}</span> · {ses.source_id}
                        {ses.focused && (
                          <span className="phone-mono" style={{ color: "var(--phone-accent)" }}>
                            {" "}
                            [FOCUSED]
                          </span>
                        )}
                        {ses.subscribed && !ses.focused && (
                          <span className="phone-mono" style={{ color: "var(--phone-success)" }}>
                            {" "}
                            [SUBSCRIBED]
                          </span>
                        )}
                        {ses.muted && (
                          <span className="phone-mono" style={{ color: "var(--phone-error)" }}>
                            {" "}
                            [MUTED]
                          </span>
                        )}
                      </div>
                      <div className="phone-mono" style={{ color: "var(--phone-text-secondary)" }}>
                        seen:{ses.events_seen} · admitted:{ses.events_admitted} · suppressed:
                        {ses.events_suppressed}
                        {ses.last_suppression_reason ? ` (${ses.last_suppression_reason})` : ""}
                        {ses.agentops_linked ? " · AgentOps linked" : ""}
                      </div>
                    </div>
                    <div style={{ display: "flex", gap: 6 }}>
                      <button
                        type="button"
                        className="phone-btn phone-btn-primary"
                        onClick={() => void client.focusSession(ses.session_id).then(refreshAll)}
                      >
                        Focus
                      </button>
                      <button
                        type="button"
                        className="phone-btn"
                        onClick={() =>
                          void (ses.subscribed
                            ? client.unsubscribeSession(ses.session_id)
                            : client.subscribeSession(ses.session_id)
                          ).then(refreshAll)
                        }
                      >
                        {ses.subscribed ? "Unsubscribe" : "Subscribe"}
                      </button>
                      <button
                        type="button"
                        className="phone-btn phone-btn-danger"
                        onClick={() =>
                          void client.muteSession(ses.session_id, !ses.muted).then(refreshAll)
                        }
                      >
                        {ses.muted ? "Unmute" : "Mute"}
                      </button>
                    </div>
                  </div>
                ))
              )}
              {sessions && sessions.agentops_active_sessions.length > 0 && (
                <div style={{ marginTop: 12 }}>
                  <div className="phone-stat-label">AgentOps Active Sessions (Read-Only)</div>
                  {sessions.agentops_active_sessions.map((a) => (
                    <div className="phone-row" key={a.session_id}>
                      <div>
                        <div className="phone-mono">{a.session_id}</div>
                        <div className="phone-subtitle">
                          {a.title} ({a.harness})
                        </div>
                      </div>
                      <button
                        type="button"
                        className="phone-btn"
                        onClick={() => void client.focusSession(a.session_id).then(refreshAll)}
                      >
                        Focus in PHŌNĒ
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {screen === "applications" && (
            <div className="phone-card">
              {adapters.map((adapter) => (
                <div className="phone-row" key={adapter.id}>
                  <div>
                    <div style={{ fontWeight: 500 }}>{adapter.name}</div>
                    <div className="phone-subtitle">
                      {adapter.kind} · manual:{String(adapter.capabilities.manual_capture)} ·
                      auto:{String(adapter.capabilities.automatic_capture)}
                    </div>
                  </div>
                  <span className="phone-mono">{adapter.status}</span>
                </div>
              ))}
            </div>
          )}

          {screen === "voices" && (
            <div className="phone-card">
              <div className="phone-stat-label">
                Agent Voice Profiles ({voices?.voices.length ?? 0} Kokoro voices installed)
              </div>
              {voices?.profiles.map((profile) => (
                <div className="phone-row" key={profile.id}>
                  <div>
                    <div style={{ fontWeight: 500 }}>{profile.display_name}</div>
                    <div className="phone-mono" style={{ color: "var(--phone-text-secondary)" }}>
                      {profile.voice} · {profile.language} · {profile.speed}x
                    </div>
                  </div>
                  <div style={{ display: "flex", gap: 8 }}>
                    <button
                      type="button"
                      className="phone-btn"
                      onClick={() =>
                        void client.speak(
                          `Voice preview for ${profile.display_name}.`,
                          profile.id,
                        )
                      }
                    >
                      Preview
                    </button>
                    <button
                      type="button"
                      className={
                        status?.active_voice_profile === profile.id
                          ? "phone-btn phone-btn-primary"
                          : "phone-btn"
                      }
                      onClick={() =>
                        void client
                          .updateSettings({ voice_profile_id: profile.id })
                          .then(setStatus)
                      }
                    >
                      {status?.active_voice_profile === profile.id ? "Active" : "Use"}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}

          {screen === "models" && (
            <div className="phone-card">
              <div className="phone-mono" style={{ color: "var(--phone-text-secondary)" }}>
                Storage: {models?.model_dir ?? "%LOCALAPPDATA%\\aj-phone\\models"}
              </div>
              {models?.models.map((m) => (
                <div className="phone-row" key={m.id}>
                  <div>
                    <div style={{ fontWeight: 500 }}>{m.display_name}</div>
                    <div className="phone-subtitle">
                      {m.license} · {m.runtime} · {m.size_mb} MB · {m.status}
                    </div>
                  </div>
                  <span className="phone-mono">{m.verified ? "SHA-256 OK" : m.status}</span>
                </div>
              ))}
            </div>
          )}

          {screen === "queue" && (
            <div className="phone-card">
              <div className="phone-header">
                <span className="phone-stat-label">
                  Pending items ({queue?.count ?? 0}) · Private previews disabled by default
                </span>
                <button
                  type="button"
                  className="phone-btn phone-btn-danger"
                  onClick={() => void client.clearQueue().then(() => refreshAll())}
                >
                  Clear queue
                </button>
              </div>
              {queue?.pending.length === 0 && (
                <div className="phone-subtitle">Queue is empty.</div>
              )}
              {queue?.pending.map((item) => (
                <div className="phone-row" key={item.event_id}>
                  <div>
                    <div className="phone-mono">
                      {item.source_id} · {item.event_type} · {item.priority}
                    </div>
                    <div className="phone-subtitle">
                      {item.text_preview ?? `${item.char_count} chars (${item.chunk_count} chunks)`}
                    </div>
                  </div>
                  <span className="phone-mono">{item.voice_profile_id}</span>
                </div>
              ))}
            </div>
          )}

          {screen === "audio" && (
            <div className="phone-card">
              <div className="phone-stat-label">Audio Output Device</div>
              <select
                className="phone-select"
                value={devices?.active ?? ""}
                onChange={(e) =>
                  void client.updateSettings({ output_device: e.target.value }).then(setStatus)
                }
                aria-label="Audio output device"
              >
                <option value="default">System Default</option>
                {devices?.devices.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name} ({d.channels}ch · {d.default_samplerate} Hz)
                  </option>
                ))}
              </select>
            </div>
          )}

          {screen === "shortcuts" && (
            <div className="phone-card">
              <div className="phone-subtitle">
                Verified conflict-free defaults on Windows 11 (native global registration ships in Phase 3 Tauri shell).
              </div>
              {DEFAULT_SHORTCUTS.map((s) => (
                <div className="phone-row" key={s.chord}>
                  <span>{s.action}</span>
                  <span className="phone-mono">{s.chord}</span>
                </div>
              ))}
            </div>
          )}

          {screen === "diagnostics" && (
            <div className="phone-card">
              <div className="phone-row">
                <span>Engine ready</span>
                <span className="phone-mono">{String(status?.engine_ready ?? false)}</span>
              </div>
              <div className="phone-row">
                <span>Last synthesis latency</span>
                <span className="phone-mono">{status?.diagnostics.last_synth_ms ?? "—"} ms</span>
              </div>
              <div className="phone-row">
                <span>Last stop/cancel latency</span>
                <span className="phone-mono">{status?.diagnostics.last_cancel_ms ?? "—"} ms</span>
              </div>
              <div className="phone-row">
                <span>Process working set (RSS)</span>
                <span className="phone-mono">{status?.diagnostics.rss_mb ?? "—"} MB</span>
              </div>
              <div className="phone-row">
                <span>Events spoken / dedup / dropped / failed</span>
                <span className="phone-mono">
                  {status
                    ? `${status.diagnostics.events_spoken} / ${status.diagnostics.events_deduplicated} / ${status.diagnostics.events_dropped} / ${status.diagnostics.events_failed}`
                    : "—"}
                </span>
              </div>
            </div>
          )}

          {(screen === "settings" || screen === "api") && (
            <div className="phone-card">
              <div className="phone-stat-label">Local Gateway Connection</div>
              <label className="phone-subtitle" htmlFor="phone-endpoint-input">
                Loopback Endpoint
              </label>
              <input
                id="phone-endpoint-input"
                className="phone-input phone-input-full phone-mono"
                value={endpoint}
                onChange={(e) => saveConnection(e.target.value, token)}
              />
              <label className="phone-subtitle" htmlFor="phone-token-input">
                Bearer Pairing Token (from `ajphone token`)
              </label>
              <input
                id="phone-token-input"
                type="password"
                className="phone-input phone-input-full phone-mono"
                value={token}
                onChange={(e) => saveConnection(endpoint, e.target.value)}
              />
            </div>
          )}

          {(screen === "rules" ||
            screen === "hex" ||
            screen === "mcp" ||
            screen === "privacy" ||
            screen === "about") && (
            <div className="phone-card">
              <div style={{ fontWeight: 500 }}>PHŌNĒ (φωνή) v0.1.0 — AJ Digital LLC</div>
              <p className="phone-subtitle">
                Local-first speech infrastructure. Zero default transcript retention, zero extra LLM
                calls, loopback-only API, Apache-2.0 Kokoro-82M local inference. See docs/STATUS.md
                for phased rollout milestones (Phase 3–7).
              </p>
            </div>
          )}
        </section>

        <FloatingOverlay
          state={status?.overlay_state ?? "idle"}
          sourceLabel={status?.active_event?.source_id ?? "PHŌNĒ"}
          queueDepth={status?.queue_depth ?? 0}
          onPauseToggle={() =>
            void handleControl(status?.playback_state === "paused" ? "resume" : "pause")
          }
          onSkip={() => void handleControl("skip")}
          onStop={() => void handleControl("stop")}
        />
      </main>
    </div>
  );
}
