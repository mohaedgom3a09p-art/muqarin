import re

DIACRITICS = re.compile("[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u08d3-\u08ff]")
TATWEEL = re.compile("\u0640")
ZERO_WIDTH = re.compile("[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")

FOLDS = {
    "\u0622": "\u0627",
    "\u0623": "\u0627",
    "\u0625": "\u0627",
    "\u0671": "\u0627",
    "\u0649": "\u064a",
    "\u0626": "\u064a",
    "\u0624": "\u0648",
    "\u0629": "\u0647",
    "\u06a9": "\u0643",
    "\u06cc": "\u064a",
}

ARABIC_INDIC = "\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669"
EASTERN_ARABIC = "\u06f0\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8\u06f9"

CODE_TOKEN = re.compile(r"[A-Za-z_\u0600-\u06ff][A-Za-z0-9_\u0600-\u06ff]*|\d+(?:\.\d+)?|\S")
WORD = re.compile(r"[^\W_]+", re.UNICODE)


def code_segments(source):
    text = str(source or "")
    segments = []
    buffer = []
    index = 0
    length = len(text)

    def flush():
        if buffer:
            segments.append(("code", "".join(buffer)))
            buffer.clear()

    while index < length:
        character = text[index]
        following = text[index + 1] if index + 1 < length else ""

        if character == "/" and following == "*":
            flush()
            found = text.find("*/", index + 2)
            index = length if found == -1 else found + 2
            continue

        if character == "/" and following == "/":
            flush()
            found = text.find("\n", index)
            index = length if found == -1 else found
            continue

        if character == "#":
            flush()
            found = text.find("\n", index)
            index = length if found == -1 else found
            continue

        if character in ("\"", "'") and text[index:index + 3] == character * 3:
            flush()
            found = text.find(character * 3, index + 3)
            index = length if found == -1 else found + 3
            continue

        if character in ("\"", "'", "`"):
            flush()
            cursor = index + 1
            closed = False
            while cursor < length:
                if text[cursor] == "\\":
                    cursor += 2
                    continue
                if text[cursor] == character:
                    closed = True
                    break
                if character != "`" and text[cursor] == "\n":
                    break
                cursor += 1
            stop = cursor + 1 if closed else cursor
            segments.append(("string", text[index:stop]))
            index = stop
            continue

        buffer.append(character)
        index += 1

    flush()
    return segments


def strip_code_comments(source):
    joined = " ".join(segment if kind == "code" else " " for kind, segment in code_segments(source))
    return re.sub(r"[ \t]+", " ", joined)


def raw_code_tokens(source):
    tokens = []
    for kind, segment in code_segments(source):
        if kind == "string":
            tokens.append(segment)
            continue
        tokens.extend(CODE_TOKEN.findall(segment))
    return tokens


def code_tokens(source):
    tokens = []
    for token in raw_code_tokens(source):
        if token[:1] in ("'", '"', "`"):
            tokens.append("STR")
        elif token[:1].isdigit():
            tokens.append("NUM")
        elif token[:1].isalpha() or token[:1] == "_":
            tokens.append(token.lower())
        else:
            tokens.append(token)
    return tokens


KEYWORDS = {
    "if", "else", "for", "while", "return", "def", "function", "class", "const",
    "let", "var", "import", "from", "in", "of", "try", "except", "catch",
    "finally", "with", "as", "new", "this", "self", "async", "await", "yield",
    "print", "true", "false", "none", "null",
}


def fold_digits(text):
    output = []
    for character in text:
        index = ARABIC_INDIC.find(character)
        if index >= 0:
            output.append(str(index))
            continue
        index = EASTERN_ARABIC.find(character)
        output.append(str(index) if index >= 0 else character)
    return "".join(output)


def fold_arabic(text):
    cleaned = ZERO_WIDTH.sub("", DIACRITICS.sub("", TATWEEL.sub("", fold_digits(str(text or "")))))
    return "".join(FOLDS.get(character, character) for character in cleaned).lower()


def arabic_words(text):
    return [word for word in WORD.findall(fold_arabic(text)) if word]


def canonical_code_tokens(source):
    counts = {}
    output = []
    for token in code_tokens(source):
        plain = token[:1].isalpha() or token[:1] == "_"
        if token in KEYWORDS or token in ("STR", "NUM") or not plain:
            output.append(token)
            continue
        seen = counts.get(token, 0)
        counts[token] = seen + 1
        output.append("ID%d" % min(seen, 40))
    return output


