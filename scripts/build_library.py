"""Generate the HTML library from the published JSON without shadowing API routes."""

import json
from html import escape
from pathlib import Path
from string import Template

import yaml

from build_api import read_record


TEMPLATE = Template(Path(__file__).with_name("library_page.html").read_text(encoding="utf-8"))
BASE = "https://vedicscriptures.github.io"
COLLECTIONS = {
    "bhagavad-gita": ("Bhagavad Gita", "श्रीमद्भगवद्गीता", "गी", "clay", "Sanskrit verses with transliterations, translations and commentaries.", "bhagavad-gita"),
    "upanishads": ("Upanishads", "उपनिषदः", "उ", "indigo", "Read all 108 Upanishads in the Muktika catalogue, from Isha to Muktika, in Sanskrit.", "upanishads"),
    "rigveda": ("Rigveda", "ऋग्वेदः", "ऋ", "pine", "The accented Sanskrit Samhita arranged by mandala, sukta and mantra.", "rigveda"),
    "yajurveda": ("Yajurveda", "यजुर्वेदः", "य", "ochre", "The Madhyandina recension of the Shukla Yajurveda, arranged by adhyaya.", "yajurveda/madhyandina"),
    "samaveda": ("Samaveda", "सामवेदः", "सा", "teal", "The Kauthuma recension in Devanagari with Sama accents, arranged in two archikas.", "samaveda/kauthuma"),
    "atharvaveda": ("Atharvaveda", "अथर्ववेदः", "अ", "plum", "The Shaunaka Samhita in accented Sanskrit, arranged by kanda, sukta and mantra.", "atharvaveda/shaunaka"),
}

# A working example of each supported resource shape, relative to the API root.
EXAMPLES = {
    "bhagavad-gita": [("All chapters", "bhagavad-gita"), ("Chapter", "bhagavad-gita/1"), ("Verse", "bhagavad-gita/1/1")],
    "upanishads": [("Works", "upanishads"), ("Work", "upanishads/katha"), ("Mantra", "upanishads/katha/1")],
    "rigveda": [("Mandalas", "rigveda"), ("Mandala", "rigveda/1"), ("Sukta", "rigveda/1/1"), ("Mantra", "rigveda/1/1/1")],
    "yajurveda": [("Editions", "yajurveda"), ("Edition", "yajurveda/madhyandina"), ("Adhyaya", "yajurveda/madhyandina/1"), ("Mantra", "yajurveda/madhyandina/1/1")],
    "samaveda": [("Editions", "samaveda"), ("Edition", "samaveda/kauthuma"), ("Archika", "samaveda/kauthuma/purvarchika"), ("Mantra", "samaveda/kauthuma/purvarchika/1")],
    "atharvaveda": [("Editions", "atharvaveda"), ("Edition", "atharvaveda/shaunaka"), ("Kanda", "atharvaveda/shaunaka/1"), ("Sukta", "atharvaveda/shaunaka/1/1"), ("Mantra", "atharvaveda/shaunaka/1/1/1")],
}

FIELDS = {
    "bhagavad-gita": "Use the chapter and verse numbers in /bhagavad-gita/{chapter}/{verse}/. The slok field contains Sanskrit and transliteration gives the Roman text. Author entries contain translations and commentaries. Each chapter has a closing colophon after its numbered verses.",
    "upanishads": "Use /upanishads/{work}/{number}/ with a work identifier from the catalog. Each record includes number and text. Kena adds the khanda, Katha the adhyaya and valli, Prashna the question, and Mundaka the mundaka and khanda. Taittiriya gives a complete anuvaka with its valli and anuvaka numbers. Aitareya gives the adhyaya and chapter-local number for every mantra, with khanda numbers in its first adhyaya. Chandogya includes chapter and khanda numbers. Brihadaranyaka includes chapter and brahmana numbers. Check record_unit and numbering_note in the work metadata for the unit used by each edition.",
    "rigveda": "Use /rigveda/{mandala}/{sukta}/{mantra}/. Numbers start at 1 within each parent. A sukta returns its ordered mantras. All 10,552 mantras include accented Sanskrit, IAST and English (translations.en). Hindi (translations.hi) is available for 8,766 mantras, with gaps in mandalas 8 and 10.",
    "yajurveda": "Use /yajurveda/madhyandina/{adhyaya}/{mantra}/. The edition index gives the count for each adhyaya. A mantra returns its number and Sanskrit text, with an editorial note where applicable.",
    "samaveda": "Use /samaveda/kauthuma/{archika}/{number}/. Purvarchika uses numbers 1–650 and Uttararchika uses 651–1875. Uttararchika also reports the printed group-local number.",
    "atharvaveda": "Use /atharvaveda/shaunaka/{kanda}/{sukta}/{mantra}/. The final number is the reading position within the sukta. The printed_number field preserves the printed label and is null for unnumbered stanzas. All 5,933 mantras include Hindi and English under translations.hi and translations.en. The dataset README identifies the editions by Trivedi, Whitney and Griffith and the project translations for variant passages.",
}

