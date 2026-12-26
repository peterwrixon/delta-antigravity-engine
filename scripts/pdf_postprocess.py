#!/usr/bin/env python3
"""Post-processing & branding verification helpers for Project DELTA release PDFs.

When PDFs are printed via headless Google Chrome (where CSS `position: running()`
and `content: element(...)` are unsupported), `stamp_footer_links()` attaches
native PDF URI link annotations (`https://deltapolicy.org.uk`) to the running
footer on every page via macOS PDFKit so every page carries an active clickable
hyperlink alongside the Page-1 `.brand-bar` links.

`inspect_pdf_branding()` audits compiled PDFs for clickable URI annotations,
Option A version strings (`v1.1` and `Model v0.6.0`), `contact@deltapolicy.org.uk`,
and zero stale URLs / emails / draft release tags.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
from typing import Dict, List

CANONICAL_URL = "https://deltapolicy.org.uk"
FOOTER_DOMAIN = "deltapolicy.org.uk"
CONTACT_EMAIL = "contact@deltapolicy.org.uk"
FOOTER_TEXT = "Project DELTA v1.1  •  deltapolicy.org.uk  •  Model v0.6.0"
BRAND_BAR_HTML = (
    '<div class="brand-bar">'
    "Document Suite v1.1 — December 2026 &nbsp;•&nbsp; Engine: Model v0.6.0 &nbsp;•&nbsp; "
    '<a href="https://deltapolicy.org.uk">https://deltapolicy.org.uk</a> &nbsp;•&nbsp; '
    '<a href="mailto:contact@deltapolicy.org.uk">contact@deltapolicy.org.uk</a>'
    "</div>"
)
RUNNING_FOOTER_HTML = (
    '<div class="running-footer">'
    "Project DELTA v1.1 &nbsp;•&nbsp; "
    '<a href="https://deltapolicy.org.uk">deltapolicy.org.uk</a> &nbsp;•&nbsp; Model v0.6.0'
    "</div>"
)

STALE_PATTERNS = [
    ("Option D1", re.compile(r"\bOption D1\b", re.I)),
    ("Option D2", re.compile(r"\bOption D2\b", re.I)),
    ("Route 3", re.compile(r"\bRoute 3[A-C]?\b", re.I)),
    ("D037", re.compile(r"\bD037\b")),
    ("D041", re.compile(r"\bD041\b")),
    ("v0.5.1", re.compile(r"\bv0\.5\.1\b", re.I)),
    ("DELTA_v0.5.1_Locked_Tables", re.compile(r"DELTA_v0\.5\.1_Locked_Tables", re.I)),
    ("DELTA_v0.5.2_Locked_Tables", re.compile(r"DELTA_v0\.5\.2_Locked_Tables", re.I)),
    ("active_v0.5.2", re.compile(r"(?<!retiring )(?<!retirement of )(?<!legacy )(?<!vs\. )(?<!against )Model v0\.5\.2\b", re.I)),
    ("Document Suite v1.0", re.compile(r"Document Suite v1\.0\b", re.I)),
    ("Project DELTA v1.0", re.compile(r"Project DELTA v1\.0\b", re.I)),
    ("peterwrixon.github.io", re.compile(r"peterwrixon\.github\.io", re.I)),
    ("http://deltapolicy.org.uk", re.compile(r"http://deltapolicy\.org\.uk", re.I)),
    ("Release Edition v2.1", re.compile(r"Release Edition v2\.1", re.I)),
    ("Release Edition v3.0", re.compile(r"Release Edition v3\.0", re.I)),
    ("v0.5.0-dev", re.compile(r"v0\.5\.0-dev", re.I)),
    (
        "personal_email",
        re.compile(
            r"[A-Za-z0-9._%+-]+@(?:gmail\.com|proton\.me|protonmail\.com|outlook\.com|hotmail\.com|yahoo\.com|icloud\.com)",
            re.I,
        ),
    ),
]


def assert_clean_rendered_html(html_doc: str, doc_label: str) -> None:
    """Hard build gate: fail if rendered HTML contains strikethrough tags, raw '**', or raw LaTeX commands."""
    body_only = re.sub(r"<style\b.*?</style>", "", html_doc, flags=re.I | re.S)
    body_only = re.sub(r"<script\b.*?</script>", "", body_only, flags=re.I | re.S)
    body_only = re.sub(r"<pre\b.*?</pre>", "", body_only, flags=re.I | re.S)
    body_only = re.sub(r"<code\b.*?</code>", "", body_only, flags=re.I | re.S)
    m_del = re.search(r"<del\b|<s(?:\s|>)", body_only, flags=re.I)
    if m_del:
        raise RuntimeError(f"HTML gate failed for {doc_label}: forbidden strikethrough tag {m_del.group(0)!r}")
    visible = re.sub(r"<[^>]+>", " ", body_only)
    if "**" in visible:
        idx = visible.index("**")
        snippet = visible[max(0, idx - 40) : idx + 60].replace("\n", " ")
        raise RuntimeError(f"HTML gate failed for {doc_label}: raw '**' in visible text near {snippet!r}")
    m_tex = re.search(r"\\[a-zA-Z]{2,}", visible)
    if m_tex:
        idx = m_tex.start()
        snippet = visible[max(0, idx - 30) : idx + 50].replace("\n", " ")
        raise RuntimeError(f"HTML gate failed for {doc_label}: raw LaTeX command {m_tex.group(0)!r} near {snippet!r}")


def stamp_footer_links(pdf_path: Path, uri: str = CANONICAL_URL, add_page_numbers: bool = False) -> int:
    """Attach clickable PDF URI annotations to every bottom-margin footer occurrence of deltapolicy.org.uk.

    When `add_page_numbers=True`, also stamps a muted right-aligned `Page X of Y` FreeText
    label in the bottom-right margin on every page (for long-form RP/PP PDFs).
    """
    resolved = str(pdf_path.resolve())
    js = f"""
