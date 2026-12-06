//! PHŌNĒ — Isolated Rune Native Desktop Feasibility Prototype (WP-006)
//!
//! Strictly follows ADR-001 & ADR-002: zero speech queue, policy, or synthesis logic lives here.
//! All speech operations flow over the authenticated loopback gateway (`http://127.0.0.1:7865`).
//! Styled with AJ Digital Design System (`AJDS 0.1.0` — Editorial Intelligence Systems).

#![forbid(unsafe_code)]

mod gateway;

use gateway::{GatewayClient, QueueSummary};
use rune::tok::type_;
use rune::{Align, AppSpec, Color, Cx, El, col, el, row, text};

// Canonical AJDS 0.1.0 Editorial Intelligence Systems palette (linear RGB for Rune's wgpu pipeline)
const BG_CANVAS: Color = Color { r: 0.0024, g: 0.0024, b: 0.0024, a: 1.0 }; // sRGB #080808
const BG_SURFACE: Color = Color { r: 0.0048, g: 0.0048, b: 0.0048, a: 1.0 }; // sRGB #0F0F0F
const BG_ELEVATED: Color = Color { r: 0.0080, g: 0.0080, b: 0.0080, a: 1.0 }; // sRGB #161616
const BORDER_SUBTLE: Color = Color { r: 0.0130, g: 0.0130, b: 0.0130, a: 1.0 }; // sRGB #1E1E1E
const TEXT_PRIMARY: Color = Color { r: 0.888, g: 0.888, b: 0.888, a: 1.0 }; // sRGB #F2F2F2
const TEXT_SECONDARY: Color = Color { r: 0.392, g: 0.392, b: 0.392, a: 1.0 }; // sRGB #A8A8A8
const ACCENT_SIGNAL: Color = Color { r: 0.807, g: 1.000, b: 0.102, a: 1.0 }; // sRGB #E8FF5A
const INK_ON_SIGNAL: Color = Color { r: 0.0024, g: 0.0024, b: 0.0024, a: 1.0 }; // sRGB #080808
const COLOR_DATA: Color = Color { r: 0.074, g: 0.413, b: 1.000, a: 1.0 }; // sRGB #4DACFF
const COLOR_SUCCESS: Color = Color { r: 0.047, g: 1.000, b: 0.434, a: 1.0 }; // sRGB #3DFFB0
const COLOR_WARNING: Color = Color { r: 1.000, g: 0.451, b: 0.051, a: 1.0 }; // sRGB #FFB340
const COLOR_CRITICAL: Color = Color { r: 1.000, g: 0.059, b: 0.059, a: 1.0 }; // sRGB #FF4545

const VOICE_PROFILES: &[(&str, &str)] = &[
    ("default", "af_heart · Neutral"),
    ("coder", "bm_george · Technical"),
    ("alerts", "af_bella · Crisp"),
    ("reviewer", "am_michael · Deliberate"),
];

struct PhoneRuneState {
    gateway: GatewayClient,
    connected: bool,
    playback_state: String,
    engine_name: String,
    active_model: String,
    active_voice: String,
    audio_device: String,
    muted: bool,
    hex_recording: bool,
    last_synth_ms: Option<f64>,
    active_source: String,
    queue_items: Vec<QueueSummary>,
    status_note: String,
}

impl PhoneRuneState {
    fn offline_default() -> Self {
        Self {
            gateway: GatewayClient::from_local_pairing(),
            connected: false,
            playback_state: "idle".to_string(),
            engine_name: "kokoro-onnx".to_string(),
            active_model: "kokoro-v1.0-int8".to_string(),
            active_voice: "default".to_string(),
            audio_device: "System Default".to_string(),
            muted: false,
            hex_recording: false,
            last_synth_ms: None,
            active_source: "PHŌNĒ".to_string(),
            queue_items: Vec::new(),
            status_note: "Loopback gateway 127.0.0.1:7865".to_string(),
        }
    }

    fn init_live() -> Self {
        let mut s = Self::offline_default();
        if s.gateway.has_token() {
            s.refresh_from_gateway();
        }
        s
    }

