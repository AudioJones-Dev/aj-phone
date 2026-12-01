import type { OverlayState } from "@ajdigital/phone-event-contracts";
import { Pause, Play, SkipForward, Square, VolumeX } from "lucide-react";

interface FloatingOverlayProps {
  state: OverlayState;
  sourceLabel: string;
  queueDepth: number;
  onPauseToggle: () => void;
  onSkip: () => void;
  onStop: () => void;
}

const STATE_LABELS: Record<OverlayState, string> = {
  hidden: "Hidden",
  idle: "Ready",
  capturing: "Capturing",
  processing: "Synthesizing",
  speaking: "Speaking",
  paused: "Paused",
  queued: "Queued",
  muted: "Muted",
  error: "Error",
  approval_required: "Approval required",
  model_loading: "Loading model",
  hex_recording: "Hex recording",
};

export function FloatingOverlay({
  state,
  sourceLabel,
  queueDepth,
  onPauseToggle,
  onSkip,
  onStop,
}: FloatingOverlayProps) {
  const isApproval = state === "approval_required";
  const isSpeaking = state === "speaking";
  const isPaused = state === "paused" || state === "hex_recording";

  return (
    <aside
      className="phone-overlay"
      data-phone-role="floating-overlay"
      data-phone-state={state}
      aria-label="PHŌNĒ floating speech overlay"
      style={{
        borderColor: isApproval ? "var(--phone-warning)" : "#30343B",
      }}
    >
      <div className="phone-overlay-brand">
        <span
          className="phone-dot"
          data-tone={
            isApproval
              ? "warning"
              : state === "error"
                ? "error"
                : isSpeaking
                  ? "accent"
                  : state === "idle"
                    ? "success"
                    : "muted"
          }
        />
        <span className="phone-overlay-name">PHŌNĒ</span>
        <span className="phone-overlay-source">{sourceLabel.toUpperCase()}</span>
      </div>

      <div className="phone-overlay-wave" aria-hidden="true" data-active={isSpeaking}>
        <span />
        <span />
        <span />
        <span />
        <span />
      </div>

      <div className="phone-overlay-meta">
        <span>{STATE_LABELS[state]}</span>
        {queueDepth > 0 && <span className="phone-mono">+{queueDepth}</span>}
      </div>

      <div className="phone-overlay-actions">
        <button
          type="button"
          className="phone-overlay-btn"
          onClick={onPauseToggle}
          aria-label={isPaused ? "Resume speech" : "Pause speech"}
          title={isPaused ? "Resume" : "Pause"}
        >
          {state === "muted" ? (
            <VolumeX size={13} />
          ) : isPaused ? (
            <Play size={13} />
          ) : (
            <Pause size={13} />
          )}
        </button>
        <button
          type="button"
          className="phone-overlay-btn"
          onClick={onSkip}
          aria-label="Skip current message"
          title="Skip"
        >
          <SkipForward size={13} />
        </button>
        <button
          type="button"
          className="phone-overlay-btn phone-overlay-btn-stop"
          onClick={onStop}
          aria-label="Stop speech immediately"
          title="Stop"
        >
          <Square size={12} />
        </button>
      </div>
    </aside>
  );
}
