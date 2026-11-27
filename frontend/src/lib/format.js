export const API_BASE = import.meta.env.VITE_API_BASE || '';

export function cleanReplyText(raw) {
  let text = String(raw || '');
  text = text.replace(
    /<start_of_turn>(?:\s*(?:model|user|system))?|<\/?end_of_turn>|<(?:bos|eos|pad)>|<\|(?:eot_id|im_end|endoftext)\|>|<\|im_start\|>(?:\s*(?:assistant|user|system))?/gi,
    ''
  );
  text = text.replace(/\ufffd/g, '');
  text = text.replace(/^(?:(?:model|assistant|chakma\s*ai)\s*:\s*)+/i, '');
  text = text.replace(/^(?:(?:model|assistant)\s*\n+)+/i, '');
  text = text.replace(/\n{3,}/g, '\n\n').trim();
  return text;
}

export function splitFormattedSegments(text) {
  // Split into plain text, **bold**, `code`, and Chakma Unicode runs safely without innerHTML
  const tokenRe = /(`[^`\n]+`|\*\*[^*\n]+\*\*|[\u{11100}-\u{1114F}]+)/gu;
  const parts = [];
  let lastIndex = 0;
  let match;
  while ((match = tokenRe.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parts.push({ type: 'text', value: text.slice(lastIndex, match.index) });
    }
    const token = match[0];
    if (token.startsWith('`') && token.endsWith('`')) {
      parts.push({ type: 'code', value: token.slice(1, -1) });
    } else if (token.startsWith('**') && token.endsWith('**')) {
      parts.push({ type: 'bold', value: token.slice(2, -2) });
    } else {
      parts.push({ type: 'chakma', value: token });
    }
    lastIndex = tokenRe.lastIndex;
  }
  if (lastIndex < text.length) {
    parts.push({ type: 'text', value: text.slice(lastIndex) });
  }
  return parts;
}