GITA_MIGRATION = """<section class="schema-guide" id="migration">
  <h2>Migrating from the legacy API</h2>
  <p>Use <code>https://vedicscriptures.github.io</code> as the host and update the request path as shown below.
    Replace <code>{chapter}</code> and <code>{verse}</code> with numbers and include the trailing slash.</p>
  <ul class="migration-routes">
    <li><strong>List chapters</strong> · <code>/chapters/</code> → <code>/bhagavad-gita/</code></li>
    <li><strong>Get a chapter</strong> · <code>/chapter/{chapter}/</code> → <code>/bhagavad-gita/{chapter}/</code></li>
    <li><strong>Get a verse</strong> · <code>/slok/{chapter}/{verse}/</code> → <code>/bhagavad-gita/{chapter}/{verse}/</code></li>
  </ul>
  <p>Update documentation links from <code>docs.bhagavadgitaapi.in</code> to this page.
    For JSON requests to <code>bhagavadgitaapi.in</code>, update both the host and path.</p>
  <p>The legacy JSON routes on <code>vedicscriptures.github.io</code> still return the same payloads.
    Try <a href="/?resource=bhagavad-gita/1/1#playground">chapter 1, verse 1 in the playground</a>.</p>
</section>"""


def link(url, label, css=""):
    return f'<a class="{css}" href="{escape(url)}">{escape(label)}</a>'


def folio(mark):
    return f'<span class="folio" aria-hidden="true" lang="sa">{mark}</span>'


def grid(title, links):
    items = "".join(f'<a class="section-link" href="{escape(url)}"><strong>{escape(label)}</strong>'
                    f'<small>{escape(detail)}</small></a>' for url, label, detail in links)
    heading = f'<h2>{escape(title)}</h2>' if title else ''
    return f'{heading}<div class="section-grid">{items}</div>'


def section_range_links(sections, first=1):
    links = []
    for section in sections:
        last = first + section["mantra_count"] - 1
        links.append((f"#verse-{first}", section["name"], f"Records {first}–{last}"))
        first = last + 1
    return links


def resolve_openapi_schema(schema, spec, references=()):
    if isinstance(schema, list):
        return [resolve_openapi_schema(item, spec, references) for item in schema]
    if not isinstance(schema, dict):
        return schema

    reference = schema.get("$ref")
    if reference:
        if not reference.startswith("#/"):
            raise ValueError(f"Unsupported OpenAPI schema reference: {reference}")
        target = spec
        for part in reference[2:].split("/"):
            target = target[part.replace("~1", "/").replace("~0", "~")]
        if reference in references:
            return {"$ref": reference}
        resolved = resolve_openapi_schema(target, spec, references + (reference,))
        if not isinstance(resolved, dict):
            raise ValueError(f"OpenAPI schema reference is not an object: {reference}")
        siblings = {key: value for key, value in schema.items() if key != "$ref"}
        return {**resolved, **resolve_openapi_schema(siblings, spec, references)}

    return {
        key: resolve_openapi_schema(value, spec, references)
        for key, value in schema.items()
    }


def response_schemas(output, slug):
    examples = EXAMPLES[slug]
    spec_file = output / slug / "openapi.yaml"
    if not spec_file.is_file():
        if slug == "bhagavad-gita":
            return [None] * len(examples)
        raise FileNotFoundError(f"Missing OpenAPI specification: {spec_file}")

    spec = yaml.safe_load(spec_file.read_text(encoding="utf-8"))
    schemas = []
    for _, example in examples:
        concrete = example[len(slug):]
        route = f"/{concrete.strip('/')}/" if concrete.strip("/") else "/"
        concrete_parts = route.strip("/").split("/") if route != "/" else []
        matches = []
        for template, path_item in spec["paths"].items():
            template_parts = template.strip("/").split("/") if template != "/" else []
            if len(template_parts) == len(concrete_parts) and all(
                part.startswith("{") and part.endswith("}") or part == value
                for part, value in zip(template_parts, concrete_parts)
            ):
                matches.append(path_item)
        if len(matches) != 1:
            raise ValueError(f"{spec_file}: expected one OpenAPI route for {route}, found {len(matches)}")
        schema = matches[0]["get"]["responses"]["200"]["content"]["application/json"]["schema"]
        schemas.append(resolve_openapi_schema(schema, spec))
    return schemas


