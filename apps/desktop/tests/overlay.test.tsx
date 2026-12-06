// @vitest-environment jsdom
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { FloatingOverlay } from "../src/components/FloatingOverlay";

describe("FloatingOverlay semantic inspection contract", () => {
  it("renders approval_required with warning visual state and zero approve action", () => {
    const html = renderToStaticMarkup(
      <FloatingOverlay
        state="approval_required"
        sourceLabel="codex"
        queueDepth={2}
        onPauseToggle={() => {}}
        onSkip={() => {}}
        onStop={() => {}}
      />,
    );
    expect(html).toContain('data-phone-role="floating-overlay"');
    expect(html).toContain('data-phone-state="approval_required"');
    expect(html).toContain("Approval required");
    expect(html).toContain("CODEX");
    expect(html).not.toContain("Approve");
  });

  it("renders hex_recording state cleanly", () => {
    const html = renderToStaticMarkup(
      <FloatingOverlay
        state="hex_recording"
        sourceLabel="hex"
        queueDepth={0}
        onPauseToggle={() => {}}
        onSkip={() => {}}
        onStop={() => {}}
      />,
    );
    expect(html).toContain('data-phone-state="hex_recording"');
    expect(html).toContain("Hex recording");
  });
});