ObjC.import("PDFKit");
ObjC.import("Foundation");
ObjC.import("AppKit");
var path = {json.dumps(resolved)};
var doc = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(path));
if (!doc) {{
    throw new Error("Could not open PDF: " + path);
}}
var targetURL = $.NSURL.URLWithString({json.dumps(uri)});
var sels = doc.findStringWithOptions({json.dumps(FOOTER_DOMAIN)}, 0);
var stamped = 0;
var footerBoundsByPage = {{}};
for (var i = 0; i < sels.count; i++) {{
    var sel = sels.objectAtIndex(i);
    var pages = sel.pages;
    if (pages.count > 0) {{
        var page = pages.objectAtIndex(0);
        var pIdx = doc.indexForPage(page);
        var bounds = sel.boundsForPage(page);
        if (bounds.origin.y < 60) {{
            footerBoundsByPage[pIdx] = bounds;
            var exists = false;
            var annots = page.annotations;
            for (var a = 0; a < annots.count; a++) {{
                var ex = annots.objectAtIndex(a);
                if (ex.action && ex.action.isKindOfClass($.PDFActionURL) && ex.bounds.origin.y < 60) {{
                    if (ex.action.URL.absoluteString.js === {json.dumps(uri)}) {{
                        exists = true;
                        break;
                    }}
                }}
            }}
            if (!exists) {{
                var annot = $.PDFAnnotation.alloc.initWithBoundsForTypeWithProperties(
                    bounds,
                    $.PDFAnnotationSubtypeLink,
                    $.NSDictionary.dictionary
                );
                annot.action = $.PDFActionURL.alloc.initWithURL(targetURL);
                page.addAnnotation(annot);
                stamped++;
            }}
        }}
    }}
}}
var pgNumsStamped = 0;
if ({json.dumps(bool(add_page_numbers))}) {{
    var totalPages = doc.pageCount;
    var font = $.NSFont.fontWithNameSize("Helvetica", 7.5);
    var color = $.NSColor.colorWithCalibratedRedGreenBlueAlpha(0.392, 0.455, 0.545, 1.0);
    var clearColor = $.NSColor.clearColor;
    for (var p = 0; p < totalPages; p++) {{
        var pg = doc.pageAtIndex(p);
        var mediaBox = pg.boundsForBox($.kPDFDisplayBoxMediaBox);
        var yPos = footerBoundsByPage[p] ? (footerBoundsByPage[p].origin.y - 2.0) : 14.0;
        var label = "Page " + (p + 1) + " of " + totalPages;
        var w = 78.0;
        var h = 12.0;
        var xPos = mediaBox.size.width - 34.0 - w;
        var fRight = footerBoundsByPage[p] ? (footerBoundsByPage[p].origin.x + footerBoundsByPage[p].size.width) : 0;
        if (xPos > fRight + 8.0) {{
            var b = $.NSMakeRect(xPos, yPos, w, h);
            var ft = $.PDFAnnotation.alloc.initWithBoundsForTypeWithProperties(
                b,
                $.PDFAnnotationSubtypeFreeText,
                $.NSDictionary.dictionary
            );
            ft.contents = label;
            ft.font = font;
            ft.fontColor = color;
            ft.color = clearColor;
            ft.alignment = 2;
            var brd = $.PDFBorder.alloc.init;
            brd.lineWidth = 0.0;
            ft.border = brd;
            pg.addAnnotation(ft);
            pgNumsStamped++;
        }}
    }}
}}
var ok = doc.writeToFile(path);
if (!ok) {{
    throw new Error("Failed writing stamped PDF: " + path);
}}
console.log("STAMPED=" + stamped + " PAGES=" + doc.pageCount + " PGNUMS=" + pgNumsStamped);
"""
    res = subprocess.run(["osascript", "-l", "JavaScript", "-e", js], capture_output=True, text=True, check=False)
    out = (res.stderr or "") + "\n" + (res.stdout or "")
    if res.returncode != 0:
        raise RuntimeError(f"PDFKit footer link stamping failed for {pdf_path.name}: {out.strip()}")
    m = re.search(r"STAMPED=(\d+)", out)
    return int(m.group(1)) if m else 0


def inspect_pdf_branding(pdf_path: Path) -> Dict[str, object]:
    """Audit a single compiled PDF for clickable footer URIs, Option A labels, contact email, and stale strings."""
    resolved = str(pdf_path.resolve())
    js = f"""