    fn refresh_from_gateway(&mut self) {
        match self.gateway.fetch_status() {
            Ok(snap) => {
                self.connected = true;
                self.playback_state = snap.state;
                self.engine_name = snap.engine_name;
                self.active_model = snap.active_model;
                self.active_voice = snap.active_voice_profile;
                self.audio_device = snap.active_audio_device;
                self.muted = snap.muted;
                self.hex_recording = snap.hex_recording;
                self.last_synth_ms = snap.last_synth_ms;
                self.status_note = format!("Connected · {}", self.gateway.endpoint);
                if let Ok(q) = self.gateway.fetch_queue() {
                    if let Some(active) = &q.active {
                        self.active_source = active.source_id.clone();
                    } else {
                        self.active_source = "PHŌNĒ".to_string();
                    }
                    let mut items = Vec::new();
                    if let Some(a) = q.active {
                        items.push(a);
                    }
                    items.extend(q.pending);
                    self.queue_items = items;
                }
            }
            Err(err) => {
                self.connected = false;
                self.status_note = err;
            }
        }
    }
}

fn state_badge_color(state: &str) -> Color {
    match state {
        "speaking" | "processing" => COLOR_DATA,
        "approval_required" | "paused" | "hex_recording" => COLOR_WARNING,
        "error" | "muted" => COLOR_CRITICAL,
        _ => COLOR_SUCCESS,
    }
}

fn state_label(state: &str) -> &'static str {
    match state {
        "speaking" => "Speaking",
        "paused" => "Paused",
        "hex_recording" => "Paused for Hex",
        "approval_required" => "Approval Required",
        "muted" => "Muted",
        "error" => "Error",
        _ => "Operational · Ready",
    }
}

fn card(title: &str, body: El) -> El {
    col()
        .padding(14.0)
        .gap(8.0)
        .radius(8.0)
        .fill(BG_SURFACE)
        .border(1.0, BORDER_SUBTLE)
        .child(text(title).font(type_::SECTION).color(TEXT_SECONDARY))
        .child(body)
}

fn action_button(
    key: &'static str,
    title: &'static str,
    a11y_label: &'static str,
    fill: Color,
    fg: Color,
    border: Color,
    on_click: fn(&mut PhoneRuneState),
) -> El {
    el().key(key)
        .role("button")
        .label(a11y_label)
        .focusable(true)
        .px(12.0)
        .py(8.0)
        .radius(4.0)
        .fill(fill)
        .border(1.0, border)
        .on_press(on_click)
        .child(text(title).font(type_::LABEL).color(fg))
}

