"use strict";

const byId = id => document.getElementById(id);
const endpoint = byId("endpoint");
const chapter = byId("chapter");
const verse = byId("verse");
const requestUrl = byId("request-url");
const statusLine = byId("request-status");
const code = byId("code");
const siteUrl = "https://vedicscriptures.github.io/";
const apiBase = location.protocol === "file:" ? siteUrl : new URL("./", location.href);
const endpointLinks = {
  "#get-slokchsl": "slok",
  "#get-chapters": "chapters",
  "#get-chapterch": "chapter",
};
let chapters = [];
let responseText = "";
let view = "response";
let requestId = 0;

function route() {
  if (endpoint.value === "chapters") return "chapters/index.json";
  const number = chapter.value || 1;
  if (endpoint.value === "chapter") return `chapter/${number}/index.json`;
  return `slok/${number}/${verse.value || 1}/index.json`;
}

function renderCode() {
  const sample = `const response = await fetch(\n  "${siteUrl}${route()}"\n);\nconst data = await response.json();\nconsole.log(data);`;
  code.textContent = view === "js" ? sample : responseText;
  byId("response-view").setAttribute("aria-pressed", String(view === "response"));
  byId("js-view").setAttribute("aria-pressed", String(view === "js"));
  byId("copy").textContent = "Copy";
}

function showRoute() {
  byId("chapter-field").hidden = endpoint.value === "chapters";
  byId("verse-field").hidden = endpoint.value !== "slok";
  requestUrl.href = new URL(route(), apiBase);
  requestUrl.textContent = "/" + route();
  renderCode();
}

function setVerses() {
  const selected = chapters.find(item => item.chapter_number === Number(chapter.value));
  verse.replaceChildren();
  if (!selected) return;
  for (let n = 1; n <= selected.verses_count; n++) verse.add(new Option(n, n));
  const closing = selected.verses_count + 1;
  verse.add(new Option(`${closing} · Colophon`, closing));
}

async function getJson(path) {
  const result = await fetch(new URL(path, apiBase));
  if (!result.ok) throw new Error(`HTTP ${result.status}`);
  return result.json();
}

async function runRequest() {
  const current = ++requestId;
  responseText = "Loading…";
  showRoute();
  statusLine.textContent = "Request in progress";
  try {
    // Load chapter metadata once to populate the selectors. A failed load is retried.
    if (!chapters.length) {
      const list = await getJson("chapters/index.json");
      if (current !== requestId) return;
      chapters = list;
      for (const item of chapters) {
        chapter.add(new Option(`${item.chapter_number} · ${item.translation}`, item.chapter_number));
      }
      setVerses();
      showRoute();
      if (endpoint.value === "chapters") {
        responseText = JSON.stringify(list, null, 2);
        statusLine.textContent = "200 OK · application/json";
        renderCode();
        return;
      }
    }
    const data = await getJson(route());
    if (current !== requestId) return;
    responseText = JSON.stringify(data, null, 2);
    statusLine.textContent = "200 OK · application/json";
  } catch (error) {
    if (current !== requestId) return;
    responseText = "Could not load this request. Use Run request to try again.";
    statusLine.textContent = error.message;
  }
  renderCode();
}

function selectDeepLink() {
  // Preserve bookmarks to the examples and output headings on the old reference page.
  const example = location.hash.match(/^#(example-json-fetch|output)(?:-([12]))?$/);
  const selected = example
    ? ["slok", "chapters", "chapter"][Number(example[2] || 0)]
    : endpointLinks[location.hash];
  if (selected) {
    endpoint.value = selected;
    view = example?.[1] === "example-json-fetch" ? "js" : "response";
    byId("playground").scrollIntoView();
  } else if (location.hash === "#-api-reference") {
    byId("api-reference").scrollIntoView();
  }
  return Boolean(selected);
}

byId("request-form").addEventListener("submit", event => {
  event.preventDefault();
  runRequest();
});
byId("request-form").addEventListener("change", event => {
  if (event.target === chapter) setVerses();
  runRequest();
});
window.addEventListener("hashchange", () => {
  if (selectDeepLink()) runRequest();
});
document.querySelectorAll(".endpoint").forEach(link => {
  link.addEventListener("click", () => {
    if (link.hash === location.hash && selectDeepLink()) runRequest();
  });
});
byId("response-view").addEventListener("click", () => { view = "response"; renderCode(); });
byId("js-view").addEventListener("click", () => { view = "js"; renderCode(); });
byId("copy").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(code.textContent);
    byId("copy").textContent = "Copied";
  } catch {
    const selection = window.getSelection();
    selection.selectAllChildren(code);
    statusLine.textContent = "Code selected. Use your device’s copy command.";
  }
});

selectDeepLink();
runRequest();
