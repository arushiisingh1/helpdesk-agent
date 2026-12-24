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
    r"compensation|wage|pay)\b", re.I
)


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
