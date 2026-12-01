import { describe, expect, it, vi } from "vitest";
import {
  InMemoryMediaSession,
  InMemoryMobileConfigStore,
  MobileCompanionController,
  MobileSpeechEngine,
  type MobileSpeechRequest,
  type MobileSynthesisDriver,
} from "../src/index";

function makeDriver(
  backend: "sherpa-onnx-kokoro" | "native-os-tts",
  ready: boolean,
): MobileSynthesisDriver & { spoken: MobileSpeechRequest[]; stopped: number; paused: number } {
  const spoken: MobileSpeechRequest[] = [];
  const driver = {
    backend,
    spoken,
    stopped: 0,
    paused: 0,
    async isReady() {
      return ready;
    },
    async speak(req: MobileSpeechRequest) {
      spoken.push(req);
    },
    async pause() {
      driver.paused += 1;
    },
    async resume() {},
    async stop() {
      driver.stopped += 1;
    },
  };
  return driver;
}

describe("PHŌNĒ Mobile Companion (Android / iOS architecture)", () => {
  it("Mode 1 Standalone: falls back to native OS TTS when Kokoro weights are not installed", async () => {
    const kokoro = makeDriver("sherpa-onnx-kokoro", false);
    const osTts = makeDriver("native-os-tts", true);
    const media = new InMemoryMediaSession();
    const store = new InMemoryMobileConfigStore({ operatingMode: "standalone" });
    const controller = new MobileCompanionController(
      new MobileSpeechEngine(kokoro, osTts),
      media,
      store,
    );
    await controller.initialize();

    const res = await controller.speakSharedText("Offline shared article excerpt.");
    expect(res.spoken).toBe(true);
    expect(res.backend).toBe("native-os-tts");
    expect(osTts.spoken).toHaveLength(1);
    expect(kokoro.spoken).toHaveLength(0);
    // Privacy check: lock screen metadata never exposes the article text itself.
    expect(media.lastNowPlaying?.title).toBe("PHŌNĒ");
    expect(media.lastNowPlaying?.title).not.toContain("excerpt");
  });

  it("Mode 1 Standalone: prefers sherpa-onnx Kokoro when installed and maps agent voice profiles", async () => {
    const kokoro = makeDriver("sherpa-onnx-kokoro", true);
    const osTts = makeDriver("native-os-tts", true);
    const media = new InMemoryMediaSession();
    const controller = new MobileCompanionController(
      new MobileSpeechEngine(kokoro, osTts),
      media,
      new InMemoryMobileConfigStore(),
    );
    await controller.initialize();

    const res = await controller.handleIncomingEvent({
      schema_version: "1.0",
      source_id: "atlas",
      event_type: "agent.approval_required",
      priority: "high",
      text: "Approve running migrations?",
    });
    expect(res.spoken).toBe(true);
    expect(res.backend).toBe("sherpa-onnx-kokoro");
    expect(kokoro.spoken[0]?.voice).toBe("bm_lewis");
    expect(media.lastNowPlaying?.isApproval).toBe(true);
  });

  it("Mode 2 Companion: pairs with desktop, claims dedup lease, and suppresses already-claimed duplicates", async () => {
    const kokoro = makeDriver("sherpa-onnx-kokoro", true);
    const osTts = makeDriver("native-os-tts", true);
    const media = new InMemoryMediaSession();
    const store = new InMemoryMobileConfigStore({ deviceId: "android-pixel-9" });

    let claimed = false;
    const mockFetch = vi.fn(async (url: string) => {
      if (url.endsWith("/v1/devices/register")) {
        return new Response(
          JSON.stringify({
            device: { device_id: "android-pixel-9" },
            token: "phdev_scoped_token_12345",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      if (url.endsWith("/claim")) {
        const acquired = !claimed;
        claimed = true;
        return new Response(
          JSON.stringify({
            acquired,
            owner_device_id: acquired ? "android-pixel-9" : "local-desktop",
            dedup_key: "evt_shared_1",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      return new Response(JSON.stringify({}), { status: 200 });
    });

    const controller = new MobileCompanionController(
      new MobileSpeechEngine(kokoro, osTts),
      media,
      store,
      mockFetch as unknown as typeof fetch,
    );
    await controller.initialize();

    // Refuses insecure public HTTP endpoint
    await expect(
      controller.pairWithGateway("http://203.0.113.55:7865", "admin_tok"),
    ).rejects.toThrow(/insecure/i);

    // Succeeds over HTTPS
    const paired = await controller.pairWithGateway("https://desktop.ajdigital.ts.net", "admin_tok");
    expect(paired.pairedToken).toBe("phdev_scoped_token_12345");
    expect(paired.retainTranscripts).toBe(false);

    // First arrival claims lease and speaks
    const first = await controller.handleIncomingEvent({
      schema_version: "1.0",
      source_id: "codex",
      event_type: "assistant.response",
      text: "Tests passed.",
      routing: { delivery_policy: "preferred_device", dedup_key: "evt_shared_1" },
    });
    expect(first.spoken).toBe(true);

    // Duplicate arrival sees peer claim and suppresses duplicate speech
    const dup = await controller.handleIncomingEvent({
      schema_version: "1.0",
      source_id: "codex",
      event_type: "assistant.response",
      text: "Tests passed.",
      routing: { delivery_policy: "preferred_device", dedup_key: "evt_shared_1" },
    });
    expect(dup.spoken).toBe(false);
    expect(dup.reason).toBe("already_claimed_by_local-desktop");
  });

  it("Mode 3 Push & Lock-Screen: respects DND, defers background push, and honors remote stop", async () => {
    const kokoro = makeDriver("sherpa-onnx-kokoro", true);
    const osTts = makeDriver("native-os-tts", true);
    const media = new InMemoryMediaSession();
    const store = new InMemoryMobileConfigStore({ doNotDisturb: true });
    const controller = new MobileCompanionController(
      new MobileSpeechEngine(kokoro, osTts),
      media,
      store,
    );
    await controller.initialize();

    // Non-critical blocked during DND
    const blocked = await controller.handleIncomingEvent({
      schema_version: "1.0",
      source_id: "codex",
      event_type: "assistant.response",
      priority: "normal",
      text: "Status note.",
    });
    expect(blocked.spoken).toBe(false);
    expect(blocked.reason).toBe("do_not_disturb");

    // Background push never assumes immediate background speech
    const bgPush = await controller.handleMinimalPush(
      {
        event_id: "evt_9",
        source_id: "atlas",
        event_type: "system.alert",
        priority: "critical",
        title: "ATLAS · Critical alert",
        requires_fetch: true,
      },
      false,
    );
    expect(bgPush.action).toBe("defer_to_foreground");

    // Bluetooth/Lock-screen remote stop & pause propagate through async engine hooks
    media.emitRemoteCommand("stop");
    await new Promise((r) => setTimeout(r, 0));
    expect(kokoro.stopped).toBe(0); // nothing playing yet
    media.emitRemoteCommand("pause");
    await new Promise((r) => setTimeout(r, 0));
    expect(media.lastState).toBe("paused");
  });
});
