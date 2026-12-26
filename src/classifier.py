import hashlib
import re
from dataclasses import dataclass
from typing import Literal

ErrorLevel = Literal["L1_SYNTAX_TYPE", "L2_REMOTION_API", "L3_RUNTIME"]


@dataclass
class ClassifiedError:
    level: ErrorLevel
    summary: str
    fingerprint: str
    raw_log: str
    rule_keys: list[str]


ANSI_RE = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text or "").strip()


def classify_error(stage: str, raw_log: str, rule_keys: list[str] | None = None) -> ClassifiedError:
    clean = strip_ansi(raw_log)
    keys = list(rule_keys or [])

    if stage == "tsc":
        level: ErrorLevel = "L1_SYNTAX_TYPE"
        ts_codes = sorted(set(re.findall(r"TS\d{4}", clean)))
        lines = [ln.strip() for ln in clean.splitlines() if "error TS" in ln]
        summary = " | ".join(lines[:3]) if lines else clean[:300]
        fp_seed = f"L1:{','.join(ts_codes)}:{summary[:120]}"
    elif stage == "api_scan":
        level = "L2_REMOTION_API"
        summary = clean[:300]
        fp_seed = f"L2:{','.join(sorted(set(keys)))}:{summary[:120]}"
    else:
        lower = clean.lower()
        api_markers = [
            "inputrange must be strictly monotonically increasing",
            "interpolate",
            "durationinframes",
            "from must be",
            "usecurrentframe",
            "remotion",
        ]
        if any(m in lower for m in api_markers) and ("rangeerror" in lower or "error" in lower):
            level = "L2_REMOTION_API"
        else:
            level = "L3_RUNTIME"

        err_lines = [
            ln.strip()
            for ln in clean.splitlines()
            if any(k in ln for k in ("Error:", "TypeError", "ReferenceError", "RangeError", "SyntaxError", "failed"))
        ]
        summary = " | ".join(err_lines[:3]) if err_lines else clean[-350:]
        normalized = re.sub(r"\d+", "#", summary[:140])
        fp_seed = f"{level}:{normalized}"

    fingerprint = hashlib.md5(fp_seed.encode("utf-8")).hexdigest()[:10]
    return ClassifiedError(
        level=level,
        summary=summary,
        fingerprint=fingerprint,
        raw_log=clean[-1800:],
        rule_keys=keys,
    )