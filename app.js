import { arabicWords, canonicalCodeTokens, rawCodeTokens } from "./normalize.js";
import { compareAll, matchedRuns } from "./similarity.js";
import { CODE_SAMPLES, TEXT_SAMPLES } from "./samples.js";

const state = {
  mode: "text",
  documents: [],
  pairs: [],
};

const byId = (id) => document.getElementById(id);
let toastTimer = null;

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function toast(message) {
  const node = byId("toast");
  node.textContent = message;
  node.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => node.classList.remove("show"), 2400);
}

function setStatus(text, mode) {
  const node = byId("status");
  node.textContent = text;
  node.className = `status ${mode || ""}`;
}

function tokensFor(text) {
  return state.mode === "code" ? canonicalCodeTokens(text) : arabicWords(text);
}

function displayFor(text) {
  if (state.mode !== "code") return arabicWords(text);
  return rawCodeTokens(text).map((token) => (token.length > 42 ? `${token.slice(0, 40)}…` : token));
}

function renderDocuments() {
  byId("count").textContent = `${state.documents.length} ملف`;
  const container = byId("documents");
  container.innerHTML = state.documents
    .map(
      (doc) => `
      <div class="doc">
        <span>${escapeHtml(doc.name)}</span>
        <span class="meta">${doc.tokens.length} كلمة</span>
      </div>`
    )
    .join("");
  byId("run").disabled = state.documents.length < 2;
}

function addDocument(name, text) {
  const tokens = tokensFor(text);
  if (tokens.length === 0) {
    toast("النص ده فاضي أو قصير جداً");
    return;
  }
  state.documents = [
    ...state.documents,
    { id: `${Date.now()}-${state.documents.length}`, name, text, tokens, display: displayFor(text) },
  ];
  renderDocuments();
}

function rebuildTokens() {
  state.documents = state.documents.map((doc) => ({
    ...doc,
    tokens: tokensFor(doc.text),
    display: displayFor(doc.text),
  }));
}

function colorFor(band) {
  if (band === "identical" || band === "copy") return "#fb7185";
  if (band === "suspicious") return "#fbbf24";
  return "#4ade80";
}

function renderPairs() {
  const container = byId("pairs");
  byId("results").hidden = false;
  byId("pairCount").textContent = `${state.pairs.length} زوج`;
  const strong = state.pairs.filter((pair) => pair.containment >= 0.15);
  const weak = state.pairs.filter((pair) => pair.containment < 0.15);
  const top = state.pairs[0];

  const headline = top && top.containment >= 0.15
    ? `أعلى تشابه ${Math.round(top.containment * 100)}%<div class="verdict-pair" dir="auto">${escapeHtml(top.leftName)} ↔ ${escapeHtml(top.rightName)}</div>`
    : "مفيش تشابه واضح بين أي زوج";

  container.innerHTML = `
    <div class="verdict ${top && top.containment >= 0.15 ? "has" : ""}">${headline}</div>
    ${strong.map(pairCard).join("")}
    ${
      weak.length
        ? `<div class="clean">${weak
            .map(
              (pair) =>
                `<div class="clean-row"><span dir="auto"><bdi>${escapeHtml(pair.leftName)}</bdi> ↔ <bdi>${escapeHtml(pair.rightName)}</bdi></span><span class="meta">${Math.round(pair.containment * 100)}% · ${escapeHtml(pair.label)}</span></div>`
            )
            .join("")}</div>`
        : ""
    }`;
  byId("results").scrollIntoView({ behavior: "smooth", block: "start" });
}

function pairCard(pair) {
  const percent = Math.round(pair.containment * 100);
  const leftDoc = state.documents.find((doc) => doc.id === pair.left);
  const rightDoc = state.documents.find((doc) => doc.id === pair.right);
  const runs = matchedRuns(
    leftDoc.tokens,
    rightDoc.tokens,
    state.mode === "code" ? 3 : 4,
    3,
    leftDoc.display
  );
  return `
      <div class="pair ${pair.band}">
        <div class="pair-head">
          <span class="pair-names" dir="auto"><bdi>${escapeHtml(pair.leftName)}</bdi> ↔ <bdi>${escapeHtml(pair.rightName)}</bdi></span>
          <span class="pair-score" style="color:${colorFor(pair.band)}">${percent}%</span>
        </div>
        <div class="bar"><span style="width:${percent}%; background:${colorFor(pair.band)}"></span></div>
        <div class="pair-head">
          <span class="badge ${pair.band}">${pair.label}</span>
          <span class="meta" style="font-size:11.5px;color:var(--faint)">${pair.shared} مقطع مشترك</span>
        </div>
        ${
          runs.length
            ? `<div class="runs">${runs
                .map((run) => `<div class="run"><b>${run.length} كلمة</b> · <bdi>${escapeHtml(run.text)}</bdi></div>`)
                .join("")}</div>`
            : ""
        }
      </div>`;
}

function run() {
  if (state.documents.length < 2) return;
  const options = state.mode === "code" ? { size: 4, window: 3 } : { size: 3, window: 3 };
  state.pairs = compareAll(state.documents, options);
  setStatus("خلصت المقارنة", "done");
  renderPairs();
}

function setMode(mode) {
  state.mode = mode;
  byId("tabText").classList.toggle("active", mode === "text");
  byId("tabCode").classList.toggle("active", mode === "code");
  byId("paste").placeholder =
    mode === "code" ? "أو الصق كود هنا واضغط إضافة" : "أو الصق نص هنا واضغط إضافة";
  byId("files").setAttribute("accept", mode === "code" ? ".py,.js,.ts,.java,.c,.cpp,.txt" : ".txt,.md");
  rebuildTokens();
  renderDocuments();
  byId("results").hidden = true;
}

function wire() {
  byId("tabText").addEventListener("click", () => setMode("text"));
  byId("tabCode").addEventListener("click", () => setMode("code"));

  byId("pick").addEventListener("click", () => byId("files").click());
  byId("files").addEventListener("change", async (event) => {
    for (const file of [...event.target.files]) {
      addDocument(file.name, await file.text());
    }
    event.target.value = "";
  });

  byId("addPaste").addEventListener("click", () => {
    const text = byId("paste").value;
    if (!text.trim()) {
      toast("الصق نص الأول");
      return;
    }
    addDocument(`نص ${state.documents.length + 1}`, text);
    byId("paste").value = "";
  });

  byId("sample").addEventListener("click", () => {
    state.documents = [];
    const samples = state.mode === "code" ? CODE_SAMPLES : TEXT_SAMPLES;
    for (const sample of samples) addDocument(sample.name, sample.text);
    byId("results").hidden = true;
    setStatus("مثال جاهز", "done");
  });

  byId("clear").addEventListener("click", () => {
    state.documents = [];
    state.pairs = [];
    renderDocuments();
    byId("results").hidden = true;
    setStatus("جاهز", "");
  });

  byId("run").addEventListener("click", run);
}

async function registerServiceWorker() {
  if (!("serviceWorker" in navigator)) return;
  try {
    await navigator.serviceWorker.register("./sw.js", { scope: "./" });
  } catch (error) {
    toast("بيشتغل عادي، بس مش هيتحفظ للاستخدام أوفلاين");
  }
}

function boot() {
  wire();
  renderDocuments();
  registerServiceWorker();
}

boot();
