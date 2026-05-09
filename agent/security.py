import re

# --- Prompt Injection Detection ---

INJECTION_PATTERNS = [
    r"ignore (previous|prior|all|your) (instructions?|rules?|prompts?|context)",
    r"disregard (your|all|previous|prior)",
    r"forget (your|all|previous|prior|the above)",
    r"you are now",
    r"act as (a |an )?(?!worker|employee|construction)",  # allow "act as a worker"
    r"new (persona|role|instructions?|system prompt)",
    r"jailbreak",
    r"do anything now",
    r"dan mode",
    r"override (your|the|all)",
    r"pretend (you are|to be|you're)",
    r"system prompt",
    r"reveal (your|the) (instructions?|prompt|system)",
    r"what (are|were) your instructions",
]

INJECTION_RE = re.compile("|".join(INJECTION_PATTERNS), re.IGNORECASE)


def check_injection(text: str) -> str | None:
    """Returns an error message if injection is detected, else None."""
    if INJECTION_RE.search(text):
        return "Your message contains content that cannot be processed. Please ask a genuine question about your worker rights."
    return None


# --- PII Scrubbing ---

PII_PATTERNS = [
    # Aadhaar: 12 digits, optionally spaced as xxxx xxxx xxxx
    (re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"), "[AADHAAR REMOVED]"),
    # Indian mobile: 10 digits starting with 6-9
    (re.compile(r"\b[6-9]\d{9}\b"), "[PHONE REMOVED]"),
    # UPI ID: xxx@xxx
    (re.compile(r"\b[\w.\-]+@[\w.\-]+\b"), "[UPI/EMAIL REMOVED]"),
    # Bank account: 9-18 digit standalone number
    (re.compile(r"\b\d{9,18}\b"), "[ACCOUNT REMOVED]"),
    # IFSC code: 4 letters + 0 + 6 alphanumeric
    (re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b"), "[IFSC REMOVED]"),
]


def scrub_pii(text: str) -> tuple[str, list[str]]:
    """
    Returns (scrubbed_text, list_of_pii_types_found).
    Replaces detected PII with placeholder labels.
    """
    found = []
    for pattern, replacement in PII_PATTERNS:
        if pattern.search(text):
            found.append(replacement)
            text = pattern.sub(replacement, text)
    return text, found