fn view(s: &PhoneRuneState, _: &mut Cx<PhoneRuneState>) -> El {
    let status_dot_color = state_badge_color(&s.playback_state);
    let synth_readout = match s.last_synth_ms {
        Some(ms) => format!("{ms:.0} ms"),
        None => "— ms".to_string(),
    };

    // Header
    let header = row()
        .w_full()
        .align(Align::Center)
        .gap(12.0)
        .child(
            col()
                .grow(1.0)
                .gap(2.0)
                .child(text("PHŌNĒ").font(type_::TITLE).color(TEXT_PRIMARY))
                .child(
                    text("Rune Native Feasibility Prototype · WP-006 · AJDS 0.1.0")
                        .font(type_::LABEL)
                        .color(TEXT_SECONDARY),
                ),
        )
        .child(
            row()
                .align(Align::Center)
                .gap(6.0)
                .px(10.0)
                .py(6.0)
                .radius(4.0)
                .fill(BG_ELEVATED)
                .border(1.0, BORDER_SUBTLE)
                .key("connection-pill")
                .label(if s.connected {
                    "Gateway connected"
                } else {
                    "Gateway standalone preview"
                })
                .child(
                    el().size(8.0, 8.0)
                        .radius(4.0)
                        .fill(if s.connected { COLOR_SUCCESS } else { COLOR_WARNING }),
                )
                .child(
                    text(if s.connected { "127.0.0.1:7865 LIVE" } else { "PREVIEW / OFFLINE" })
                        .font(type_::LABEL)
                        .color(TEXT_PRIMARY),
                ),
        );

    // Status KPI row
    let kpi_row = row()
        .w_full()
        .gap(12.0)
        .child(
            card(
                "SPEECH ENGINE",
                col()
                    .gap(4.0)
                    .child(
                        row()
                            .align(Align::Center)
                            .gap(6.0)
                            .child(el().size(8.0, 8.0).radius(4.0).fill(status_dot_color))
                            .child(
                                text(state_label(&s.playback_state))
                                    .font(type_::BODY)
                                    .color(TEXT_PRIMARY),
                            ),
                    )
                    .child(
                        text(format!("{} · {}", s.engine_name, s.active_model))
                            .font(type_::LABEL)
                            .color(TEXT_SECONDARY),
                    ),
            )
            .grow(1.0),
        )
        .child(
            card(
                "VOICE & AUDIO OUTPUT",
                col()
                    .gap(4.0)
                    .child(text(&s.active_voice).font(type_::BODY).color(TEXT_PRIMARY))
                    .child(text(&s.audio_device).font(type_::LABEL).color(TEXT_SECONDARY)),
            )
            .grow(1.0),
        )
        .child(
            card(
                "QUEUE & LATENCY",
                col()
                    .gap(4.0)
                    .child(
                        text(format!("{} items · {}", s.queue_items.len(), synth_readout))
                            .font(type_::BODY)
                            .color(TEXT_PRIMARY),
                    )
                    .child(
                        text(if s.hex_recording {
                            "Hex dictation active"
                        } else {
                            "Hex standby"
                        })
                        .font(type_::LABEL)
                        .color(if s.hex_recording {
                            COLOR_WARNING
                        } else {
                            TEXT_SECONDARY
                        }),
                    ),
            )
            .grow(1.0),
        );

    // Voice selector row
    let mut voice_chips = row().w_full().gap(8.0);
    for (id, desc) in VOICE_PROFILES {
        let selected = s.active_voice == *id;
        let id_static: &'static str = id;
        let fill = if selected { ACCENT_SIGNAL } else { BG_ELEVATED };
        let fg = if selected { INK_ON_SIGNAL } else { TEXT_PRIMARY };
        let sub_fg = if selected { INK_ON_SIGNAL } else { TEXT_SECONDARY };
        voice_chips = voice_chips.child(
            col()
                .key(id_static)
                .role("radio")
                .label(id_static)
                .checked(selected)
                .focusable(true)
                .grow(1.0)
                .px(10.0)
                .py(8.0)
                .radius(4.0)
                .fill(fill)
                .border(1.0, if selected { ACCENT_SIGNAL } else { BORDER_SUBTLE })
                .on_press(move |state: &mut PhoneRuneState| {
                    state.active_voice = id_static.to_string();
                    if state.connected {
                        let _ = state.gateway.set_voice_profile(id_static);
                        state.refresh_from_gateway();
                    }
                })
                .child(text(id_static).font(type_::BODY).color(fg))
                .child(text(*desc).font(type_::LABEL).color(sub_fg)),
        );
    }

    let voice_card = card("VOICE PROFILE SELECTION", voice_chips).w_full();

    // Playback controls row
    let controls_card = card(
        "PLAYBACK CONTROLS (LOCAL LOOPBACK GATEWAY)",
        row()
            .w_full()
            .gap(8.0)
            .child(action_button(
                "btn-speak",
                "Speak Test",
                "Speak local test message",
                ACCENT_SIGNAL,
                INK_ON_SIGNAL,
                ACCENT_SIGNAL,
                |state| {
                    state.playback_state = "speaking".to_string();
                    state.active_source = "phone-rune-desktop".to_string();
                    if state.connected {
                        let _ = state.gateway.speak(
                            "PHŌNĒ Rune desktop feasibility prototype connected to local Kokoro runtime.",
                            &state.active_voice,
                        );
                        state.refresh_from_gateway();
                    }
                },
            ))
            .child(action_button(
                "btn-pause",
                if s.playback_state == "paused" {
                    "Resume"
                } else {
                    "Pause"
                },
                "Pause or resume speech playback",
                BG_ELEVATED,
                TEXT_PRIMARY,
                BORDER_SUBTLE,
                |state| {
                    let next = if state.playback_state == "paused" {
                        "resume"
                    } else {
                        "pause"
                    };
                    state.playback_state = if next == "pause" {
                        "paused".to_string()
                    } else {
                        "speaking".to_string()
                    };
                    if state.connected {
                        let _ = state.gateway.control(next);
                        state.refresh_from_gateway();
                    }
                },
            ))
            .child(action_button(
                "btn-skip",
                "Skip",
                "Skip current utterance",
                BG_ELEVATED,
                TEXT_PRIMARY,
                BORDER_SUBTLE,
                |state| {
                    if !state.queue_items.is_empty() {
                        state.queue_items.remove(0);
                    }
                    if state.connected {
                        let _ = state.gateway.control("skip");
                        state.refresh_from_gateway();
                    }
                },
            ))
            .child(action_button(
                "btn-stop",
                "Stop",
                "Stop all speech immediately",
                BG_ELEVATED,
                COLOR_CRITICAL,
                COLOR_CRITICAL,
                |state| {
                    state.playback_state = "idle".to_string();
                    state.queue_items.clear();
                    if state.connected {
                        let _ = state.gateway.control("stop");
                        state.refresh_from_gateway();
                    }
                },
            ))
            .child(action_button(
                "btn-mute",
                if s.muted { "Unmute" } else { "Mute" },
                "Toggle audio mute",
                BG_ELEVATED,
                if s.muted { COLOR_WARNING } else { TEXT_PRIMARY },
                BORDER_SUBTLE,
                |state| {
                    state.muted = !state.muted;
                    if state.connected {
                        let _ = state.gateway.set_muted(state.muted);
                        state.refresh_from_gateway();
                    }
                },
            ))
            .child(action_button(
                "btn-refresh",
                "Sync",
                "Refresh runtime status",
                BG_ELEVATED,
                COLOR_DATA,
                BORDER_SUBTLE,
                |state| {
                    state.refresh_from_gateway();
                },
            )),
    )
    .w_full();

    // Queue list
    let mut queue_col = col().w_full().gap(6.0);
    if s.queue_items.is_empty() {
        queue_col = queue_col.child(
            text("Speech queue is empty. Zero transcript persistence active by default.")
                .font(type_::LABEL)
                .color(TEXT_SECONDARY),
        );
    } else {
        for item in s.queue_items.iter().take(4) {
            let p_color = match item.priority.as_str() {
                "critical" => COLOR_CRITICAL,
                "high" => COLOR_WARNING,
                _ => COLOR_DATA,
            };
            queue_col = queue_col.child(
                row()
                    .w_full()
                    .align(Align::Center)
                    .gap(10.0)
                    .px(10.0)
                    .py(7.0)
                    .radius(4.0)
                    .fill(BG_ELEVATED)
                    .border(1.0, BORDER_SUBTLE)
                    .child(el().size(6.0, 6.0).radius(3.0).fill(p_color))
                    .child(text(&item.source_id).font(type_::BODY).color(TEXT_PRIMARY).grow(1.0))
                    .child(
                        text(format!("{} · {} chars · {}", item.priority, item.char_count, item.state))
                            .font(type_::LABEL)
                            .color(TEXT_SECONDARY),
                    ),
            );
        }
    }
    let queue_card = card("SPEECH QUEUE (PRIVACY-PRESERVING METADATA)", queue_col)
        .w_full()
        .grow(1.0);

    // Floating Playback HUD Preview Strip (approval_required strictly exposes NO approve button)
    let hud_border = if s.playback_state == "approval_required" {
        COLOR_WARNING
    } else {
        BORDER_SUBTLE
    };
    let hud_capsule = row()
        .key("floating-hud")
        .role("status")
        .label("PHŌNĒ floating playback HUD")
        .w_full()
        .align(Align::Center)
        .gap(10.0)
        .px(14.0)
        .py(10.0)
        .radius(8.0)
        .fill(BG_SURFACE)
        .border(1.0, hud_border)
        .child(el().size(9.0, 9.0).radius(5.0).fill(status_dot_color))
        .child(text("PHŌNĒ").font(type_::BODY).color(TEXT_PRIMARY))
        .child(text(&s.active_source).font(type_::LABEL).color(TEXT_SECONDARY))
        .child(
            text(state_label(&s.playback_state))
                .font(type_::LABEL)
                .color(status_dot_color)
                .grow(1.0),
        )
        .child(text(&s.status_note).font(type_::LABEL).color(TEXT_SECONDARY));

    col()
        .w_full()
        .h_full()
        .padding(20.0)
        .gap(14.0)
        .fill(BG_CANVAS)
        .child(header)
        .child(kpi_row)
        .child(voice_card)
        .child(controls_card)
        .child(queue_card)
        .child(hud_capsule)
}

