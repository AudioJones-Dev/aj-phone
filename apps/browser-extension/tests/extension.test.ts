// @vitest-environment jsdom
import { describe, expect, it, vi } from "vitest";
import {
  ChatGptWebAdapter,
  ExtensionNativeBridge,
  isAutomaticCaptureAllowed,
  isProtectedElement,
  isSensitiveDomain,
  resolveAdapterForHost,
  ResponseDeduplicator,
} from "../src/background";

describe("PHŌNĒ Chromium Browser Extension (Phase 4)", () => {
  it("extracts completed ChatGPT responses, skips streaming/user messages, and speaks exactly once", () => {
    document.body.innerHTML = `
      <div data-message-author-role="user">My private prompt</div>
      <div data-message-author-role="assistant" data-message-id="m1" data-streaming="true">Still typing...</div>
      <div data-message-author-role="assistant" data-message-id="m2">
        <details class="reasoning">Hidden chain of thought</details>
        <p>The build succeeded with zero errors.</p>
      </div>
    `;

    const adapter = resolveAdapterForHost("chatgpt.com");
    expect(adapter).toBe(ChatGptWebAdapter);

    const dedup = new ResponseDeduplicator();
    const firstPass = dedup.filterNew(adapter!.extractCompletedResponses(document));
    expect(firstPass).toHaveLength(1);
    expect(firstPass[0]?.text).toBe("The build succeeded with zero errors.");
    expect(firstPass[0]?.text).not.toContain("Hidden chain");

    // Repeated MutationObserver tick produces zero duplicates
    const secondPass = dedup.filterNew(adapter!.extractCompletedResponses(document));
    expect(secondPass).toHaveLength(0);
  });

  it("blocks sensitive domains, unapproved domains, and password/input fields", () => {
    expect(isSensitiveDomain("secure.chase.com")).toBe(true);
    expect(isSensitiveDomain("accounts.google.com")).toBe(true);
    expect(isSensitiveDomain("chatgpt.com")).toBe(false);

    const approved = [{ domain: "chatgpt.com", adapterId: "chatgpt-web", automaticCapture: true }];
    expect(isAutomaticCaptureAllowed("chatgpt.com", approved)).not.toBeNull();
    expect(isAutomaticCaptureAllowed("claude.ai", approved)).toBeNull();
    expect(
      isAutomaticCaptureAllowed("secure.chase.com", [
        { domain: "secure.chase.com", adapterId: "custom", automaticCapture: true },
      ]),
    ).toBeNull();

    const pw = document.createElement("input");
    pw.type = "password";
    expect(isProtectedElement(pw)).toBe(true);
  });

  it("sends validated SpeechEvent over Native Messaging and falls back gracefully when desktop is offline", () => {
    const sent: unknown[] = [];
    const bridge = new ExtensionNativeBridge(() => ({
      postMessage: (m) => sent.push(m),
      disconnect: vi.fn(),
    }));

    const ok = bridge.sendCapturedResponse({
      adapterId: "chatgpt-web",
      sourceId: "chatgpt-web",
      messageId: "m2",
      text: "Ready to deploy.",
    });
    expect(ok.sent).toBe(true);
    expect(sent).toHaveLength(1);

    const offlineBridge = new ExtensionNativeBridge(() => {
      throw new Error("Native host not found");
    });
    const fallback = offlineBridge.sendSelectedText("Read this paragraph.");
    expect(fallback.sent).toBe(false);
    expect(fallback.reason).toBe("desktop_service_unavailable");
  });
});
