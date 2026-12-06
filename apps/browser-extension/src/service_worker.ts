import { ExtensionNativeBridge, NATIVE_HOST_NAME } from "./bridge";
import type { CapturedAssistantMessage } from "./adapters";

/**
 * MV3 Browser Extension Service Worker (WP-012).
 * Automatic browser playback is DISABLED by default — requires explicit per-domain/tab opt-in.
 */
declare const chrome: {
  runtime: {
    connectNative: (host: string) => { postMessage: (m: unknown) => void; disconnect: () => void };
    onInstalled: { addListener: (fn: () => void) => void };
    onMessage: {
      addListener: (
        fn: (
          msg: Record<string, unknown>,
          sender: { tab?: { id?: number; url?: string } },
          sendResponse: (resp: unknown) => void,
        ) => boolean | void,
      ) => void;
    };
  };
  contextMenus: {
    create: (opts: Record<string, unknown>) => void;
    onClicked: {
      addListener: (fn: (info: { menuItemId: string; selectionText?: string }) => void) => void;
    };
  };
  storage: {
    local: {
      get: (keys: string[], cb: (items: Record<string, unknown>) => void) => void;
      set: (items: Record<string, unknown>) => void;
    };
  };
};

const bridge = new ExtensionNativeBridge((host) => chrome.runtime.connectNative(host || NATIVE_HOST_NAME));

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: "phone-read-selection",
    title: "Read selection with PHŌNĒ",
    contexts: ["selection"],
  });
});

chrome.contextMenus.onClicked.addListener((info) => {
  if (info.menuItemId === "phone-read-selection" && info.selectionText) {
    bridge.sendSelectedText(info.selectionText);
  }
});

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.type === "phone.control" && typeof msg.action === "string") {
    const action = msg.action as "pause" | "resume" | "stop" | "skip";
    sendResponse(bridge.sendControl(action));
    return true;
  }
  if (msg.type === "phone.selected_text" && typeof msg.text === "string") {
    sendResponse(bridge.sendSelectedText(msg.text));
    return true;
  }
  if (msg.type === "phone.captured_response" && msg.payload) {
    const tabUrl = sender.tab?.url ?? "";
    let host = "";
    try {
      host = new URL(tabUrl).hostname;
    } catch {
      sendResponse({ sent: false, reason: "invalid_tab_origin" });
      return true;
    }
    chrome.storage.local.get(["autoEnabledDomains"], (items) => {
      const enabled = Array.isArray(items.autoEnabledDomains)
        ? (items.autoEnabledDomains as string[])
        : [];
      if (!enabled.includes(host)) {
        sendResponse({ sent: false, reason: "domain_auto_disabled_by_default" });
        return;
      }
      sendResponse(bridge.sendCapturedResponse(msg.payload as CapturedAssistantMessage));
    });
    return true;
  }
  return false;
});
