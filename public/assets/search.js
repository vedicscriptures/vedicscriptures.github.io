"use strict";

const query = new URLSearchParams(location.search).get("q")?.trim() || "";
const statusLine = document.getElementById("search-status");
const results = document.getElementById("results");
document.getElementById("query").value = query;

async function search() {
  if (!query) return;
  try {
    const response = await fetch("data.json");
    if (!response.ok) throw new Error();
    const pages = await response.json();
    const needle = query.toLowerCase();

    for (const page of pages) {
      const at = page.content.toLowerCase().indexOf(needle);
      if (at === -1 && !page.title.toLowerCase().includes(needle)) continue;
      const link = document.createElement("a");
      link.href = page.url;
      link.textContent = page.title;
      const snippet = document.createElement("p");
      const start = Math.max(0, at - 40);
      snippet.textContent = (start ? "…" : "") + page.content.slice(start, start + 155) + "…";
      const item = document.createElement("li");
      item.append(link, snippet);
      results.append(item);
    }

    const count = results.childElementCount;
    statusLine.textContent = count ? (count + (count === 1 ? " result" : " results")) : "No results. Try another search term.";
  } catch {
    statusLine.textContent = "The search index could not be loaded. Please try again.";
  }
}
search();
