"use strict";

const byId = id => document.getElementById(id);
const api = byId("api");
const endpoint = byId("endpoint");
const parameters = byId("parameters");
const requestUrl = byId("request-url");
const statusLine = byId("request-status");
const code = byId("code");
const siteUrl = "https://vedicscriptures.github.io/";
const apiBase = location.protocol === "file:" ? siteUrl : new URL("./", location.href);
let catalog;
let view = "response";
let responseText = "Loading…";
let pendingRequest;

function route() {
  const segments = Array.from(parameters.querySelectorAll("select"), field => field.value);
  return [api.value, ...segments].join("/") + "/";
}

function renderCode() {
  const sample = `const response = await fetch(\n  "${new URL(requestUrl.textContent.slice(1), siteUrl)}"\n);\nconst data = await response.json();\nconsole.log(data);`;
  const schema = catalog?.[api.value]?.schemas?.[Number(endpoint.value)];
  const schemaText = schema ? JSON.stringify(schema, null, 2) : "No OpenAPI schema is available for this endpoint.";
  code.textContent = view === "js" ? sample : view === "schema" ? schemaText : responseText;
  byId("response-view").setAttribute("aria-pressed", String(view === "response"));
  byId("js-view").setAttribute("aria-pressed", String(view === "js"));
  byId("schema-view").setAttribute("aria-pressed", String(view === "schema"));
  byId("copy").textContent = "Copy";
}

function parameterOptions(choices) {
  const options = document.createDocumentFragment();
  if (typeof choices.first === "number") {
    for (let n = choices.first; n <= choices.last; n++) {
      const label = n === choices.last && choices.lastLabel ? n + " · " + choices.lastLabel : n;
      options.append(new Option(label, n));
    }
  } else {
    for (const [value, label] of Object.entries(choices)) options.append(new Option(label, value));
  }
  return options;
}

// Keep earlier controls in place when a parent changes so keyboard focus is preserved.
function setParameters(keep, preferred = []) {
  while (parameters.children.length > keep) parameters.lastElementChild.remove();
  const collection = catalog[api.value];
  for (let level = keep + 1; level <= Number(endpoint.value); level++) {
    const parent = route().slice(0, -1);
    const field = document.createElement("select");
    field.id = "param-" + level;
    field.append(parameterOptions(collection.choices[parent]));
    if (preferred[level - 1] && Array.from(field.options).some(o => o.value === preferred[level - 1])) {
      field.value = preferred[level - 1];
    }
    const label = document.createElement("label");
    label.htmlFor = field.id;
    label.textContent = collection.choices[parent].unitLabel || collection.endpoints[level];
    const wrapper = document.createElement("div");
    wrapper.append(label, field);
    parameters.append(wrapper);
  }
  const lastLevel = collection.endpoints.length - 1;
  const parent = route().split("/").slice(0, lastLevel).join("/");
  endpoint.options[lastLevel].text = collection.choices[parent]?.unitLabel || collection.endpoints[lastLevel];
}

function selectApi(slug, segments = []) {
  api.value = slug;
  const levels = catalog[slug].endpoints;
  endpoint.replaceChildren(...levels.map((name, level) => new Option(name, level)));
  endpoint.value = Math.min(segments.length, levels.length - 1);
  setParameters(0, segments);
}

async function runRequest() {
  pendingRequest?.abort();
  const request = new AbortController();
  pendingRequest = request;
  const path = route();
  requestUrl.href = new URL(path, apiBase);
  requestUrl.textContent = "/" + path;
  responseText = "Loading…";
  statusLine.textContent = "Request in progress";
  renderCode();
  try {
    const result = await fetch(requestUrl.href, { signal: request.signal });
    if (!result.ok) throw new Error(`HTTP ${result.status}`);
    const data = await result.json();
    if (request.signal.aborted) return;
    responseText = JSON.stringify(data, null, 2);
    statusLine.textContent = result.status + " OK · application/json";
  } catch (error) {
    if (request.signal.aborted) return;
    responseText = "Could not load this request. Use Run request to try again.";
    statusLine.textContent = error.message;
  }
  renderCode();
}

function selectBookmark() {
  // Preserve the Gita routes and example tabs from the original reference page.
  const example = location.hash.match(/^#(example-json-fetch|output)(?:-([12]))?$/);
  const legacy = { "#get-slokchsl": 2, "#get-chapters": 0, "#get-chapterch": 1 };
  const depth = example ? [2, 0, 1][Number(example[2] || 0)] : legacy[location.hash];
  if (depth !== undefined) {
    selectApi("bhagavad-gita", Array(depth).fill("1"));
    view = example?.[1] === "example-json-fetch" ? "js" : "response";
    byId("playground").scrollIntoView();
    return true;
  }
  if (location.hash === "#-api-reference") byId("api-reference").scrollIntoView();
  return false;
}

async function initialize() {
  byId("run").disabled = true;
  try {
    const result = await fetch(new URL("assets/playground-index.json?v=2", apiBase));
    if (!result.ok) throw new Error(`HTTP ${result.status}`);
    catalog = await result.json();
    api.replaceChildren(...Object.entries(catalog).map(([slug, item]) => new Option(item.name, slug)));
    if (!selectBookmark()) {
      const resource = new URL(location.href).searchParams.get("resource") || "bhagavad-gita/1/1";
      const [slug, ...segments] = resource.split("/").filter(Boolean);
      if (Object.hasOwn(catalog, slug)) selectApi(slug, segments);
      else selectApi("bhagavad-gita", ["1", "1"]);
    }
    api.disabled = endpoint.disabled = false;
  } catch (error) {
    catalog = null;
    responseText = "Could not load the API list. Use Run request to try again.";
    statusLine.textContent = error.message;
    renderCode();
  } finally {
    byId("run").disabled = false;
  }
  if (catalog) runRequest();
}

byId("request-form").addEventListener("submit", event => {
  event.preventDefault();
  if (catalog) runRequest();
  else initialize();
});
byId("request-form").addEventListener("change", ({ target }) => {
  if (target === api) selectApi(api.value);
  else if (target === endpoint) setParameters(Math.min(parameters.children.length, Number(endpoint.value)));
  else setParameters(Array.from(parameters.querySelectorAll("select")).indexOf(target) + 1);
  runRequest();
});
window.addEventListener("hashchange", () => {
  if (catalog && selectBookmark()) runRequest();
});
byId("response-view").addEventListener("click", () => { view = "response"; renderCode(); });
byId("js-view").addEventListener("click", () => { view = "js"; renderCode(); });
byId("schema-view").addEventListener("click", () => { view = "schema"; renderCode(); });
byId("copy").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(code.textContent);
    byId("copy").textContent = "Copied";
  } catch {
    window.getSelection().selectAllChildren(code);
    statusLine.textContent = "Code selected. Use your device’s copy command.";
  }
});

initialize();