fn scene_speaking(s: &mut PhoneRuneState) {
    s.connected = true;
    s.playback_state = "speaking".to_string();
    s.active_source = "claude-code".to_string();
    s.active_voice = "coder".to_string();
    s.audio_device = "Speakers (2- Focusrite USB Audi".to_string();
    s.last_synth_ms = Some(412.0);
    s.status_note = "Connected · http://127.0.0.1:7865".to_string();
    s.queue_items = vec![
        QueueSummary {
            event_id: "evt_01".into(),
            source_id: "claude-code".into(),
            priority: "normal".into(),
            state: "speaking".into(),
            char_count: 142,
        },
        QueueSummary {
            event_id: "evt_02".into(),
            source_id: "codex-app-server".into(),
            priority: "high".into(),
            state: "queued".into(),
            char_count: 88,
        },
    ];
}

fn scene_approval(s: &mut PhoneRuneState) {
    s.connected = true;
    s.playback_state = "approval_required".to_string();
    s.active_source = "codex-app-server".to_string();
    s.active_voice = "alerts".to_string();
    s.status_note = "Review required in governing client (PHŌNĒ never approves)".to_string();
    s.queue_items = vec![QueueSummary {
        event_id: "evt_ap1".into(),
        source_id: "codex-app-server".into(),
        priority: "high".into(),
        state: "speaking".into(),
        char_count: 96,
    }];
}

