from __future__ import annotations

from chakma_api.services.sanitizer import StreamSanitizer, sanitize_reply


def test_strips_leaked_template_tokens_and_role_prefixes() -> None:
    raw = "model\n<start_of_turn>model\nমুই খুব গম। তুই খি?<end_of_turn><eos>\ufffd"
    assert sanitize_reply(raw) == "মুই খুব গম। তুই খি?"

    raw_chatml = "assistant: Hello! I can help you.<|im_end|><|eot_id|>"
    assert sanitize_reply(raw_chatml) == "Hello! I can help you."


def test_decodes_byte_fallback_tokens_to_chakma_unicode() -> None:
    raw = (
        "<0xF0><0x91><0x84><0x96><0xF0><0x91><0x84><0xAA>"
        "<0xF0><0x91><0x84><0x83><0xF0><0x91><0x84><0xA8>?"
    )
    assert sanitize_reply(raw) == "𑄖𑄪𑄃𑄨?"


def test_extracts_clean_text_from_multiscript_label_blocks() -> None:
    raw = (
        "Chakma: 𑄟𑄪𑄃𑄨 𑄈𑄪𑄎𑄨।\n"
        "Bangla script: মুই খুজি।\n"
        "Romanized: mui khuji."
    )
    assert sanitize_reply(raw, "auto") == "𑄟𑄪𑄃𑄨 𑄈𑄪𑄎𑄨।"
    assert sanitize_reply(raw, "bangla") == "মুই খুজি।"
    assert sanitize_reply(raw, "roman") == "mui khuji."


def test_strips_trailing_script_echo_but_keeps_genuine_multiline_replies() -> None:
    echo_reply = "𑄖𑄧 𑄚𑄟𑄴 𑄃𑄚𑄴 𑄈𑄨?\n(ত নাম আন খি?)"
    assert sanitize_reply(echo_reply) == "𑄖𑄧 𑄚𑄟𑄴 𑄃𑄚𑄴 𑄈𑄨?"

    multiline_english = "Line one of explanation.\n\nLine two with details (important note)."
    assert sanitize_reply(multiline_english) == multiline_english


def test_stream_sanitizer_strips_split_tags_and_decodes_split_bytes() -> None:
    sanitizer = StreamSanitizer()
    chunks = ["মুই <end_", "of_turn>", "<0xF0><0x91>", "<0x84><0x8C>"]
    emitted = [sanitizer.feed(c) for c in chunks]
    tail = sanitizer.flush()
    full = "".join(emitted) + tail
    assert "<" not in full
    assert ">" not in full
    assert full == "মুই 𑄌"