def hash_string(value, seed=2166136261):
    data = value.encode("utf-16-le")
    result = seed & 0xFFFFFFFF
    for index in range(0, len(data), 2):
        result ^= data[index] | (data[index + 1] << 8)
        result = (result * 16777619) & 0xFFFFFFFF
    return result


def shingles(tokens, size):
    if size <= 0:
        raise ValueError("Shingle size must be positive.")
    if len(tokens) < size:
        return ["\u0001".join(tokens)] if tokens else []
    return ["\u0001".join(tokens[index:index + size]) for index in range(len(tokens) - size + 1)]


def winnow(entries, window=4):
    if not entries:
        return []
    if window <= 0:
        raise ValueError("Window must be positive.")
    if len(entries) <= window:
        smallest = min(entry["hash"] for entry in entries)
        return [entry for entry in entries if entry["hash"] == smallest][:1]
    selected = {}
    for start in range(len(entries) - window + 1):
        best = None
        for offset in range(window):
            candidate = entries[start + offset]
            if best is None or candidate["hash"] < best["hash"]:
                best = candidate
        selected[(best["hash"], best["position"])] = best
    return sorted(selected.values(), key=lambda entry: entry["position"])


def fingerprint(tokens, size=3, window=3):
    grams = shingles(tokens, size)
    hashed = [{"hash": hash_string(gram), "position": position, "gram": gram} for position, gram in enumerate(grams)]
    return winnow(hashed, window)


def containment(left, right):
    if not left or not right:
        return 0.0
    shared = len(left & right)
    return shared / min(len(left), len(right))


def jaccard(left, right):
    if not left and not right:
        return 0.0
    union = len(left | right)
    return len(left & right) / union if union else 0.0


def compare(left_tokens, right_tokens, size=3, window=3):
    left = {entry["hash"] for entry in fingerprint(left_tokens, size, window)}
    right = {entry["hash"] for entry in fingerprint(right_tokens, size, window)}
    return {
        "jaccard": round(jaccard(left, right), 4),
        "containment": round(containment(left, right), 4),
        "shared": len(left & right),
        "left_size": len(left),
        "right_size": len(right),
    }


def verdict(score):
    if score >= 0.95:
        return {"band": "identical", "label": "متطابق", "weight": 4}
    if score >= 0.85:
        return {"band": "identical", "label": "شبه متطابق", "weight": 4}
    if score >= 0.6:
        return {"band": "copy", "label": "نسخ واضح", "weight": 3}
    if score >= 0.35:
        return {"band": "suspicious", "label": "فيه تشابه", "weight": 2}
    if score >= 0.15:
        return {"band": "low", "label": "تشابه بسيط", "weight": 1}
    return {"band": "clean", "label": "مستقل", "weight": 0}


def matched_runs(left_tokens, right_tokens, minimum=4, limit=6, display=None):
    index = {}
    for position in range(len(right_tokens) - minimum + 1):
        key = "\u0001".join(right_tokens[position:position + minimum])
        index.setdefault(key, []).append(position)
    runs = []
    cursor = 0
    while cursor + minimum <= len(left_tokens) and len(runs) < limit:
        key = "\u0001".join(left_tokens[cursor:cursor + minimum])
        candidates = index.get(key)
        if not candidates:
            cursor += 1
            continue
        target = candidates[0]
        length = minimum
        while (
            cursor + length < len(left_tokens)
            and target + length < len(right_tokens)
            and left_tokens[cursor + length] == right_tokens[target + length]
        ):
            length += 1
        source = display if display else left_tokens
        runs.append(
            {
                "left_start": cursor,
                "right_start": target,
                "length": length,
                "text": " ".join(source[cursor:cursor + min(length, 40)]),
            }
        )
        cursor += length
    return runs


def compare_all(documents, size=3, window=3):
    pairs = []
    for left in range(len(documents)):
        for right in range(left + 1, len(documents)):
            result = compare(documents[left]["tokens"], documents[right]["tokens"], size, window)
            pairs.append(
                {
                    "left": documents[left]["name"],
                    "right": documents[right]["name"],
                    **result,
                    **verdict(result["containment"]),
                }
            )
    return sorted(pairs, key=lambda pair: pair["containment"], reverse=True)
