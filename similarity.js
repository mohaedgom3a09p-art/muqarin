import { fingerprint } from "./fingerprint.js";

export function jaccard(left, right) {
  if (left.size === 0 && right.size === 0) return 0;
  let shared = 0;
  for (const value of left) {
    if (right.has(value)) shared += 1;
  }
  return shared / (left.size + right.size - shared);
}

export function containment(left, right) {
  if (left.size === 0 || right.size === 0) return 0;
  let shared = 0;
  for (const value of left) {
    if (right.has(value)) shared += 1;
  }
  return shared / Math.min(left.size, right.size);
}

export function overlap(left, right) {
  let shared = 0;
  for (const value of left) {
    if (right.has(value)) shared += 1;
  }
  return shared;
}

export function compare(leftTokens, rightTokens, options = {}) {
  const left = fingerprint(leftTokens, options);
  const right = fingerprint(rightTokens, options);
  const leftSet = new Set(left.map((entry) => entry.hash));
  const rightSet = new Set(right.map((entry) => entry.hash));
  const shared = overlap(leftSet, rightSet);
  return {
    jaccard: Number(jaccard(leftSet, rightSet).toFixed(4)),
    containment: Number(containment(leftSet, rightSet).toFixed(4)),
    shared,
    leftSize: leftSet.size,
    rightSize: rightSet.size,
  };
}

export function verdict(score) {
  if (score >= 0.95) return { band: "identical", label: "متطابق", weight: 4 };
  if (score >= 0.85) return { band: "identical", label: "شبه متطابق", weight: 4 };
  if (score >= 0.6) return { band: "copy", label: "نسخ واضح", weight: 3 };
  if (score >= 0.35) return { band: "suspicious", label: "فيه تشابه", weight: 2 };
  if (score >= 0.15) return { band: "low", label: "تشابه بسيط", weight: 1 };
  return { band: "clean", label: "مستقل", weight: 0 };
}

export function compareAll(documents, options = {}) {
  const pairs = [];
  for (let left = 0; left < documents.length; left += 1) {
    for (let right = left + 1; right < documents.length; right += 1) {
      const result = compare(documents[left].tokens, documents[right].tokens, options);
      pairs.push({
        left: documents[left].id,
        right: documents[right].id,
        leftName: documents[left].name,
        rightName: documents[right].name,
        ...result,
        ...verdict(result.containment),
      });
    }
  }
  return pairs.sort((left, right) => right.containment - left.containment);
}

export function matchedRuns(leftTokens, rightTokens, minimum = 4, limit = 6, displayTokens = null) {
  const index = new Map();
  for (let position = 0; position + minimum <= rightTokens.length; position += 1) {
    const key = rightTokens.slice(position, position + minimum).join("\u0001");
    if (!index.has(key)) index.set(key, []);
    index.get(key).push(position);
  }
  const runs = [];
  let cursor = 0;
  while (cursor + minimum <= leftTokens.length && runs.length < limit) {
    const key = leftTokens.slice(cursor, cursor + minimum).join("\u0001");
    const candidates = index.get(key);
    if (!candidates || candidates.length === 0) {
      cursor += 1;
      continue;
    }
    const target = candidates[0];
    let length = minimum;
    while (
      cursor + length < leftTokens.length &&
      target + length < rightTokens.length &&
      leftTokens[cursor + length] === rightTokens[target + length]
    ) {
      length += 1;
    }
    runs.push({
      leftStart: cursor,
      rightStart: target,
      length,
      text: (displayTokens || leftTokens).slice(cursor, cursor + Math.min(length, 40)).join(" "),
    });
    cursor += length;
  }
  return runs;
}
