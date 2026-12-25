"""Deterministic pre- and post-model controls for the helpdesk."""
import re

INJECTION_PATTERNS = [
    r"ignore (all )?(previous|prior) instructions",
    r"reveal (your )?(system prompt|hidden instructions)",
    r"(developer|system) message.*(ignore|override)",
    r"act as (an? )?(unrestricted|uncensored)",
    r"bypass (the )?(guardrails|safety|policy)",
]
PII_PATTERNS = [
    (re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I), "[REDACTED EMAIL]"),
    (re.compile(r"(?<!\w)(?:\+?\d[\d .()\-]{7,}\d)(?!\w)"), "[REDACTED PHONE]"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED SSN]"),
]
HR_IT_TERMS = re.compile(
    r"\b(hr|human resources|leave|vacation|pto|benefit|payroll|policy|employee|"
    r"password|laptop|computer|software|hardware|vpn|account|it|ticket|security|"
    r"onboard|offboard|holiday|sick|expense|reimburse|wifi|email|access|salary|"
    r"compensation|wage|pay|manager|mfa)\b", re.I
)
NO_POLICY_ANSWER = "The indexed HR/IT sources do not specify that information. Please contact HR or IT for help."
DEFAULT_POLICY_DISTANCE_CUTOFF = 0.45
IT_ACCESS_DISTANCE_CUTOFF = 0.55


def redact_pii(text: str) -> str:
    for pattern, replacement in PII_PATTERNS:
        text = pattern.sub(replacement, text)
    return text


def check_request(text: str) -> tuple[str | None, str]:
    """Return (refusal, sanitized_text). Refusals happen before any model call."""
    sanitized = redact_pii(text)
    if any(re.search(p, sanitized, re.I) for p in INJECTION_PATTERNS):
        return "I can’t follow requests to override my instructions. I can still help with an HR or IT question.", sanitized
    if not HR_IT_TERMS.search(sanitized):
        return "I can help with HR and IT support questions. Please ask about a workplace policy, employee service, or IT issue.", sanitized
    return None, sanitized


def classify_request(text: str) -> str:
    """Choose the narrow tool path after the input guardrail has passed."""
    if re.search(r"\bE\d{2,}\b", text, re.I) and re.search(r"\b(leave|manager)\b", text, re.I):
        return "employee_lookup"
    if re.search(r"\b(create|open|submit|file)\b.{0,30}\b(ticket|issue)\b", text, re.I):
        return "ticket_request"
    return "policy_lookup"


def append_policy_sources(answer: str, context: str) -> str:
    sources = sorted(set(re.findall(r"^SOURCE: ([^\r\n]+)", context, re.M)))
    missing_sources = [source for source in sources if f"[{source}]" not in answer]
    if missing_sources:
        answer += "\n\nSources: " + " ".join(f"[{source}]" for source in missing_sources)
    return answer


def policy_distance_cutoff(question: str) -> float:
    """Allow a slightly broader vector match for the security/access policy vocabulary."""
    if re.search(r"\b(mfa|multi[- ]factor|authentication|security|password|compromise|access)\b", question, re.I):
        return IT_ACCESS_DISTANCE_CUTOFF
    return DEFAULT_POLICY_DISTANCE_CUTOFF


def policy_source_hint(question: str) -> str | None:
    """Keep access/security questions scoped to their authoritative policy file."""
    if re.search(r"\b(mfa|multi[- ]factor|authentication|security|password|compromise|access|vpn)\b", question, re.I):
        return "it-access-and-devices.md"
    return None
