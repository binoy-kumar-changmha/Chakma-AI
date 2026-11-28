from __future__ import annotations

import codecs
import re

_BYTE_TOKEN_RE = re.compile(r"(?:<0x[0-9A-Fa-f]{2}>)+")
_TRAILING_BYTE_TOKEN_RE = re.compile(r"(?:<0x[0-9A-Fa-f]{2}>)+$")
_SPECIAL_TOKEN_RE = re.compile(
    r"<start_of_turn>(?:\s*(?:model|user|system))?|</?end_of_turn>|<(?:bos|eos|pad)>|"
    r"<\|(?:eot_id|im_end|endoftext)\|>|<\|im_start\|>(?:\s*(?:assistant|user|system))?",
    re.IGNORECASE,
)
_SCRIPT_LABEL_RE = re.compile(
    r"^\s*(Chakma(?:\s+Unicode)?|Bangla(?:[\s-]+script)?|Roman(?:ized)?)\s*:\s*(.+)$",
    re.IGNORECASE,
)
_ROLE_PREFIX_RE = re.compile(r"^(?:(?:model|assistant|chakma\s*ai)\s*:\s*)+", re.IGNORECASE)
_ROLE_NEWLINE_RE = re.compile(r"^(?:(?:model|assistant)\s*\n+)+", re.IGNORECASE)
_ROLE_CANDIDATES = ("model:", "model\n", "assistant:", "assistant\n", "chakma ai:")


def _decode_byte_tokens(text: str) -> str:
    def _repl(match: re.Match[str]) -> str:
        raw_bytes = bytes(int(h, 16) for h in re.findall(r"0x([0-9A-Fa-f]{2})", match.group(0)))
        return raw_bytes.decode("utf-8", errors="replace")

    return _BYTE_TOKEN_RE.sub(_repl, text)


def sanitize_reply(raw_text: str, output_script: str = "auto") -> str:
    if not raw_text:
        return ""
    text = _decode_byte_tokens(raw_text)
    text = _SPECIAL_TOKEN_RE.sub("", text)
    text = text.replace("\ufffd", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n").strip()

    text = _ROLE_PREFIX_RE.sub("", text)
    text = _ROLE_NEWLINE_RE.sub("", text).strip()

    lines = text.splitlines()
    labeled: dict[str, str] = {}
    non_empty_lines = [ln for ln in lines if ln.strip()]
    for ln in non_empty_lines:
        m = _SCRIPT_LABEL_RE.match(ln)
        if m:
            key_raw = m.group(1).lower()
            val = m.group(2).strip()
            if key_raw.startswith("chakma"):
                labeled.setdefault("chakma", val)
            elif key_raw.startswith("bangla"):
                labeled.setdefault("bangla", val)
            elif key_raw.startswith("roman"):
                labeled.setdefault("roman", val)

    if len(labeled) >= 2:
        if labeled.get(output_script):
            text = labeled[output_script]
        else:
            for pref in ("chakma", "bangla", "roman"):
                if labeled.get(pref):
                    text = labeled[pref]
                    break
    elif len(non_empty_lines) == 1:
        m = _SCRIPT_LABEL_RE.match(non_empty_lines[0])
        if m:
            text = m.group(2).strip()

    lines = text.splitlines()
    while len(lines) >= 2:
        last = lines[-1].strip()
        m_paren = re.match(r"^\(([^()]+)\)$", last)
        if not m_paren:
            break
        inner = m_paren.group(1)
        prev_text = "\n".join(lines[:-1])
        has_indic_prev = bool(re.search(r"[\U00011100-\U0001114F\u0980-\u09FF]", prev_text))
        if "|" in inner or has_indic_prev:
            lines.pop()
        else:
            break

    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text


class StreamSanitizer:
    """Incrementally sanitize streamed LLM chunks without leaking partial tags or byte tokens."""

    def __init__(self) -> None:
        self._buffer = ""
        self._started = False

    def feed(self, chunk: str) -> str:
        if not chunk:
            return ""
        self._buffer += chunk

        last_lt = self._buffer.rfind("<")
        if last_lt != -1 and self._buffer.find(">", last_lt) == -1:
            ready = self._buffer[:last_lt]
            self._buffer = self._buffer[last_lt:]
        else:
            ready = self._buffer
            self._buffer = ""

        # Hold back trailing <0x..> tokens if they form an incomplete UTF-8 sequence.
        m_tail = _TRAILING_BYTE_TOKEN_RE.search(ready)
        if m_tail:
            tail = m_tail.group(0)
            raw_bytes = bytes(int(h, 16) for h in re.findall(r"0x([0-9A-Fa-f]{2})", tail))
            try:
                codecs.decode(raw_bytes, "utf-8", errors="strict")
            except UnicodeDecodeError as exc:
                if "unexpected end of data" in exc.reason:
                    ready = ready[: m_tail.start()]
                    self._buffer = tail + self._buffer

        cleaned = _decode_byte_tokens(ready)
        cleaned = _SPECIAL_TOKEN_RE.sub("", cleaned).replace("\ufffd", "")
        cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")

        if not self._started:
            stripped = cleaned.lstrip()
            low = stripped.lower()
            if stripped and any(cand.startswith(low) for cand in _ROLE_CANDIDATES):
                self._buffer = ready + self._buffer
                return ""
            cleaned = _ROLE_PREFIX_RE.sub("", stripped)
            cleaned = _ROLE_NEWLINE_RE.sub("", cleaned)
            if cleaned:
                self._started = True

        return cleaned

    def flush(self) -> str:
        if not self._buffer:
            return ""
        rem = self._buffer
        self._buffer = ""
        cleaned = _decode_byte_tokens(rem)
        cleaned = _SPECIAL_TOKEN_RE.sub("", cleaned).replace("\ufffd", "")
        cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")
        if not self._started:
            cleaned = _ROLE_PREFIX_RE.sub("", cleaned.lstrip())
            cleaned = _ROLE_NEWLINE_RE.sub("", cleaned)
            if cleaned:
                self._started = True
        return cleaned