ObjC.import("PDFKit");
ObjC.import("Foundation");
ObjC.import("AppKit");
var doc = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath({json.dumps(resolved)}));
var pageCount = doc.pageCount;
var footerPages = 0;
var totalUri = 0;
var hasMailto = false;
for (var p = 0; p < pageCount; p++) {{
    var pg = doc.pageAtIndex(p);
    var annots = pg.annotations;
    var pgFooter = false;
    for (var a = 0; a < annots.count; a++) {{
        var an = annots.objectAtIndex(a);
        if (an.action && an.action.isKindOfClass($.PDFActionURL)) {{
            var u = an.action.URL.absoluteString.js;
            if (u === {json.dumps(CANONICAL_URL)} || u === {json.dumps(CANONICAL_URL + "/")}) {{
                totalUri++;
                if (an.bounds.origin.y < 60) pgFooter = true;
            }}
            if (u === {json.dumps("mailto:" + CONTACT_EMAIL)}) {{
                hasMailto = true;
            }}
        }}
    }}
    if (pgFooter) footerPages++;
}}
var txt = doc.string.js || "";
var payload = {{
    page_count: pageCount,
    footer_uri_pages: footerPages,
    total_uri_annots: totalUri,
    has_mailto: hasMailto,
    text: txt
}};
console.log("JSON_START" + JSON.stringify(payload) + "JSON_END");
"""
    res = subprocess.run(["osascript", "-l", "JavaScript", "-e", js], capture_output=True, text=True, check=False)
    raw = (res.stderr or "") + "\n" + (res.stdout or "")
    m = re.search(r"JSON_START(.*)JSON_END", raw, re.DOTALL)
    if not m:
        raise RuntimeError(f"PDFKit branding audit failed for {pdf_path.name}: {raw.strip()}")
    data = json.loads(m.group(1))
    data["page_count"] = int(data["page_count"])
    data["footer_uri_pages"] = int(data["footer_uri_pages"])
    data["total_uri_annots"] = int(data["total_uri_annots"])
    txt = data.pop("text")
    stale_hits: List[str] = []
    for label, rx in STALE_PATTERNS:
        if rx.search(txt):
            stale_hits.append(label)
    data["has_v1_1"] = "v1.1" in txt
    data["has_model_v060"] = "Model v0.6.0" in txt
    data["has_contact_email"] = CONTACT_EMAIL in txt
    data["stale_hits"] = stale_hits
    return data
