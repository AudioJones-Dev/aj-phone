import { ResponseDeduplicator, resolveAdapterForHost } from "./adapters";
import { isSensitiveDomain } from "./security";

declare const chrome: {
  runtime: {
    sendMessage: (msg: unknown) => void;
  };
};

const host = window.location.hostname;
const adapter = isSensitiveDomain(host) ? null : resolveAdapterForHost(host);
const dedup = new ResponseDeduplicator();

if (adapter) {
  let debounceTimer: number | null = null;
  const scan = () => {
    const completed = adapter.extractCompletedResponses(document);
    const fresh = dedup.filterNew(completed);
    for (const msg of fresh) {
      chrome.runtime.sendMessage({
        type: "phone.captured_response",
        payload: msg,
      });
    }
  };
  const observer = new MutationObserver(() => {
    if (debounceTimer !== null) window.clearTimeout(debounceTimer);
    debounceTimer = window.setTimeout(scan, 1200);
  });
  observer.observe(document.body, { childList: true, subtree: true });
}
