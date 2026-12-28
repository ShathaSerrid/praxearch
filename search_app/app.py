"""Praxearch search page: a small Flask app in front of a Solr collection."""
import os
import re

import requests
from flask import Flask, render_template, request, url_for
from markupsafe import Markup, escape

SOLR_URL = os.environ.get("SOLR_URL", "http://localhost:8983/solr/mycollection").rstrip("/")
PAGE_SIZES = [10, 20, 50]
MAX_PAGE = 100
SORTS = {"relevance": "Most Relevant", "diagnosis": "Diagnosis A to Z"}
SUGGESTIONS = [
    "brain tumor", "kidney mass", "lymphoma", "abdominal pain",
    "neck mass", "melanoma", "renal tumor", "ovarian mass",
]

TITLE = "px_title_text"
CONTENT = "px_content_text"
DIAGNOSIS = "px_finaldiagnosis_text"
DIAGNOSIS_EXACT = "px_finaldiagnosis_exact1"
SOURCE = "px_source_exact"
URL = "px_url_exact"

# Markers Solr puts around matched words. They are swapped for <mark> only
# after the crawled text has been escaped.
HL_START, HL_END = "[[[hl", "hl]]]"

app = Flask(__name__)


class SolrError(Exception):
    pass


def solr_get(path, params=None):
    try:
        response = requests.get(f"{SOLR_URL}/{path}", params=params, timeout=8)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as error:
        app.logger.error("Solr request failed: %s", error)
        raise SolrError from error


def diagnosis_sort():
    """Sort clause for the exact diagnosis field.

    If Solr guessed the schema, the field is split into words and the whole
    value lives in a multi-valued copy ending in _str.
    """
    fields = {field["name"]: field for field in solr_get("schema/fields")["fields"]}
    kind = fields.get(DIAGNOSIS_EXACT, {}).get("type", "string")
    if kind.startswith("text"):
        return f"field({DIAGNOSIS_EXACT}_str,min) asc"
    if kind == "strings":
        return f"field({DIAGNOSIS_EXACT},min) asc"
    return f"{DIAGNOSIS_EXACT} asc"


def first(value):
    """Solr returns a list when a field is multi-valued."""
    if isinstance(value, list):
        value = value[0] if value else ""
    return str(value or "")


def highlight(text):
    safe = str(escape(text))
    return Markup(safe.replace(HL_START, "<mark>").replace(HL_END, "</mark>"))


def shorten(text, length=260):
    if len(text) <= length:
        return text
    return text[:length].rsplit(" ", 1)[0] + "…"


def to_case(doc, highlights):
    found = highlights.get(doc.get("id"), {})
    url = first(doc.get(URL)) or first(doc.get("id"))
    snippets = found.get(CONTENT)
    return {
        "title": highlight(first(found.get(TITLE)) or first(doc.get(TITLE)) or "Untitled case"),
        "snippet": highlight(" … ".join(snippets) if snippets else shorten(first(doc.get(CONTENT)))),
        "diagnosis": highlight(first(found.get(DIAGNOSIS)) or first(doc.get(DIAGNOSIS))),
        "source": first(doc.get(SOURCE)),
        "url": url if re.match(r"https?://", url) else "",
    }


def search(query, diagnosis, sort, rows, page):
    params = {
        "q.alt": "*:*",
        "defType": "edismax",
        "uf": "-*",
        "qf": f"{TITLE}^3 {DIAGNOSIS}^2 {CONTENT}",
        "pf": f"{TITLE}^4 {CONTENT}^2",
        "mm": "2<75%",
        "fl": f"id,{TITLE},{CONTENT},{DIAGNOSIS},{SOURCE},{URL}",
        "start": (page - 1) * rows,
        "rows": rows,
        "hl": "true",
        "hl.method": "unified",
        "hl.fl": f"{TITLE},{CONTENT},{DIAGNOSIS}",
        "hl.snippets": 2,
        "hl.fragsize": 150,
        f"f.{TITLE}.hl.fragsize": 0,
        f"f.{DIAGNOSIS}.hl.fragsize": 0,
        "hl.tag.pre": HL_START,
        "hl.tag.post": HL_END,
        "wt": "json",
    }
    if query:
        params["q"] = query
    if diagnosis:
        params["fq"] = f"{{!edismax qf={DIAGNOSIS} mm=100% uf='-*' v=$diagnosis}}"
        params["diagnosis"] = diagnosis
    if sort == "diagnosis":
        params["sort"] = diagnosis_sort()

    data = solr_get("select", params)
    highlights = data.get("highlighting", {})
    return {
        "total": data["response"]["numFound"],
        "cases": [to_case(doc, highlights) for doc in data["response"]["docs"]],
    }


@app.get("/")
def index():
    query = request.args.get("q", "").strip()[:200]
    diagnosis = request.args.get("diagnosis", "").strip()[:200]
    sort = request.args.get("sort", "relevance")
    sort = sort if sort in SORTS else "relevance"
    rows = request.args.get("rows", PAGE_SIZES[0], type=int)
    rows = rows if rows in PAGE_SIZES else PAGE_SIZES[0]
    page = min(max(request.args.get("page", 1, type=int), 1), MAX_PAGE)

    def link(**changes):
        values = {
            "q": query,
            "diagnosis": diagnosis,
            "sort": sort if sort != "relevance" else "",
            "rows": rows if rows != PAGE_SIZES[0] else "",
        }
        values.update(changes)
        return url_for("index", **{key: value for key, value in values.items() if value})

    context = {
        "query": query, "diagnosis": diagnosis, "sort": sort, "rows": rows, "page": page,
        "sorts": SORTS, "page_sizes": PAGE_SIZES, "suggestions": SUGGESTIONS, "link": link,
    }
    if not query and not diagnosis:
        return render_template("index.html", **context)

    try:
        results = search(query, diagnosis, sort, rows, page)
    except SolrError:
        return render_template("index.html", error=True, solr_url=SOLR_URL, **context), 503

    pages = min(-(-results["total"] // rows), MAX_PAGE)
    return render_template("index.html", results=results, pages=pages, **context)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