def jump(first, last):
    return (f'<form class="jump" hidden id="verse-jump"><label for="jump-number">Jump to a record ({first}–{last})</label>'
            f'<input id="jump-number" name="number" type="number" min="{first}" max="{last}" required>'
            '<button type="submit">Go</button></form>')


def verses(rows, raw_prefix, *, gita=False, unit="mantra"):
    html = []
    last_group = None
    for row in rows:
        number = row["verse"] if gita else row["number"]
        group = None
        if "khanda" in row:
            group = f'Khanda {row["khanda"]}'
            if "mundaka" in row:
                group = f'Mundaka {row["mundaka"]} · {group}'
            elif "adhyaya" in row:
                group = f'Adhyaya {row["adhyaya"]} · {group}'
            local = row["number_in_khanda"]
        elif "brahmana" in row:
            group = f'Adhyaya {row["adhyaya"]} · Brahmana {row["brahmana"]}'
            local = row["number_in_brahmana"]
        elif "anuvaka" in row:
            group = f'Valli {row["valli"]}'
            local = row["anuvaka"]
        elif "valli" in row:
            group = f'Adhyaya {row["adhyaya"]} · Valli {row["valli"]}'
            local = row["number_in_valli"]
        elif "number_in_adhyaya" in row:
            group = f'Adhyaya {row["adhyaya"]}'
            local = row["number_in_adhyaya"]
        elif "prashna" in row:
            group = f'Question {row["prashna"]}'
            local = row["number_in_prashna"]
        if group != last_group:
            html.append(f'<h3 class="reader-section">{group}</h3>')
            last_group = group
        label = f'Verse {number}' if gita else f'{unit.capitalize()} {number}'
        if row.get("kind") == "peace_invocation":
            label = f'Record {number} · Peace invocation'
        elif gita and row.get("_closing"):
            label = f'Record {number} · Colophon'
        elif "anuvaka" in row:
            label = f'Record {number} · {group}, anuvaka {local}'
        elif group:
            label += f' · {group}, {unit} {local}'
        text = row["slok"] if gita else row["text"]
        raw_path = f'/{raw_prefix}/{number}/'
        raw = link(raw_path if gita else raw_path + 'index.json', 'JSON ↗')
        html.append(f'<article class="verse" id="verse-{number}" tabindex="-1"><div class="verse-meta">'
                    f'{link(f"#verse-{number}", label)}{raw}</div><p class="sanskrit-text" lang="sa">{escape(text)}</p>')
        roman = row.get("iast") or (row.get("transliteration") if gita else None)
        if roman:
            label = "IAST transliteration" if row.get("iast") else "Transliteration"
            html.append(f'<details><summary>{label}</summary><p lang="sa-Latn">{escape(roman)}</p></details>')
        for language, label in (("hi", "हिंदी अनुवाद"), ("en", "English translation")):
            translation = row.get("translations", {}).get(language)
            if gita:
                key = "ht" if language == "hi" else "et"
                for author in row.values():
                    if isinstance(author, dict) and author.get(key):
                        candidate = author[key].strip()
                        if candidate and "did not comment" not in candidate.lower():
                            translation = candidate
                            label += f' · {author["author"]}'
                            break
            if translation:
                html.append(f'<details><summary>{escape(label)}</summary><p lang="{language}">{escape(translation)}</p></details>')
        if row.get("source_note"):
            html.append(f'<p class="hint">{escape(row["source_note"])}</p>')
        html.append('</article>')
    return "".join(html)


