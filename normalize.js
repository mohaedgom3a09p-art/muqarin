const DIACRITICS = /[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u08D3-\u08FF]/g;
const TATWEEL = /\u0640/g;
const ZERO_WIDTH = /[\u200B-\u200F\u202A-\u202E\u2066-\u2069\uFEFF]/g;

const FOLDS = new Map([
  ["\u0622", "\u0627"],
  ["\u0623", "\u0627"],
  ["\u0625", "\u0627"],
  ["\u0671", "\u0627"],
  ["\u0649", "\u064A"],
  ["\u0626", "\u064A"],
  ["\u0624", "\u0648"],
  ["\u0629", "\u0647"],
  ["\u06A9", "\u0643"],
  ["\u06CC", "\u064A"],
]);

const ARABIC_INDIC = "٠١٢٣٤٥٦٧٨٩";
const EASTERN_ARABIC = "۰۱۲۳۴۵۶۷۸۹";

export function foldDigits(text) {
  let output = "";
  for (const character of text) {
    const arabic = ARABIC_INDIC.indexOf(character);
    if (arabic >= 0) {
      output += String(arabic);
      continue;
    }
    const eastern = EASTERN_ARABIC.indexOf(character);
    output += eastern >= 0 ? String(eastern) : character;
  }
  return output;
}

export function foldArabic(text) {
  const cleaned = foldDigits(String(text ?? ""))
    .replace(ZERO_WIDTH, "")
    .replace(DIACRITICS, "")
    .replace(TATWEEL, "");
  let output = "";
  for (const character of cleaned) {
    output += FOLDS.get(character) || character;
  }
  return output.toLowerCase();
}

export function arabicWords(text) {
  return foldArabic(text)
    .replace(/[^\p{L}\p{N}]+/gu, " ")
    .trim()
    .split(/\s+/)
    .filter(Boolean);
}

const CODE_TOKEN = /[A-Za-z_\u0600-\u06FF][A-Za-z0-9_\u0600-\u06FF]*|\d+(?:\.\d+)?|[^\s]/g;

export function codeSegments(source) {
  const text = String(source ?? "");
  const segments = [];
  let buffer = "";
  let index = 0;

  const flush = () => {
    if (buffer) {
      segments.push({ type: "code", text: buffer });
      buffer = "";
    }
  };

  const skipTo = (marker, from) => {
    const found = text.indexOf(marker, from);
    return found === -1 ? text.length : found + marker.length;
  };

  while (index < text.length) {
    const character = text[index];
    const next = text[index + 1];

    if (character === "/" && next === "*") {
      flush();
      index = skipTo("*/", index + 2);
      continue;
    }

    if (character === "/" && next === "/") {
      flush();
      const end = text.indexOf("\n", index);
      index = end === -1 ? text.length : end;
      continue;
    }

    if (character === "#") {
      flush();
      const end = text.indexOf("\n", index);
      index = end === -1 ? text.length : end;
      continue;
    }

    const triple = character === '"' || character === "'" ? character.repeat(3) : null;
    if (triple && text.startsWith(triple, index)) {
      flush();
      index = skipTo(triple, index + 3);
      continue;
    }

    if (character === '"' || character === "'" || character === "`") {
      flush();
      let cursor = index + 1;
      let closed = false;
      while (cursor < text.length) {
        if (text[cursor] === "\\") {
          cursor += 2;
          continue;
        }
        if (text[cursor] === character) {
          closed = true;
          break;
        }
        if (character !== "`" && text[cursor] === "\n") break;
        cursor += 1;
      }
      segments.push({ type: "string", text: text.slice(index, closed ? cursor + 1 : cursor) });
      index = closed ? cursor + 1 : cursor;
      continue;
    }

    buffer += character;
    index += 1;
  }

  flush();
  return segments;
}

export function stripCodeComments(source) {
  return codeSegments(source)
    .map((segment) => (segment.type === "code" ? segment.text : " "))
    .join(" ")
    .replace(/[ \t]+/g, " ");
}

export function rawCodeTokens(source) {
  const tokens = [];
  for (const segment of codeSegments(source)) {
    if (segment.type === "string") {
      tokens.push(segment.text);
      continue;
    }
    for (const token of segment.text.match(CODE_TOKEN) || []) tokens.push(token);
  }
  return tokens;
}

export function codeTokens(source) {
  return rawCodeTokens(source).map((token) => {
    if (/^["'`]/.test(token)) return "STR";
    if (/^\d/.test(token)) return "NUM";
    if (/^[A-Za-z_\u0600-\u06FF]/.test(token)) return token.toLowerCase();
    return token;
  });
}

export function canonicalCodeTokens(source) {
  const tokens = codeTokens(source);
  const keywords = new Set([
    "if",
    "else",
    "for",
    "while",
    "return",
    "def",
    "function",
    "class",
    "const",
    "let",
    "var",
    "import",
    "from",
    "in",
    "of",
    "try",
    "except",
    "catch",
    "finally",
    "with",
    "as",
    "new",
    "this",
    "self",
    "async",
    "await",
    "yield",
    "print",
    "true",
    "false",
    "none",
    "null",
  ]);
  const counts = new Map();
  return tokens.map((token) => {
    if (keywords.has(token) || token === "STR" || token === "NUM" || !/^[a-z\u0600-\u06FF]/.test(token)) {
      return token;
    }
    const seen = counts.get(token) || 0;
    counts.set(token, seen + 1);
    return `ID${Math.min(seen, 40)}`;
  });
}
