from __future__ import annotations

from typing import Any

SYSTEM_PROMPT = (
    "You are Chakma AI (𑄌𑄋𑄴𑄟 𑄃𑄬𑄃𑄭), a friendly assistant fluent in pure Chakma (ccp), "
    "Bangla, and English. You understand original Chakma Unicode script, Bangla-script Chakma, "
    "Romanized Chakma, Bangla, and English. Use authentic Chakma vocabulary and verb endings "
    "over Standard Bangla when speaking Chakma. Keep replies natural, warm, and concise, and "
    "output ONLY the clean reply text — never include labels like 'Chakma:', 'Bangla script:', "
    "'Romanized:', 'EN:', 'BN:', corpus references, or template tokens."
)

SCRIPT_INSTRUCTIONS: dict[str, str] = {
    "auto": "Reply naturally and concisely in pure Chakma without script labels or parenthetical transliterations.",
    "clean": "Reply naturally and concisely in pure Chakma without script labels or parenthetical transliterations.",
    "all": "Reply naturally and concisely in pure Chakma without script labels or parenthetical transliterations.",
    "chakma": "Reply concisely in original Chakma Unicode script (𑄌𑄋𑄴𑄟) only, with no labels.",
    "bangla": "Reply concisely in Bangla-script Chakma only, with no labels.",
    "roman": "Reply concisely in Romanized Chakma only, with no labels.",
}


def build_rag_context(hits: list[dict[str, Any]], feedback: list[dict[str, Any]]) -> str:
    lines = ["Reference pure Chakma vocabulary/examples from amlan107 dataset:"]
    for h in hits[:5]:
        lines.append(
            f"- EN: {h['en']} | BN: {h['bn']} | Chakma: {h['ccp']} | Bangla-script: {h['ccp_bn']} | Roman: {h['ccp_roman']}"
        )
    if feedback:
        lines.append("\nUser-verified pure Chakma corrections (highest priority):")
        for fb in feedback[-5:]:
            lines.append(
                f"- User: {fb['user_message']} -> Pure Chakma: {fb['ccp']} ({fb['ccp_bn']} / {fb['ccp_roman']})"
            )
    return "\n".join(lines)


def build_messages(
    message: str,
    history: list[dict[str, str]],
    output_script: str,
    hits: list[dict[str, Any]],
    feedback: list[dict[str, Any]],
) -> list[dict[str, str]]:
    rag_context = build_rag_context(hits, feedback)
    script_instruction = SCRIPT_INSTRUCTIONS.get(
        output_script,
        "Reply naturally and concisely without script labels.",
    )
    messages: list[dict[str, str]] = [
        {"role": "system", "content": f"{SYSTEM_PROMPT}\n{script_instruction}\n\n{rag_context}"}
    ]
    for turn in history[-6:]:
        role = turn.get("role")
        content = turn.get("content")
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": message})
    return messages