class Collection:
    def __init__(self, slug, output, pages):
        self.slug, self.output, self.pages = slug, output, pages
        self.name, self.sa, self.mark, self.color, self.description, self.root = COLLECTIONS[slug]
        self.base = f"/docs/{slug}/"
        self.counts = ""
        # Each parent URL lists its valid next path segments for the playground.
        self.choices = {}
        if self.root != slug:
            self.choices[slug] = {row["id"]: row["title"] for row in self.read(slug)["editions"]}

    def number_choices(self, path, first, last, last_label=None):
        self.choices[path] = {"first": first, "last": last}
        if last_label:
            self.choices[path]["lastLabel"] = last_label

    def read(self, path):
        return read_record(self.output / path / "index.json")

    def publish(self, path, title, summary, content, raw, parents=(), bounds=None):
        url = self.base + path
        ancestors = [("/", "Library")]
        if path:
            ancestors.append((self.base, self.name))
        ancestors.extend(parents)
        crumbs = ' <span aria-hidden="true">/</span> '.join([link(h, n) for h, n in ancestors]
                                                           + [f'<span aria-current="page">{escape(title)}</span>'])
        raw_url = '/' + raw + '/'
        tools = '<h2>API reference</h2><p>Public HTTPS GET · JSON<br>No API key required.</p>'
        tools += f'<p>Open this resource<br>{link(raw_url, raw_url, "raw-link")}</p>'
        if not path:
            spec = f"/{self.slug}/openapi.yaml"
            if (self.output / spec.lstrip("/")).is_file():
                tools += link(spec, "OpenAPI specification", "dataset-link")
            samples = "".join(f'<li><span>{label}</span>{link("/"+p+"/", "/"+p+"/", "raw-link")}</li>'
                              for label, p in EXAMPLES[self.slug] if p != raw)
            tools += f'<ul class="sample-links">{samples}</ul>'
            if self.slug == "bhagavad-gita":
                tools += f'<p>{link("#migration", "Migrating from the legacy API")}</p>'
        example = EXAMPLES[self.slug][-1][1] if not path else raw
        tools += (f'<details><summary>JavaScript example</summary><pre><code>const response = await fetch(\n'
                  f'  "{BASE}/{example}/"\n);\nconst data = await response.json();</code></pre></details>')
        tools += link(f'https://github.com/vedicscriptures/{self.slug}', 'Dataset & license ↗', 'dataset-link')
        if not path:
            tools += link(f'https://www.kaggle.com/datasets/ptprashanttripathi/{self.slug}-api-database',
                          'Download on Kaggle ↗', 'dataset-link')
        playground = f'/?resource={raw}#playground'
        tools += link(playground, 'Open in playground →', 'dataset-link')
        if bounds:
            content = jump(*bounds) + content
        subtitle = self.sa if not path else self.name
        page_title = f'{self.name} API' if not path else f'{title} · {self.name}'
        image_url = f"/assets/images/covers/{self.slug}.webp"
        cover = folio(self.mark) if path else f'<img class="collection-cover" src="{image_url}" width="1200" height="600" alt="">'
        html = TEMPLATE.substitute(image_url=image_url, page_title=escape(page_title), description=escape(summary), url=url, playground=escape(playground),
                                   breadcrumbs=crumbs, color=self.color, cover=cover,
                                   subtitle=escape(subtitle), heading=escape(title), summary=escape(summary),
                                   content=content, tools=tools)
        folder = self.output / url.strip("/")
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "index.html").write_text(html, encoding="utf-8")
        self.pages.append({"title": page_title, "url": url, "content": f'{page_title} {self.sa} {summary}'})

    def landing(self, counts, heading, links):
        self.counts = counts
        reference = f'<section class="schema-guide"><h2>Using the API</h2><p>{escape(FIELDS[self.slug])}</p></section>'
        if self.slug == "bhagavad-gita":
            reference += GITA_MIGRATION
        self.publish("", self.name, f'{self.description} {counts}.', grid(heading, links) + reference, self.root)

    def card(self):
        return (f'<a class="collection-card {self.color}" href="{self.base}">{folio(self.mark)}<div>'
                f'<span class="card-sa" lang="sa">{self.sa}</span><div class="card-label"><h3 id="{self.slug}-title">{self.name}</h3>'
                f'<b aria-hidden="true">↗</b></div><span class="card-count">{escape(self.counts)}</span></div></a>')