fn scene_hex_paused(s: &mut PhoneRuneState) {
    s.connected = true;
    s.playback_state = "hex_recording".to_string();
    s.hex_recording = true;
    s.active_source = "hex-coordinator".to_string();
    s.status_note = "Cooperative pause active while Hex records microphone".to_string();
}

fn main() {
    rune::run(AppSpec::<PhoneRuneState> {
        scenes: &[
            ("speaking", scene_speaking),
            ("approval", scene_approval),
            ("hex-paused", scene_hex_paused),
        ],
        ..AppSpec::new(
            "PHŌNĒ — Rune Native Feasibility Prototype",
            (920.0, 620.0),
            PhoneRuneState::init_live,
            view,
        )
    });
}

#[cfg(test)]
mod tests {
    use super::*;
    use rune::{Env, Runtime};

    #[test]
    fn voice_selection_and_stop_control_update_state_and_a11y_tree() {
        let mut state = PhoneRuneState::offline_default();
        scene_speaking(&mut state);
        state.connected = false; // isolate from local network in unit test
        let mut rt = Runtime::new(state, view, (920.0, 620.0), Env::new(true, 1.0));
        rt.frame(0.0);

        // Select "alerts" voice profile
        let (vx, vy) = rt.find("alerts").expect("alerts voice chip");
        rt.pointer_down(vx, vy);
        rt.pointer_up(vx, vy);
        rt.frame(0.0);
        assert_eq!(rt.state.active_voice, "alerts");

        // Trigger Stop button
        let (sx, sy) = rt.find("btn-stop").expect("stop button");
        rt.pointer_down(sx, sy);
        rt.pointer_up(sx, sy);
        rt.frame(0.0);
        assert_eq!(rt.state.playback_state, "idle");
        assert!(rt.state.queue_items.is_empty());

        // Verify AccessKit exposes semantic buttons and zero "Approve" execution control
        let tree = rt.accessibility_tree();
        let has_stop = tree
            .nodes
            .iter()
            .any(|(_, n)| n.label() == Some("Stop all speech immediately"));
        let has_approve = tree
            .nodes
            .iter()
            .any(|(_, n)| n.label().is_some_and(|l| l.to_lowercase().contains("approve")));
        assert!(has_stop, "Stop button must be exposed in AccessKit tree");
        assert!(!has_approve, "PHŌNĒ must never expose an approval execution button");
    }

    #[test]
    fn loopback_guard_rejects_remote_endpoints() {
        assert!(gateway::is_loopback("http://127.0.0.1:7865"));
        assert!(gateway::is_loopback("http://localhost:7865"));
        assert!(!gateway::is_loopback("https://evil.example.com"));
        assert!(!gateway::is_loopback("http://0.0.0.0:7865"));
    }
}
