import assert from "node:assert/strict";
import { test } from "node:test";

import { arabicWords, canonicalCodeTokens, codeTokens, foldArabic, stripCodeComments } from "../normalize.js";
import { fingerprint, fingerprintSet, hashString, shingles, winnow } from "../fingerprint.js";
import { compare, compareAll, containment, jaccard, matchedRuns, verdict } from "../similarity.js";

const ESSAY_A = "الشبكات هي أساس الاتصال بين الأجهزة. البروتوكول يحدد طريقة تبادل البيانات بين الطرفين، وكل جهاز له عنوان خاص.";
const ESSAY_B = "الشبكات أساس الاتصال بين الاجهزه. البروتوكول بيحدد طريقه تبادل البيانات بين الطرفين وكل جهاز له عنوان خاص.";
const ESSAY_C = "قواعد البيانات بتنظم تخزين المعلومات في جداول، والاستعلامات بتسحب اللي انت عايزه بسرعة.";

test("foldArabic removes diacritics and folds letters", () => {
  assert.equal(foldArabic("مُحَاضَرَة"), "محاضره");
  assert.equal(foldArabic("أحمد"), "احمد");
  assert.equal(foldArabic("مصطفى"), "مصطفي");
});

test("arabicWords drops punctuation", () => {
  assert.deepEqual(arabicWords("الشبكات، هي: أساس!"), ["الشبكات", "هي", "اساس"]);
});

test("stripCodeComments removes all three comment styles", () => {
  const source = "let a = 1; // تعليق\n/* كتلة */\n# بايثون\nlet b = 2;";
  const cleaned = stripCodeComments(source);
  assert.equal(cleaned.includes("تعليق"), false);
  assert.equal(cleaned.includes("كتلة"), false);
  assert.equal(cleaned.includes("بايثون"), false);
  assert.equal(cleaned.includes("let a = 1"), true);
});

test("codeTokens keeps strings as one marker and numbers as NUM", () => {
  const tokens = codeTokens('const name = "أحمد"; const age = 42;');
  assert.ok(tokens.includes("STR"));
  assert.ok(tokens.includes("NUM"));
  assert.ok(tokens.includes("const"));
});

test("canonicalCodeTokens renames identifiers consistently", () => {
  const left = canonicalCodeTokens("let total = 0; total = total + 1;");
  const right = canonicalCodeTokens("let sum = 0; sum = sum + 1;");
  assert.deepEqual(left, right);
});

test("canonicalCodeTokens keeps keywords", () => {
  const tokens = canonicalCodeTokens("if (x) { return x; }");
  assert.ok(tokens.includes("if"));
  assert.ok(tokens.includes("return"));
});

test("hashString is stable", () => {
  assert.equal(hashString("abc"), hashString("abc"));
  assert.notEqual(hashString("abc"), hashString("abd"));
});

test("shingles produces overlapping windows", () => {
  assert.deepEqual(shingles([1, 2, 3, 4], 2), ["1\u00012", "2\u00013", "3\u00014"]);
});

test("shingles handles short input", () => {
  assert.deepEqual(shingles([1, 2], 5), ["1\u00012"]);
  assert.deepEqual(shingles([], 5), []);
});

test("winnow keeps a stable subset", () => {
  const grams = [
    { hash: 5, position: 0 },
    { hash: 2, position: 1 },
    { hash: 9, position: 2 },
    { hash: 1, position: 3 },
    { hash: 7, position: 4 },
  ];
  const selected = winnow(grams, 3);
  assert.ok(selected.length <= grams.length);
  assert.ok(selected.some((entry) => entry.hash === 1));
});

test("fingerprint of a document is smaller than its shingles", () => {
  const tokens = arabicWords(ESSAY_A);
  const prints = fingerprint(tokens, { size: 3, window: 3 });
  assert.ok(prints.length > 0);
  assert.ok(prints.length <= shingles(tokens, 3).length);
});

test("jaccard of identical sets is one", () => {
  assert.equal(jaccard(new Set([1, 2, 3]), new Set([1, 2, 3])), 1);
});

test("jaccard of disjoint sets is zero", () => {
  assert.equal(jaccard(new Set([1, 2]), new Set([3, 4])), 0);
});

test("containment catches a document copied into a longer one", () => {
  const small = new Set([1, 2, 3]);
  const large = new Set([1, 2, 3, 4, 5, 6]);
  assert.equal(containment(small, large), 1);
  assert.ok(jaccard(small, large) < 1);
});

test("a lightly edited copy still scores high", () => {
  const result = compare(arabicWords(ESSAY_A), arabicWords(ESSAY_B), { size: 3, window: 3 });
  assert.ok(result.containment > 0.6, `expected a high score, got ${result.containment}`);
});

test("an unrelated essay scores low", () => {
  const result = compare(arabicWords(ESSAY_A), arabicWords(ESSAY_C), { size: 3, window: 3 });
  assert.ok(result.containment < 0.3, `expected a low score, got ${result.containment}`);
});

test("copied code with renamed variables still matches", () => {
  const left = "function total(items) { let sum = 0; for (const item of items) { sum += item.price; } return sum; }";
  const right = "function amount(rows) { let acc = 0; for (const row of rows) { acc += row.cost; } return acc; }";
  const result = compare(canonicalCodeTokens(left), canonicalCodeTokens(right), { size: 4, window: 3 });
  assert.ok(result.containment > 0.5, `expected a high score, got ${result.containment}`);
});

test("different code does not match", () => {
  const left = "function total(items) { let sum = 0; for (const item of items) { sum += item.price; } return sum; }";
  const right = "class Tree { constructor() { this.root = null; } insert(value) { if (!this.root) { this.root = value; } } }";
  const result = compare(canonicalCodeTokens(left), canonicalCodeTokens(right), { size: 4, window: 3 });
  assert.ok(result.containment < 0.4);
});

test("verdict bands map to scores", () => {
  assert.equal(verdict(0.95).band, "identical");
  assert.equal(verdict(0.7).band, "copy");
  assert.equal(verdict(0.4).band, "suspicious");
  assert.equal(verdict(0.2).band, "low");
  assert.equal(verdict(0.05).band, "clean");
});

test("compareAll ranks the most similar pair first", () => {
  const documents = [
    { id: "a", name: "أ", tokens: arabicWords(ESSAY_A) },
    { id: "b", name: "ب", tokens: arabicWords(ESSAY_B) },
    { id: "c", name: "ج", tokens: arabicWords(ESSAY_C) },
  ];
  const pairs = compareAll(documents, { size: 3, window: 3 });
  assert.equal(pairs.length, 3);
  assert.equal(pairs[0].left, "a");
  assert.equal(pairs[0].right, "b");
});

test("matchedRuns finds a shared passage", () => {
  const left = "مقدمة الشبكات هي اساس الاتصال بين الاجهزة على الشبكة";
  const right = "الشبكات هي اساس الاتصال بين الاجهزة";
  const runs = matchedRuns(arabicWords(left), arabicWords(right), 3);
  assert.ok(runs.length > 0);
  assert.ok(runs[0].length >= 3);
});

test("matchedRuns returns nothing for unrelated text", () => {
  const runs = matchedRuns(arabicWords(ESSAY_A), arabicWords(ESSAY_C), 3);
  assert.deepEqual(runs, []);
});

test("an empty document does not break comparison", () => {
  const result = compare([], arabicWords(ESSAY_A));
  assert.equal(result.containment, 0);
  assert.equal(result.shared, 0);
});