def gita(c):
    chapters = c.read(c.root)
    c.choices[c.root] = {ch["chapter_number"]: f'{ch["chapter_number"]} · {ch["translation"]}' for ch in chapters}
    links = []
    for ch in chapters:
        n, count = ch["chapter_number"], ch["verses_count"]
        c.number_choices(f'{c.root}/{n}', 1, count + 1, "Colophon")
        title = f'Chapter {n} · {ch["translation"]}'
        links.append((f'{c.base}{n}/', f'Chapter {n}', f'{ch["translation"]} · {count} verses'))
        rows = [c.read(f'{c.root}/{n}/{v}') for v in range(1, count + 2)]
        rows[-1]["_closing"] = True
        body = f'<h2 lang="sa">{escape(ch["name"])}</h2><p>{escape(ch["summary"]["en"])}</p>'
        c.publish(f'{n}/', title, ch["meaning"]["en"], body + verses(rows, f'{c.root}/{n}', gita=True),
                  f'{c.root}/{n}', bounds=(1, count + 1))
    c.landing(f'{len(chapters)} chapters · {sum(x["verses_count"] for x in chapters):,} verses', "Chapters", links)


def upanishads(c):
    works = c.read(c.root)
    c.choices[c.root] = {work["id"]: work["title"] for work in works}
    links = []
    for position, work in enumerate(works, 1):
        slug, title, count = work["id"], work["title"], work["mantra_count"]
        raw = f'upanishads/{slug}'
        c.number_choices(raw, 1, count)
        meta = c.read(raw)
        if "record_unit" in meta:
            c.choices[raw]["unitLabel"] = meta["record_unit"].capitalize()
        rows = [c.read(f'{raw}/{n}') for n in range(1, count + 1)]
        links.append((c.base + slug + '/', title, f'{position}. {meta["veda"]} · {count} records'))
        body = f'<h2 lang="sa">{escape(work["name"])}</h2>'
        sections = []
        chapters = meta.get("adhyayas", [])
        division = next((key for key in ("brahmanas", "khandas")
                         if chapters and all(key in ch for ch in chapters)), None)
        if "parts" in meta:
            body += grid("Parts", [(f'#verse-{part["first"]}', part["name"],
                                    f'Records {part["first"]}–{part["last"]}') for part in meta["parts"]])
        if "mundakas" in meta:
            heading = "Khandas"
            sections = [khanda for mundaka in meta["mundakas"] for khanda in mundaka["khandas"]]
        elif division:
            body += f'<nav class="chapter-index" aria-label="Adhyayas and {division}"><h2>Adhyayas and {division}</h2>'
            first = 1
            for chapter in meta["adhyayas"]:
                label = f'Adhyaya {chapter["number"]} · {len(chapter[division])} {division}'
                body += (f'<details><summary>{label}</summary>'
                         + grid(None, section_range_links(chapter[division], first)) + '</details>')
                first += chapter["mantra_count"]
            body += '</nav>'
        elif any("khandas" in chapter for chapter in meta.get("adhyayas", [])):
            heading = "Adhyayas and khandas"
            sections = [section for chapter in meta["adhyayas"] for section in chapter.get("khandas", [chapter])]
        elif chapters and all("vallis" not in ch for ch in chapters):
            heading, sections = "Adhyayas", chapters
        elif "vallis" in meta:
            heading, sections = "Vallis", meta["vallis"]
        elif "prashnas" in meta:
            heading, sections = "Questions", meta["prashnas"]
        if sections:
            body += grid(heading, section_range_links(sections))
        prayers = [("Opening invocation", meta, "opening_invocation")]
        prayers.extend((f'Valli {v["number"]} opening invocation', v, "opening_invocation")
                       for v in meta.get("vallis", []) if "opening_invocation" in v)
        prayers.extend([("Closing invocation", meta, "closing_invocation"), ("Closing formula", meta, "closing_formula")])
        for label, section, field in prayers:
            if section.get(field):
                body += f'<details class="invocation"><summary>{label}</summary><p class="sanskrit-text" lang="sa">{escape(section[field])}</p>'
                if section.get(field + "_iast"):
                    body += f'<p lang="sa-Latn">{escape(section[field + "_iast"])}</p>'
                body += '</details>'
        summary = f'{meta["veda"]} · {count} numbered records. ' + meta.get("numbering_note", "")
        c.publish(slug + '/', title, summary.strip(), body + verses(rows, raw, unit=meta.get("record_unit", "mantra")), raw, bounds=(1, count))
    c.landing(f'{len(works)} works · {sum(w["mantra_count"] for w in works)} records', "Works", links)


