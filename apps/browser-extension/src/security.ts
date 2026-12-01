/**
 * Per-domain security policy & sensitive input guards for PHŌNĒ browser extension.
 * Enforces Mandate Section 10:
 * - Never auto-capture on banking/auth/sensitive domains unless explicitly approved
 * - Never capture password fields or editable form inputs
 * - Require explicit operator opt-in per domain for automatic capture
 */

export interface DomainPermissionConfig {
  domain: string;
  adapterId: string;
  automaticCapture: boolean;
  voiceProfileId?: string;
}

const SENSITIVE_HOST_PATTERNS: readonly RegExp[] = [
  /(^|\.)(bank|chase|wellsfargo|bankofamerica|citibank|capitalone|amex|stripe|paypal|venmo|coinbase|robinhood|fidelity|schwab)\./i,
  /(^|\.)(accounts\.google|login\.microsoftonline|auth0|okta|1password|bitwarden|lastpass|dashlane)\./i,
  /(^|\.)(gov|mil)$/i,
];

export function isSensitiveDomain(hostname: string): boolean {
  const clean = hostname.trim().toLowerCase();
  return SENSITIVE_HOST_PATTERNS.some((re) => re.test(clean));
}

export function isAutomaticCaptureAllowed(
  hostname: string,
  approvedDomains: readonly DomainPermissionConfig[],
): DomainPermissionConfig | null {
  const clean = hostname.trim().toLowerCase();
  if (!clean || isSensitiveDomain(clean)) {
    return null;
  }
  const match = approvedDomains.find(
    (d) => d.domain.toLowerCase() === clean && d.automaticCapture,
  );
  return match ?? null;
}

export function isProtectedElement(element: Element | null): boolean {
  if (!element) return false;
  const tag = element.tagName.toLowerCase();
  if (tag === "input") {
    const type = (element.getAttribute("type") ?? "text").toLowerCase();
    if (type === "password" || type === "hidden" || type === "email" || type === "text") {
      return true;
    }
  }
  if (tag === "textarea") return true;
  if (element.getAttribute("contenteditable") === "true") return true;
  if (element.closest("input[type='password'], [data-phone-private='true']")) return true;
  return false;
}
