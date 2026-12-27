export function hashString(value, seed = 2166136261) {
  let hash = seed >>> 0;
  for (let index = 0; index < value.length; index += 1) {
    hash ^= value.charCodeAt(index);
    hash = Math.imul(hash, 16777619) >>> 0;
  }
  return hash >>> 0;
}

export function shingles(tokens, size) {
  if (size <= 0) throw new Error("Shingle size must be positive.");
  if (tokens.length < size) {
    return tokens.length ? [tokens.join("\u0001")] : [];
  }
  const output = [];
  for (let index = 0; index + size <= tokens.length; index += 1) {
    output.push(tokens.slice(index, index + size).join("\u0001"));
  }
  return output;
}

export function winnow(fingerprints, window = 4) {
  if (fingerprints.length === 0) return [];
  if (window <= 0) throw new Error("Window must be positive.");
  if (fingerprints.length <= window) {
    const smallest = Math.min(...fingerprints.map((entry) => entry.hash));
    return fingerprints.filter((entry) => entry.hash === smallest).slice(0, 1);
  }
  const selected = new Map();
  for (let start = 0; start + window <= fingerprints.length; start += 1) {
    let best = null;
    for (let offset = 0; offset < window; offset += 1) {
      const candidate = fingerprints[start + offset];
      if (best === null || candidate.hash < best.hash) best = candidate;
    }
    selected.set(`${best.hash}:${best.position}`, best);
  }
  return [...selected.values()].sort((left, right) => left.position - right.position);
}

export function fingerprint(tokens, options = {}) {
  const size = options.size ?? 5;
  const window = options.window ?? 4;
  const grams = shingles(tokens, size);
  const hashed = grams.map((gram, position) => ({ hash: hashString(gram), position, gram }));
  return winnow(hashed, window);
}

export function fingerprintSet(tokens, options = {}) {
  return new Set(fingerprint(tokens, options).map((entry) => entry.hash));
}