def hymns(c, unit, index_key):
    edition = c.read(c.root)
    c.number_choices(c.root, 1, len(edition[index_key]))
    books = []
    for book in edition[index_key]:
        n = book["number"]
        title = f'{unit} {n}'
        raw = f'{c.root}/{n}'
        c.number_choices(raw, 1, book["sukta_count"])
        url = f'{c.base}{n}/'
        books.append((url, title, f'{book["sukta_count"]} suktas · {book["mantra_count"]:,} mantras'))
        items = []
        for hymn in c.read(raw)["suktas"]:
            h = hymn["number"]
            sr = f'{raw}/{h}'
            rows = c.read(sr)["mantras"]
            c.number_choices(sr, 1, len(rows))
            items.append((f'{url}{h}/', f'Sukta {h}', f'{len(rows)} mantras'))
            c.publish(f'{n}/{h}/', f'{title} · Sukta {h}', f'{len(rows)} Sanskrit mantras.',
                      verses(rows, sr), sr, parents=[(url, title)], bounds=(1, len(rows)))
        c.publish(f'{n}/', title, f'{len(items)} suktas · {book["mantra_count"]:,} mantras.',
                  grid("Suktas", items), raw)
    c.landing(f'{len(books)} {index_key} · {edition["mantra_count"]:,} mantras', unit + 's', books)


def yajurveda(c):
    edition = c.read(c.root)
    c.number_choices(c.root, 1, len(edition["chapters"]))
    chapters = []
    for ch in edition["chapters"]:
        n, count = ch["number"], ch["mantra_count"]
        raw = f'{c.root}/{n}'
        c.number_choices(raw, 1, count)
        title = f'Adhyaya {n}'
        chapters.append((f'{c.base}{n}/', title, f'{count} mantras'))
        c.publish(f'{n}/', title, f'Madhyandina · {count} mantras.', verses(c.read(raw)["mantras"], raw),
                  raw, bounds=(1, count))
    c.landing(f'{len(chapters)} adhyayas · {edition["mantra_count"]:,} mantras', "Adhyayas", chapters)


def samaveda(c):
    edition = c.read(c.root)
    c.choices[c.root] = {part["id"]: part["id"].title() for part in edition["parts"]}
    parts = []
    for part in edition["parts"]:
        slug = part["id"]
        name = slug.title()
        raw = f'{c.root}/{slug}'
        c.number_choices(raw, part["first_mantra"], part["last_mantra"])
        url = f'{c.base}{slug}/'
        rows = c.read(raw)["mantras"]
        parts.append((url, name, f'{len(rows):,} mantras'))
        sections = []
        for i in range(0, len(rows), 50):
            batch = rows[i:i+50]
            first, last = batch[0]["number"], batch[-1]["number"]
            title = f'Mantras {first}–{last}'
            sections.append((f'{url}{first}/', title, name))
            c.publish(f'{slug}/{first}/', title, f'{name} · Kauthuma recension.', verses(batch, raw),
                      raw, parents=[(url, name)], bounds=(first, last))
        c.publish(slug + '/', name, f'{len(rows):,} mantras in continuous reading order.',
                  grid("Mantra ranges", sections), raw)
    c.landing(f'{len(parts)} archikas · {edition["mantra_count"]:,} mantras', "Archikas", parts)


def build_library(output, slugs=None):
    pages, cards = [], []
    playground = {}
    for slug in slugs or COLLECTIONS:
        collection = Collection(slug, output, pages)
        if slug == "rigveda":
            hymns(collection, "Mandala", "mandalas")
        elif slug == "atharvaveda":
            hymns(collection, "Kanda", "kandas")
        else:
            {"bhagavad-gita": gita, "upanishads": upanishads, "samaveda": samaveda,
             "yajurveda": yajurveda}[slug](collection)
        cards.append(collection.card())
        playground[slug] = {
            "name": collection.name, "endpoints": [label for label, _ in EXAMPLES[slug]],
            "choices": collection.choices,
            "schemas": response_schemas(output, slug),
        }
    (output / "assets" / "playground-index.json").write_text(
        json.dumps(playground, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    home = output / "index.html"
    template = home.read_text(encoding="utf-8")
    home.write_text(template.replace("<!-- collection-cards -->", "\n".join(cards)), encoding="utf-8")
    print(f'Generated {len(pages):,} scripture library pages')
    return pages
