"use strict";

const query = new URLSearchParams(location.search).get("q")?.trim() || "";
const statusLine = document.getElementById("search-status");
const results = document.getElementById("results");
const more = document.getElementById("more-results");
document.getElementById("query").value = query;

async function search() {
  if (!query) return;
  try {
    const response = await fetch("/data.json");
    if (!response.ok) throw new Error();
    const terms = query.toLowerCase().split(/\s+/);
    const matches = [];
    for (const page of await response.json()) {
      const title = page.title.toLowerCase();
      const text = page.content.toLowerCase();
      if (!terms.every(term => title.includes(term) || text.includes(term))) continue;
      const rank = terms.filter(term => title.includes(term)).length;
      matches.push({page, rank});
    }
    matches.sort((a, b) => b.rank - a.rank || a.page.url.length - b.page.url.length);

    let shown = 0;
    function showNext() {
      const end = Math.min(shown + 25, matches.length);
      for (; shown < end; shown++) {
        const {page} = matches[shown];
        const link = document.createElement("a");
        link.href = page.url;
        link.textContent = page.title;
        const snippet = document.createElement("p");
        const start = Math.max(0, page.content.toLowerCase().indexOf(terms[0]) - 35);
        const excerpt = page.content.slice(start, start + 160);
        snippet.textContent = (start ? "…" : "") + excerpt + (start + 160 < page.content.length ? "…" : "");
        const item = document.createElement("li");
        item.append(link, snippet);
        results.append(item);
      }
      more.hidden = shown === matches.length;
      statusLine.textContent = matches.length
        ? "Showing " + shown + " of " + matches.length + (matches.length === 1 ? " result" : " results")
        : "No results. Try a collection name, chapter or hymn.";
    }
    more.addEventListener("click", showNext);
    showNext();
  } catch {
    statusLine.textContent = "The search index could not be loaded. Please try again.";
  }
}
search();
