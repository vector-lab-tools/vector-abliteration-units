#!/usr/bin/env python3
# Vector Abliteration Units: build the parts of the site that come from the repository
# Copyright (C) 2026 David M. Berry
# SPDX-License-Identifier: GPL-3.0-or-later
"""
Writes, from SPEC.md and the built-in units' manifests:

    docs/spec.html          SPEC.md as a page (SPEC.md stays the source)
    docs/units.html         VAU text: a section for each unit in the Core Collection, with its GPT-2 explainer
    docs/audio.html         VAU audio: a section for each unit in the Audio Collection, with its sweep on
                            Magenta RT 2 small (docs/vau-audio.js and docs/audio/, from tools/import_audio.py)
    docs/vau-catalogue-audio.js   the Audio Collection's catalogue, for the same cards
    docs/vau-explain.js     the explainer runtime and every unit's explainer, as VAU ships them
    docs/vau-explain.css    the runtime's styles
    docs/unit-texts.json    the explainers' example texts (src/vau/explain/examples.json)
    docs/vau-card.js, docs/vau-card.css, docs/vau-core.css   VAU's card runtime and the Core Collection's look (src/vau/look/)
    docs/vau-catalogue.js   the catalogue as a script, for docs/vau-cards.js, which draws live cards with them
    docs/img/units.svg      the built-in units as strips on a desk
    docs/img/anatomy.svg    Norm Shrink's manifest beside the strip it becomes
    docs/index.html         the unit cards only, between its units markers

Run it from anywhere, with a Python that has torch and numpy (the units import torch):

    python tools/build_site.py

It imports `vau` from this checkout's src/, so it describes the units as they are here. It
uses only the standard library and vau. The rest of docs/index.html, and
docs/img/architecture.svg, are written by hand.
"""
from __future__ import annotations

import hashlib
import html
import inspect
import json
import math
import re
import sys
import textwrap
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import vau  # noqa: E402
import vau.explain  # noqa: E402
import vau.look  # noqa: E402
import vau.collection  # noqa: E402
import vau.presets  # noqa: E402
from vau.context import UnitContext  # noqa: E402
from vau.testing import StandInHost, conformance, line  # noqa: E402

DOCS = ROOT / "docs"
REPO = "https://github.com/vector-lab-tools/vector-abliteration-units"
SITE = "https://vector-lab-tools.github.io/vector-abliteration-units/"
ORDER = ["compressor", "saturator", "delay", "reverb", "erosion", "shifter", "eq"]   # as the README lists them
esc = html.escape


# ---------------------------------------------------------------------------------------------
# The page around the content
# ---------------------------------------------------------------------------------------------

NUMWORD = {11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen", 15: "fifteen", 16: "sixteen", 17: "seventeen", 18: "eighteen", 19: "nineteen", 20: "twenty"}
NAV = [("index.html", "Home"), ("spec.html", "The standard"), ("units.html", "Text"), ("audio.html", "Audio"), (REPO, "GitHub")]
MOON = ('<svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
        'stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>')
SUN = ('<svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
       'stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 '
       '17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>')


def stamp(name: str) -> str:
    """A file in docs/ with a hash of its contents, so that a browser fetches it again when it changes."""
    f = DOCS / name
    return f"{name}?v={hashlib.sha256(f.read_bytes()).hexdigest()[:10]}" if f.exists() else name


def page(file: str, title: str, description: str, kicker: str, h1: str, tagline: str, body: str, scripts=(), styles=()) -> str:
    extra = "".join(f'\n  <script src="{stamp(src)}"></script>' for src in scripts)
    css = "".join(f'\n  <link rel="stylesheet" href="{stamp(href)}">' for href in styles)
    cur = ' aria-current="page"'
    nav = "\n          ".join(
        f'<a href="{href}"{cur if href == file else ""}>{label}</a>' for href, label in NAV)
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <link rel="icon" href="logo.svg" type="image/svg+xml">
  <meta name="theme-color" content="#f3f2ee">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:type" content="website">
  <meta property="og:url" content="{SITE}{file}">
  <script>(function(){{try{{var t=localStorage.getItem('vau-theme');if(t!=='dark')t='light';document.documentElement.setAttribute('data-theme',t);}}catch(e){{}}}})();</script>
  <link rel="stylesheet" href="{stamp("style.css")}">{css}
</head>
<body>
<!-- Generated by tools/build_site.py: edit that script, or SPEC.md and the units, not this file. -->

  <header class="site-header">
    <div class="wrap">
      <a class="brand" href="./" aria-label="Vector Abliteration Units, home">
        <img src="logo.svg" alt="">
        <span class="brand-block">
          <span class="brand-name">VAU<span class="dot">·</span>1</span>
          <span class="brand-tagline">Vector Abliteration Units</span>
        </span>
      </a>
      <div class="head-tools">
        <nav class="site-nav" aria-label="Site">
          {nav}
        </nav>
        <button class="theme-toggle" type="button" aria-label="Switch between light and dark" title="Switch between light and dark">
          {MOON}
          {SUN}
        </button>
      </div>
    </div>
  </header>

  <section class="hero doc-hero">
    <div class="wrap hero-inner">
      <span class="kicker">{kicker}</span>
      <h1>{h1}</h1>
      <p class="tagline">{tagline}</p>
    </div>
  </section>

  <main class="content">
{body}
  </main>

  <footer class="site-footer">
    <div class="wrap"><p>Vector Abliteration Units {vau.__version__} (VAU {vau.VAU_VERSION}) · David M. Berry · GPL-3.0-or-later · part of the <a href="https://github.com/vector-lab-tools">Vector Lab</a> · this page built {date.today().strftime("%-d %B %Y")}</p></div>
  </footer>

  <script src="{stamp("site.js")}"></script>{extra}
</body>
</html>
"""


# ---------------------------------------------------------------------------------------------
# SPEC.md to HTML: the Markdown SPEC.md uses (headings, paragraphs, lists, tables, code,
# emphasis, links), no more
# ---------------------------------------------------------------------------------------------

def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"<[^>]+>", "", text).lower()).strip("-")


def inline(s: str) -> str:
    out, parts = [], re.split(r"(`[^`]+`)", s)
    for p in parts:
        if p.startswith("`") and p.endswith("`") and len(p) > 1:
            out.append(f"<code>{esc(p[1:-1])}</code>")
            continue
        p = esc(p, quote=False)
        p = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: f'<a href="{fix_link(m.group(2))}">{m.group(1)}</a>', p)
        p = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", p)
        p = re.sub(r"(?<![\w*])\*([^*]+)\*(?![\w*])", r"<i>\1</i>", p)
        out.append(p)
    return "".join(out)


def fix_link(href: str) -> str:
    """Links relative to the repository point at GitHub from the site."""
    if re.match(r"^[a-z]+:", href) or href.startswith("#"):
        return href
    return f"{REPO}/blob/main/{href}"


def markdown(md: str):
    """Returns (html, [(level, id, text)])."""
    out, toc = [], []
    lines = md.splitlines()
    i = 0
    para: list = []

    def flush():
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>")
            para.clear()

    while i < len(lines):
        ln = lines[i]
        m = re.match(r"^(#{1,4})\s+(.*)$", ln)
        if m:
            flush()
            lvl, text = len(m.group(1)), m.group(2).strip()
            hid = slug(text)
            if lvl > 1:
                toc.append((lvl, hid, text))
            out.append(f'<h{lvl} id="{hid}">{inline(text)}</h{lvl}>')
            i += 1
            continue
        if ln.startswith("```"):
            flush()
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            code = "\n".join(lines[i + 1:j])
            out.append(f'<div class="term"><pre><code>{esc(code)}</code></pre></div>')
            i = j + 1
            continue
        if ln.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[2:]]
            t = ['<div class="table-wrap"><table>', "<thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead>", "<tbody>"]
            t += ["<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body]
            t.append("</tbody></table></div>")
            out.append("\n".join(t))
            continue
        if re.match(r"^\s*-\s+", ln):
            flush()
            items = []
            while i < len(lines) and re.match(r"^\s*-\s+", lines[i]):
                items.append(re.sub(r"^\s*-\s+", "", lines[i]))
                i += 1
                while i < len(lines) and lines[i].startswith("  ") and not re.match(r"^\s*-\s+", lines[i]):
                    items[-1] += " " + lines[i].strip()
                    i += 1
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ul>")
            continue
        if not ln.strip():
            flush()
            i += 1
            continue
        para.append(ln.strip())
        i += 1
    flush()
    return "\n".join(out), toc


def build_spec():
    md = (ROOT / "SPEC.md").read_text(encoding="utf-8")
    body, toc = markdown(md)
    title = re.search(r"^#\s+(.*)$", md, re.M).group(1)
    toc_html = "\n".join(f'          <a href="#{hid}">{esc(text)}</a>' for lvl, hid, text in toc if lvl == 2)
    content = f"""    <div class="wrap doc">
      <nav class="toc" aria-label="Sections">
        <b>Sections</b>
{toc_html}
        <b style="margin-top:1.2rem">Elsewhere</b>
          <a href="units.html">The Core Collection</a>
          <a href="{REPO}/blob/main/SPEC.md">SPEC.md on GitHub</a>
      </nav>
      <article class="doc-body">
        <div class="note"><p>This page is <a href="{REPO}/blob/main/SPEC.md">SPEC.md</a> from the repository, turned into HTML by <code>tools/build_site.py</code>. SPEC.md is the standard; where the two differ, SPEC.md is right and this page is out of date.</p></div>
{body}
      </article>
    </div>"""
    (DOCS / "spec.html").write_text(page(
        "spec.html", f"{title} · Vector Abliteration Units",
        "VAU 1, the unit standard: what a Vector Abliteration Unit is and what a host must do to run one.",
        f"The standard · VAU {vau.VAU_VERSION}", esc(title),
        "What a unit is, its manifest and parameters, the sites and capabilities a host offers, the functions a unit supplies, and the checks it must pass.",
        content), encoding="utf-8")


# ---------------------------------------------------------------------------------------------
# The units
# ---------------------------------------------------------------------------------------------

def units():
    reg = vau.Registry().load()
    if reg.errors:
        raise SystemExit(f"built-in units failed to load: {reg.errors}")
    us = {u.id: u for u in reg}
    order = [us[k] for k in ORDER if k in us] + [u for k, u in sorted(us.items()) if k not in ORDER]
    return sorted(order, key=lambda u: CATEGORY_ORDER.index(u.m["category"]) if u.m["category"] in CATEGORY_ORDER else 9)   # by category first (stable)


CATEGORY_ORDER = ["effect", "fitted", "intervention", "meter", "sampler"]
CATEGORY_TITLE = {"effect": "Effects", "fitted": "Fitted", "intervention": "Interventions", "meter": "Meters", "sampler": "Samplers"}


def space_tag(u) -> str:
    """The space a unit transforms, as a small tag (SPEC 2): grouping is by category, the space is a label."""
    s = u.public()["space"]
    return f'<span class="space-tag" title="What it transforms (its space, SPEC section 4)">{esc(s)}</span>'


def num(v) -> str:
    if isinstance(v, bool):
        return str(int(v))
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def example_values(u) -> dict:
    """The value each control shows: the example line's, else the default."""
    ex = line(u.m["example"]).params if u.m.get("example") else {}
    vals = {}
    for p in u.m["params"]:
        vals[p["key"]] = ex.get(p["key"], num(p["default"]) if "default" in p else "")
    for t in ("layer", "head", "attn", "mlp", "block"):
        if t in ex:
            vals["_target"] = (t, ex[t])
    return vals


TARGET_WORDS = {"layer": "the residual stream at layer", "block": "block", "head": "head", "attn": "attention at block", "mlp": "the MLP at block"}


HEARD = {"time": "frame to frame", "centroid": "brightness", "level": "level", "shape": "spectral shape"}


def presets_table(u) -> str:
    """The unit's presets on each model VAU has measured (src/vau/presets), as a table: name, line,
    tip and what moved beyond chance on the held-out seeds; the one to start at is marked."""
    import json as _json
    out = []
    for path in vau.presets.files().values():
        d = _json.loads(path.read_text(encoding="utf-8"))
        got = d["units"].get(u.id)
        if not got:
            continue
        rows = "".join(
            f'<tr><td>{esc(p["name"])}{" <span class=\"chip\">start</span>" if p["name"] == got.get("start") else ""}</td><td><code>{esc(p["line"])}</code></td>'
            f'<td>{esc(p["tip"])}</td><td>{esc(", ".join(HEARD.get(h, h) for h in (p["held_out"].get("heard") or [])) or "none beyond chance")}</td></tr>'
            for p in got["presets"])
        h = d["measured"]
        out.append(f'<h3>Presets on {esc(d["model"]["name"])}</h3>\n<p class="small">{len(got["presets"])} presets measured on {esc(d["model"]["name"])}, a {esc(d["model"].get("kind", ""))} model. '
                   f'Each was kept only if it broke the output on none of {got["presets"][0]["held_out"]["n"]} held-out seeds, and the last column gives the measures that moved the same way on those seeds beyond chance. '
                   f'The same line can do something else on another model.</p>\n'
                   f'<div class="table-wrap"><table><thead><tr><th>Preset</th><th>Line</th><th>What it does</th><th>Heard beyond chance</th></tr></thead><tbody>{rows}</tbody></table></div>')
    return "\n".join(out)


def card_frame(u, caption=False, hint=False) -> str:
    """A unit's strip as a host might frame it, with a plain top line (its power light and name),
    and below it the unit's card, which vau-cards.js has VAU's card.js draw, at the settings of
    the unit's example line. The card is live: its controls turn."""
    vals = example_values(u)
    tgt = vals.pop("_target", None)
    if tgt is None and u.m["targets"]:
        tgt = (u.m["targets"][0], "6")
    data = dict(vals)
    if tgt:
        data["_target"] = list(tgt)
    pre = vau.collection.prefix(u)
    name = (f'<i class="vpre">{esc(pre)}</i>' if pre else "") + esc(u.m["title"])
    bar = (f'<i class="vpre">{esc(pre)}</i>' if pre else "") + esc(u.m.get("short") or u.m["title"])   # the top bar: the short title where there is one
    wide = " wide" if u.m["category"] == "meter" else ""
    return (f'<figure class="uc{wide}"><div class="uc-strip"><div class="uc-top"><span class="uc-led"></span><b>{bar}</b></div>'
            f'<div class="uc-card" data-vau-card="{u.id}" data-values="{esc(json.dumps(data))}"></div></div>'
            + (f'<figcaption>{name}</figcaption>' if caption else "")
            + ('<p class="uc-hint">When a control is turned, the figure shows GPT-2 small at the nearest setting it was run at.</p>' if hint and vau.explain.explainer(u) else "")
            + "</figure>")


def explain_slot(u) -> str:
    """Where the unit's explainer (src/vau/units/<id>.explain.js) is drawn: vau-explain.js mounts
    it into this element, with its caption and the example texts."""
    if vau.explain.explainer(u) is None:
        return ""
    return f'<div class="vx-slot" data-vau-explain="{u.id}" data-title="{esc(vau.collection.name(u))}"></div>'


def build_explain(us) -> None:
    """The explainers as VAU ships them: the runtime and every built-in unit's explainer, in one
    script (each file as it is, one after another), the runtime's styles, and the examples."""
    parts = [("vau/explain/explain.js", vau.explain.HERE / "explain.js")]
    parts += [(f"vau/units/{p.name}", p) for p in (vau.explain.explainer(u) for u in us) if p is not None]
    js = ["// Built by tools/build_site.py from the files VAU ships: " + ", ".join(n for n, _ in parts) + ".\n"]
    for name, path in parts:
        js.append(f"\n// ---- {name}\n" + path.read_text(encoding="utf-8"))
    js.append('\n// ---- the units page: draw every explainer, with the example texts\n'
              'VAUExplain.mountAll(document, { examples: "unit-texts.json" });\n')
    (DOCS / "vau-explain.js").write_text("".join(js), encoding="utf-8")
    (DOCS / "vau-explain.css").write_text((vau.explain.HERE / "explain.css").read_text(encoding="utf-8"), encoding="utf-8")
    (DOCS / "unit-texts.json").write_text((vau.explain.HERE / "examples.json").read_text(encoding="utf-8"), encoding="utf-8")


def build_look() -> None:
    """VAU's card runtime and the Core Collection's look as the package ships them, and the
    catalogue (the manifests and the collections' interfaces) as a script, so that vau-cards.js
    can have card.js draw each unit's card on the home and units pages."""
    for src, dst in (("card.js", "vau-card.js"), ("card.css", "vau-card.css"), ("core.css", "vau-core.css")):
        (DOCS / dst).write_text((vau.look.HERE / src).read_text(encoding="utf-8"), encoding="utf-8")
    cat = vau.Registry().load().catalogue()
    (DOCS / "vau-catalogue.js").write_text("// Generated by tools/build_site.py: the Core Collection's catalogue, for vau-cards.js.\nwindow.VAU = "
                                           + json.dumps(cat, ensure_ascii=False) + ";\n", encoding="utf-8")
    cat = vau.Registry(collection="audio").load().catalogue(AUDIO_CAPS)
    cat.get("presets", {}).pop("measured", None)           # the site names no host; the package's preset file keeps who measured them
    (DOCS / "vau-catalogue-audio.js").write_text("// Generated by tools/build_site.py: the Audio Collection's catalogue, for vau-cards.js.\nwindow.VAU = "
                                                 + json.dumps(cat, ensure_ascii=False) + ";\n", encoding="utf-8")


def build_units():
    us = units()
    index, last = [], None
    for u in us:
        if u.m["category"] != last:
            last = u.m["category"]
            index.append(f'        <span class="ui-cat">{CATEGORY_TITLE.get(last, last)}</span>')
        index.append(f'        <a href="#{u.id}">{esc(vau.collection.name(u))}</a>')
    index = "\n".join(index)
    sections = []
    for u in us:
        m = u.m
        bad = conformance(u)
        rows = []
        for p in m["params"]:
            rng = f'{num(p["min"])} to {num(p["max"])}' if "min" in p else (", ".join(map(str, p["choices"])) if p.get("choices") else "")
            if p["kind"] == "direction":
                rng = "a direction the host keeps"
            neutral = num(p["neutral"]) if "neutral" in p else ""
            default = num(p["default"]) if "default" in p else ("required" if p.get("required") else "")
            step = num(p["step"]) if "step" in p else ""
            cls = ' class="fader-row"' if p["kind"] == "fader" else ""
            rows.append(f'<tr{cls}><td><code>{esc(p["key"])}</code></td><td>{esc(p["label"])}</td><td>{esc(p["kind"])}</td>'
                        f'<td>{esc(rng)}</td><td>{esc(default)}</td><td>{esc(step)}</td><td>{esc(neutral)}</td><td class="tip"><code>{esc(p.get("tip", ""))}</code></td></tr>')
        c = u.fn("code")(UnitContext(u, line(m["example"]), StandInHost())) if u.fn("code") and m.get("example") else {}
        funcs = [n for n in ("validate", "prepare", "edit", "attach", "read", "code") if u.fn(n)]
        src = "\n\n".join(textwrap.dedent(inspect.getsource(f)) for f in c.get("uses", []))
        code_block = ""
        if c.get("expr") or c.get("lines"):
            code_block = (f'<h3>What runs, for the example line</h3>\n<div class="term"><div class="label"><span class="raw">{esc(m["example"])}</span>'
                          f'<span>code(u)</span></div><pre><code>{esc(c.get("expr") or chr(10).join(c["lines"][:4] + (["..."] if len(c["lines"]) > 4 else [])))}'
                          + (f'\n<span class="c"># {esc(c["note"])}</span>' if c.get("note") else "") + '</code></pre></div>')
        if src:
            code_block += (f'\n<div class="term"><div class="label"><span class="raw">{esc(u.path.name)}</span><span>The function it uses</span></div>'
                           f'<pre><code>{esc(src.rstrip())}</code></pre></div>')
        refs = "".join(f"<li>{esc(r)}</li>" for r in m.get("references", []))
        badge = '<span class="meterbadge" title="A meter: it reads the model and leaves it unchanged">meter</span>' if m["category"] == "meter" else ""
        sections.append(f"""      <article class="unit reveal" id="{u.id}">
        <div class="unit-top">
          {card_frame(u, hint=True)}
          <div class="unit-main">
            <div class="unit-head"><h2><span class="vpre">{esc(vau.collection.prefix(u))}</span>{esc(m["title"])}</h2>{badge}<span class="id">{esc(m["id"])}</span>{space_tag(u)}</div>
            <p class="what">{esc(m["what"])}</p>
            {explain_slot(u)}
          </div>
        </div>
        <details class="unit-more">
        <summary>Parameters, help and code</summary>
        <dl class="facts">
          <dt>Example</dt><dd><code>{esc(m.get("example", ""))}</code></dd>
          {f'<dt>Inspired by</dt><dd>{esc(m["inspired_by"])}</dd>' if m.get("inspired_by") else ""}
          <dt>Needs</dt><dd>{"".join(f'<span class="chip" title="{esc(vau.CAPABILITIES.get(n, ""))}">{esc(n)}</span>' for n in u.needs())}</dd>
          <dt>Kind</dt><dd>category <code>{esc(m["category"])}</code>, level <code>{esc(m["level"])}</code>, site <code>{esc(m["site"])}</code>, space <code>{esc(u.public()["space"])}</code>, axis <code>{esc(m.get("axis", "any"))}</code>, targets {", ".join(f"<code>{esc(t)}</code>" for t in m["targets"]) or "none"}</dd>
          <dt>Functions</dt><dd>{", ".join(f"<code>{f}</code>" for f in funcs)}</dd>
          <dt>File</dt><dd><a href="{REPO}/blob/main/src/vau/units/{esc(u.path.name)}"><code>src/vau/units/{esc(u.path.name)}</code></a>, version {esc(str(m.get("version", "")))}, {esc(m.get("author", ""))}, {esc(m.get("licence", ""))}</dd>
          <dt>Conformance</dt><dd>{"passes <code>vau.testing.conformance</code>" if not bad else esc("; ".join(bad))}</dd>
        </dl>
        <h3>Parameters</h3>
        <div class="table-wrap"><table>
          <thead><tr><th>Key</th><th>Label</th><th>Kind</th><th>Range</th><th>Default</th><th>Step</th><th>Neutral</th><th>Tip</th></tr></thead>
          <tbody>
            {"".join(rows)}
          </tbody>
        </table></div>
        <h3>Help</h3>
        <p class="help">{m.get("help", "")}</p>
        {"<h3>References</h3><ul>" + refs + "</ul>" if refs else ""}
        {code_block}
        </details>
      </article>""")
    content = f"""    <svg width="0" height="0" style="position:absolute" aria-hidden="true">{CORE_DEFS}</svg>
    <div class="wrap">
      <p>Each section below is built from the unit's manifest (its <code>UNIT</code> dict) and its <code>code(u)</code> by <code>tools/build_site.py</code>, which also runs <code>vau.testing.conformance</code> on it. Neutral is the value at which the unit changes nothing; a unit set to all its neutral values leaves the model's output as it was.</p>
      <figure class="diagram">
        <a href="img/units.svg"><img src="img/units.svg" width="2698" height="726" alt="The eighteen units of the Core Collection drawn as strips on a desk, at their example settings: each with the top line a host draws, and its card in the look of the collection, with its knobs, its fader where it has one, and below it what it needs from a host."></a>
        <figcaption><b>The Core Collection as strips</b>, at the settings of their example lines; the green mark on a knob or fader is its neutral value.</figcaption>
      </figure>
      <nav class="unit-index" aria-label="Units">
{index}
      </nav>
{chr(10).join(sections)}
    </div>"""
    (DOCS / "units.html").write_text(page(
        "units.html", "VAU text · Vector Abliteration Units",
        "The Core Collection, the eighteen Vector Abliteration Units the package ships, from their manifests: what each does, its parameters with their ranges and neutral values, and what it needs from a host.",
        f"VAU text · the Core Collection · {len(us)} units in VAU {vau.__version__}", "VAU text",
        "The eighteen units the package ships, the Core Collection, on a language model: effects that act on the stream, units that act inside a block, and meters. Each is one file in <code>src/vau/units/</code>, and each figure animates the change its code makes on GPT-2 small. The same units tuned for an audio model are in <a href=\"audio.html\">VAU audio</a>.",
        content, scripts=["vau-explain.js", "vau-catalogue.js", "vau-card.js", "vau-cards.js"], styles=["vau-explain.css", "vau-card.css", "vau-core.css"]), encoding="utf-8")
    return us


# ---------------------------------------------------------------------------------------------
# Strips, drawn as a host's desk might draw them (the desk is dark in both of the site's themes)
# ---------------------------------------------------------------------------------------------

STRIP_W = 150
COL = {"desk": "#0c1020", "strip": "#1a1e27", "edge": "#2c313c", "well": "#11141b", "ink": "#e9eefb",
       "ink2": "#a9b3cf", "ink3": "#6f7a99", "amber": "#e3a43c", "track": "#363c4a", "neutral": "#3cc13c"}
FONT = "font-family:system-ui,-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
MONO = "font-family:ui-monospace,'SF Mono',Menlo,Consolas,monospace"
TARGET = {"layer": "Residual stream", "head": "Head", "attn": "Attention", "mlp": "MLP", "block": "Block"}


def _pt(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.sin(a), cy - r * math.cos(a)


def _arc(cx, cy, r, a0, a1):
    x0, y0 = _pt(cx, cy, r, a0)
    x1, y1 = _pt(cx, cy, r, a1)
    large = 1 if (a1 - a0) > 180 else 0
    return f"M{x0:.2f} {y0:.2f} A{r} {r} 0 {large} 1 {x1:.2f} {y1:.2f}"


def _frac(p, v):
    try:
        return min(1.0, max(0.0, (float(v) - p["min"]) / ((p["max"] - p["min"]) or 1)))
    except (TypeError, ValueError):
        return 0.0


# The Core Collection's look (src/vau/look/core.css), drawn in SVG: a blue enamelled card with
# chrome screws, black knobs in a ring of eleven white dots with a white pointer, white legends,
# black menus and a chrome fader cap. The host's frame and top line stay grey.
CORE_DEFS = ('<defs>'
             '<linearGradient id="vuPlate" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#24448c"/><stop offset="0.45" stop-color="#1f3d80"/><stop offset="1" stop-color="#1a356f"/></linearGradient>'
             '<radialGradient id="vuKnob" cx="0.5" cy="0.5" r="0.5" fx="0.41" fy="0.35"><stop offset="0" stop-color="#46484f"/><stop offset="0.35" stop-color="#1c1d21"/><stop offset="0.8" stop-color="#0a0b0c"/><stop offset="1" stop-color="#000"/></radialGradient>'
             '<linearGradient id="vuCap" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f6f7f9"/><stop offset="0.45" stop-color="#c9cdd3"/><stop offset="0.55" stop-color="#9ca2ab"/><stop offset="1" stop-color="#e1e4e8"/></linearGradient>'
             '<radialGradient id="vuScrew" fx="0.4" fy="0.35"><stop offset="0" stop-color="#f4f6f8"/><stop offset="0.45" stop-color="#b9bec6"/><stop offset="1" stop-color="#5d626a"/></radialGradient>'
             '<filter id="vuSoft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="0.25"/></filter>'
             '<filter id="vuShadow" x="-30%" y="-30%" width="160%" height="170%"><feDropShadow dx="0" dy="1.4" stdDeviation="1.1" flood-color="#000" flood-opacity="0.6"/></filter>'
             '</defs>')
VU = {"ink": "#ffffff", "dim": "#f1f4fa", "field": "#121418", "edge": "#05060a", "rule": "rgba(255,255,255,0.42)", "slot": "#04060c"}
LEGEND = f"{FONT};font-size:9.5px;font-weight:500;letter-spacing:0.07em"


def knob_svg(cx, cy, label, value, frac, neutral_frac=None, show_value=None):
    a = -135 + 270 * frac
    s = [f'<text x="{cx}" y="{cy - 21}" text-anchor="middle" style="{LEGEND}" fill="{VU["dim"]}">{esc(label.upper())}</text>']
    for k in range(11):                       # the printed scale: eleven white dots
        x, y = _pt(cx, cy, 14.5, -135 + 27 * k)
        s.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="0.95" fill="#fff"/>')
    if neutral_frac is not None:
        an = -135 + 270 * neutral_frac
        x0, y0 = _pt(cx, cy, 17, an)
        x1, y1 = _pt(cx, cy, 20.5, an)
        s.append(f'<line x1="{x0:.2f}" y1="{y0:.2f}" x2="{x1:.2f}" y2="{y1:.2f}" stroke="{COL["neutral"]}" stroke-width="2" stroke-linecap="round"/>')
    px, py = _pt(cx, cy, 9.5, a)
    s.append(f'<g filter="url(#vuShadow)"><circle cx="{cx}" cy="{cy}" r="11" fill="url(#vuKnob)" stroke="#000" stroke-width="1.6" stroke-dasharray="2.2 1.3"/>'
             f'<line x1="{cx}" y1="{cy}" x2="{px:.2f}" y2="{py:.2f}" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/></g>')
    s.append(f'<text x="{cx}" y="{cy + 29}" text-anchor="middle" style="{FONT};font-size:10.5px;font-weight:500" fill="{VU["ink"]}">{esc(show_value or value)}</text>')
    return "\n".join(s)


def big_knob_svg(cx, cy, label, value, frac, neutral_frac=None, ends=None):
    """The large knob (knob-big-1: 0 to 10 printed around it; knob-big-3: its range at the ends)."""
    a = -135 + 270 * frac
    s = [f'<text x="{cx}" y="{cy - 44}" text-anchor="middle" style="{LEGEND}" fill="{VU["dim"]}">{esc(label.upper())}</text>']
    if ends:
        for txt, deg in ((ends[0], -150), (ends[1], 150)):
            x, y = _pt(cx, cy, 31, deg)
            s.append(f'<text x="{x:.1f}" y="{y + 4:.1f}" text-anchor="middle" style="{FONT};font-size:7.5px;font-weight:600" fill="#f4f6fb">{esc(txt)}</text>')
    else:
        for k in range(11):
            x, y = _pt(cx, cy, 30, -135 + 27 * k)
            s.append(f'<text x="{x:.1f}" y="{y + 2.8:.1f}" text-anchor="middle" style="{FONT};font-size:7.5px;font-weight:600" fill="#f4f6fb">{k}</text>')
    for k in range(11):
        x, y = _pt(cx, cy, 22.5, -135 + 27 * k)
        s.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="0.95" fill="#fff"/>')
    if neutral_frac is not None:
        an = -135 + 270 * neutral_frac
        x0, y0 = _pt(cx, cy, 36, an)
        x1, y1 = _pt(cx, cy, 40, an)
        s.append(f'<line x1="{x0:.2f}" y1="{y0:.2f}" x2="{x1:.2f}" y2="{y1:.2f}" stroke="{COL["neutral"]}" stroke-width="2" stroke-linecap="round"/>')
    px, py = _pt(cx, cy, 15, a)
    s.append(f'<g filter="url(#vuShadow)"><circle cx="{cx}" cy="{cy}" r="18" fill="url(#vuKnob)" stroke="#000" stroke-width="2" stroke-dasharray="3.2 1.9"/>'
             f'<line x1="{cx}" y1="{cy}" x2="{px:.2f}" y2="{py:.2f}" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/></g>')
    s.append(f'<text x="{cx}" y="{cy + 50}" text-anchor="middle" style="{FONT};font-size:11px;font-weight:500" fill="{VU["ink"]}">{esc(value)}</text>')
    return "\n".join(s)


def selector_svg(cx, cy, label, choices, cur):
    """A rotary selector (selector-small, -med): a lever on a black body, its choices printed around it."""
    n = len(choices)
    spread = 54 if n <= 3 else 64
    s = [f'<text x="{cx}" y="{cy - 34}" text-anchor="middle" style="{LEGEND}" fill="{VU["dim"]}">{esc(label.upper())}</text>']
    k = choices.index(cur) if cur in choices else 0
    for i, c in enumerate(choices):
        deg = -spread + 2 * spread * i / (n - 1)
        x, y = _pt(cx, cy, 26, deg)
        s.append(f'<text x="{x:.1f}" y="{y + 2.8:.1f}" text-anchor="middle" style="{FONT};font-size:7.5px;font-weight:600;letter-spacing:0.3px" fill="#f4f6fb" fill-opacity="{1 if i == k else 0.55}">{esc(c.upper())}</text>')
    deg = -spread + 2 * spread * k / (n - 1)
    s.append(f'<g filter="url(#vuShadow)" transform="rotate({deg:.1f} {cx} {cy})"><path d="M{cx - 3.4} {cy} L{cx - 2.2} {cy - 17} Q{cx} {cy - 19.5} {cx + 2.2} {cy - 17} L{cx + 3.4} {cy} Z" fill="url(#vuKnob)" stroke="#000"/>'
             f'<line x1="{cx}" y1="{cy - 4}" x2="{cx}" y2="{cy - 15.5}" stroke="#fff" stroke-width="1.6" stroke-linecap="round"/></g>'
             f'<circle cx="{cx}" cy="{cy}" r="8" fill="url(#vuKnob)" stroke="#000" filter="url(#vuShadow)"/>')
    return "\n".join(s)


def select_svg(x, y, w, text, label=None):
    s = []
    if label:
        s.append(f'<text x="{x}" y="{y - 5}" style="{LEGEND}" fill="{VU["dim"]}">{esc(label.upper())}</text>')
    s.append(f'<rect x="{x}" y="{y}" width="{w}" height="20" rx="4" fill="{VU["field"]}" stroke="{VU["edge"]}"/>')
    s.append(f'<text x="{x + 7}" y="{y + 14}" style="{FONT};font-size:10px" fill="{VU["ink"]}">{esc(text)}</text>')
    s.append(f'<path d="M{x + w - 13} {y + 8} l3.5 4 l3.5 -4" fill="none" stroke="{VU["dim"]}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/>')
    return "\n".join(s)


def strip_layout(u):
    """Heights of a strip's parts before the fader: returns the y at which the fader may start."""
    y = 36 + 26                             # header, then the target select
    if u.m["targets"]:
        y += 66                             # the target's layer knob
    knobs = [p for p in u.m["params"] if p["kind"] in ("knob", "int")]
    sels = [p for p in u.m["params"] if p["kind"] == "choice" and 2 <= len(p["choices"]) <= 5]
    others = [p for p in u.m["params"] if p["kind"] in ("direction", "choice", "text", "toggle") and p not in sels]
    y += 66 * math.ceil(len(knobs) / 2) + 42 * len(others) + 62 * len(sels)
    return y


def strip_svg(u, H, number=None, activity=0, anchors=None):
    """One strip, at the origin, STRIP_W wide and H tall. `anchors`, if a dict, is filled with
    the centre of each part (title, target, each parameter's key, power, activity)."""
    m, vals = u.m, example_values(u)
    A = anchors if anchors is not None else {}
    W = STRIP_W
    s = [f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="8" fill="#1e2128" stroke="#2c303a"/>']   # the host's frame
    s.append(f'<path d="M1 30 H{W - 1} V{H - 9} Q{W - 1} {H - 1} {W - 9} {H - 1} H9 Q1 {H - 1} 1 {H - 9} Z" fill="url(#vuPlate)"/>'   # the card
             f'<line x1="1" y1="30" x2="{W - 1}" y2="30" stroke="#0b1b42"/><line x1="1" y1="31" x2="{W - 1}" y2="31" stroke="#fff" stroke-opacity="0.14"/>')
    for x in (9, W - 9):                      # two chrome screws at the foot
        s.append(f'<circle cx="{x}" cy="{H - 9}" r="3" fill="url(#vuScrew)" stroke="#10204a" stroke-width="0.6"/>')
    s.append(f'<line x1="18" y1="{H - 18}" x2="{W - 18}" y2="{H - 18}" stroke="#fff" stroke-opacity="0.07"/>'
             f'<text x="{W / 2}" y="{H - 7}" text-anchor="middle" style="{MONO};font-size:7px;font-weight:700;letter-spacing:2.2px" fill="#e9effa" fill-opacity="0.45">VAU</text>')
    s.append(f'<circle cx="15" cy="16" r="6" fill="{COL["amber"]}"/><circle cx="15" cy="16" r="6" fill="none" stroke="#f6c66d" stroke-opacity="0.6"/>')   # the host's top line
    A["power"] = (15, 16)
    tx = 27
    if number is not None:
        s.append(f'<text x="{tx}" y="20.5" style="{FONT};font-size:10.5px" fill="{COL["ink3"]}">{number}</text>')
        tx += 11
    pre = vau.collection.prefix(u)
    bar = m.get("short") or m["title"]      # the top bar takes the short title where the unit has one (SPEC 2)
    fs = min(12.5, (118 - tx) / (0.6 * (len(bar) + 0.8 * len(pre))))   # a long name is set smaller to fit before the activity meter
    s.append(f'<text x="{tx}" y="21" style="{FONT};font-size:{fs:.1f}px;font-weight:700" fill="{COL["ink"]}">'
             + (f'<tspan style="font-size:10px;font-weight:500" fill-opacity="0.75">{esc(pre)}</tspan>' if pre else "") + f'{esc(bar)}</text>')
    A["title"] = (tx + 34, 16)
    for i in range(4):                       # the activity meter: four bars, lit to `activity`
        h = 4 + 2.5 * i
        lit = i < activity
        s.append(f'<rect x="{122 + i * 5}" y="{23 - h}" width="3" height="{h}" rx="0.8" fill="{COL["neutral"] if lit else "#394052"}"/>')
    A["activity"] = (131, 17)
    y = 40
    t = vals.get("_target", (m["targets"][0], "6") if m["targets"] else None)
    if m["targets"]:
        s.append(select_svg(9, y, W - 18, TARGET.get(t[0], t[0])))
        A["target"] = (W / 2, y + 10)
        y += 26
        s.append(knob_svg(W / 2, y + 30, "Layer", t[1], 0.25 if t[1] != "all" else 1.0))
        A["layer"] = (W / 2, y + 30)
        y += 66
    knobs = [p for p in m["params"] if p["kind"] in ("knob", "int")]
    for r in range(0, len(knobs), 2):
        row = knobs[r:r + 2]
        xs = [W / 2] if len(row) == 1 else [W / 2 - 34, W / 2 + 34]
        for p, cx in zip(row, xs):
            v = vals[p["key"]]
            s.append(knob_svg(cx, y + 30, p["label"], v, _frac(p, v), _frac(p, p["neutral"]) if "neutral" in p else None))
            A[p["key"]] = (cx, y + 30)
        y += 66
    for p in m["params"]:
        if p["kind"] == "choice" and 2 <= len(p["choices"]) <= 5:        # a rotary selector, as the Core Collection draws it
            s.append(selector_svg(W / 2, y + 46, p["label"], [str(c) for c in p["choices"]], str(vals.get(p["key"]) or p["choices"][0])))
            A[p["key"]] = (W / 2, y + 40)
            y += 62
        elif p["kind"] in ("direction", "choice", "text"):
            s.append(select_svg(9, y + 14, W - 18, vals.get(p["key"]) or "", p["label"]))
            A[p["key"]] = (W / 2, y + 24)
            y += 42
    fp = next((p for p in m["params"] if p["kind"] == "fader"), None)
    if fp:                                   # the main parameter: a large knob, as the Core Collection draws it (knob-big-1 or -3)
        v = vals[fp["key"]]
        comp = vau.collection.interface("core").get("components", {})
        big3 = comp.get("units", {}).get(u.id, {}).get(fp["key"]) == "knob-big-3"
        cy = y + 62
        s.append(big_knob_svg(W / 2, cy, fp["label"], v, _frac(fp, v), _frac(fp, fp["neutral"]) if "neutral" in fp else None,
                              ends=(num(fp["min"]), num(fp["max"])) if big3 else None))
        A[fp["key"]] = (W / 2, cy)
    return "\n".join(s)


def build_units_svg(us):
    pad, gap, io = 18, 14, 26
    H = max(max(strip_layout(u) + (122 if any(p["kind"] == "fader" for p in u.m["params"]) else 30) for u in us), 300)
    W = pad * 2 + io * 2 + len(us) * STRIP_W + (len(us) - 1) * gap
    total_h = pad + H + 52
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {total_h}" width="{W}" height="{total_h}" role="img" aria-labelledby="t d">',
           f'<title id="t">The units of the Core Collection as strips on a desk</title>',
           f'<desc id="d">The Core Collection: {esc(", ".join(vau.collection.name(u) for u in us))}, in the collection\'s look, at the settings of their example lines, each with what it needs from a host. Generated from the units\' manifests by tools/build_site.py.</desc>',
           '<!-- Copyright (C) 2026 David M. Berry. SPDX-License-Identifier: GPL-3.0-or-later -->',
           CORE_DEFS,
           f'<rect width="{W}" height="{total_h}" rx="12" fill="{COL["desk"]}"/>']
    mid = pad + H / 2
    for label, x in (("IN", pad + io / 2 - 2), ("OUT", W - pad - io / 2 + 2)):
        out.append(f'<text x="{x}" y="{mid}" text-anchor="middle" transform="rotate(-90 {x} {mid})" style="{FONT};font-size:10px;letter-spacing:3px" fill="{COL["ink3"]}">{label}</text>')
    for i, u in enumerate(us):
        x = pad + io + i * (STRIP_W + gap)
        out.append(f'<g transform="translate({x} {pad})">')
        out.append(strip_svg(u, H))
        out.append("</g>")
        cx = x + STRIP_W / 2
        out.append(f'<text x="{cx}" y="{pad + H + 20}" text-anchor="middle" style="{MONO};font-size:11px" fill="{COL["amber"]}">{esc(u.id)}</text>')
        out.append(f'<text x="{cx}" y="{pad + H + 38}" text-anchor="middle" style="{MONO};font-size:10px" fill="{COL["ink2"]}">{esc(" · ".join(u.needs()))}</text>')
    out.append("</svg>")
    (DOCS / "img" / "units.svg").write_text("\n".join(out) + "\n", encoding="utf-8")
    return W, total_h


# ---------------------------------------------------------------------------------------------
# The anatomy of a unit: the Norm Shrink's manifest beside its strip
# ---------------------------------------------------------------------------------------------

def py(v) -> str:
    if isinstance(v, str):
        return '"' + v.replace('"', '\\"') + '"'
    if isinstance(v, list):
        return "[" + ", ".join(py(x) for x in v) + "]"
    return num(v)


def build_anatomy(us):
    u = next(x for x in us if x.id == "compressor")
    m = u.m
    # the manifest as it is written, abridged: each line with the part of the strip it becomes
    L = []                                   # (text, anchor key or None)
    L.append(("UNIT = {", None))
    L.append((f'    "vau": {m["vau"]}, "id": {py(m["id"])},', "id"))
    L.append((f'    "title": {py(m["title"])},', "title"))
    L.append((f'    "category": {py(m["category"])}, "level": {py(m["level"])},', None))
    what = m["what"]
    L.append((f'    "what": "{what[:34]}…",', None))
    L.append((f'    "site": {py(m["site"])}, "targets": {py(m["targets"])},', "target"))
    L.append((f'    "requires": {py(m["requires"])},', "requires"))
    L.append(('    "params": [', None))
    for p in m["params"]:
        keys = [k for k in ("min", "max", "default", "step", "neutral") if k in p]
        L.append((f'      {{"key": {py(p["key"])}, "label": {py(p["label"])}, "kind": {py(p["kind"])},', p["key"]))
        L.append(("         " + ", ".join(f'"{k}": {py(p[k])}' for k in keys) + "},", p["key"] + "+"))
    L.append(("    ],", None))
    L.append((f'    "example": {py(m["example"])},', "example"))
    if m.get("inspired_by"):
        L.append((f'    "inspired_by": {py(m["inspired_by"])},', None))
    L.append(("}", None))
    L.append(("", None))
    L.append(("def edit(u, layer):", "edit"))
    L.append(('    return compressor_edit(u.num("thresh") * …,', "edit+"))
    L.append(('                           u.num("ratio"), u.num("makeup"))', "edit+"))

    W = 1370
    lh, cx0, cy0 = 21, 38, 100
    code_w = 612
    s = 1.3                                   # the strip's scale
    sx, sy = 985, 108
    H = strip_layout(u) + 122
    Hh = int(max(cy0 + len(L) * lh, sy + H * s + 14) + 34)
    A = {}
    strip = strip_svg(u, H, number=1, activity=3, anchors=A)
    P = lambda k: (sx + A[k][0] * s, sy + A[k][1] * s)
    notes_x = sx + STRIP_W * s + 44

    css = """
  .bg { fill: #fcfcfb; stroke: #e2e0da; } .panel { fill: #f3f2ee; stroke: #dedbd3; } .ink { fill: #1d1e22; } .dim { fill: #66655f; }
  .key { fill: #9a5a08; } .str { fill: #1f7a3a; } .hl { fill: #a2600c; fill-opacity: 0.10; } .lead { stroke: #a2600c; }
  .dot { fill: #a2600c; } .host { stroke: #2a78d6; } .hostdot { fill: #2a78d6; } .hostink { fill: #2a78d6; } .desk { fill: #0c1020; }
  @media (prefers-color-scheme: dark) {
    .bg { fill: #14171e; stroke: #232833; } .panel { fill: #0e1016; stroke: #2a2f3a; } .ink { fill: #e4e6ec; } .dim { fill: #9aa0ad; }
    .key { fill: #e3a43c; } .str { fill: #7fd38f; } .hl { fill: #e3a43c; fill-opacity: 0.11; } .lead { stroke: #e3a43c; }
    .dot { fill: #e3a43c; } .host { stroke: #6aa8f5; } .hostdot { fill: #6aa8f5; } .hostink { fill: #6aa8f5; } .desk { fill: #090c16; }
  }"""
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {Hh}" width="{W}" height="{Hh}" role="img" aria-labelledby="t d">',
         '<title id="t">The anatomy of a unit</title>',
         '<desc id="d">The vNorm Shrink unit\'s manifest, abridged, beside the strip a host draws from it: the title, the target and its '
         'layer knob, two knobs, the large knob for its fader parameter, and the power light and activity meter that the host gives every strip. '
         'Generated by tools/build_site.py.</desc>',
         '<!-- Copyright (C) 2026 David M. Berry. SPDX-License-Identifier: GPL-3.0-or-later -->',
         f"<style>{css}\n  text {{ {FONT}; }} .mono {{ {MONO}; }}\n</style>", CORE_DEFS,
         f'<rect class="bg" x="0.5" y="0.5" width="{W - 1}" height="{Hh - 1}" rx="14"/>',
         f'<text class="dim" x="{cx0 - 14}" y="42" style="font-size:12px;letter-spacing:2px">THE MANIFEST · src/vau/units/compressor.py, abridged</text>',
         f'<text class="dim" x="{sx - 24}" y="42" style="font-size:12px;letter-spacing:2px">THE STRIP ON A HOST\'S DESK</text>',
         f'<rect class="panel" x="{cx0 - 16}" y="{cy0 - 28}" width="{code_w + 32}" height="{len(L) * lh + 26}" rx="8"/>',
         f'<rect class="desk" x="{sx - 24}" y="{sy - 14}" width="{STRIP_W * s + 48}" height="{H * s + 28}" rx="10"/>']

    def colour(text):
        parts = re.split(r'("[^"]*")', text)
        out = []
        for i, p in enumerate(parts):
            if p.startswith('"'):
                nxt = parts[i + 1] if i + 1 < len(parts) else ""
                cls = "key" if nxt.lstrip().startswith(":") else "str"
                out.append(f'<tspan class="{cls}">{esc(p)}</tspan>')
            else:
                out.append(esc(p))
        return "".join(out)

    rows = {}
    for i, (text, key) in enumerate(L):
        y = cy0 + i * lh
        if key:
            rows.setdefault(key.rstrip("+"), []).append(y)
        o.append(f'<text class="mono ink" x="{cx0}" y="{y}" style="font-size:13.5px" xml:space="preserve">{colour(text)}</text>')

    # each manifest line that becomes part of the strip, highlighted and led to the strip's edge
    # beside that part (the strip's edge, so that no lead crosses a control)
    edge = sx - 3
    fy = A["thresh"][1]
    leads = [(["title"], [A["title"][1]], "title → the strip's name"),
             (["target"], [A["target"][1], A["layer"][1]], "site, targets → the target and its layer"),
             (["ratio", "makeup"], [A["ratio"][1]], "knobs → knobs, two to a row"),
             (["thresh"], [fy], "fader → the large knob, the main control")]
    x0 = cx0 + code_w + 8
    for keys, ends, label in leads:
        for n, key in enumerate(keys):
            ys = rows[key]
            y0, y1 = min(ys) - 15, max(ys) + 6
            ym = (y0 + y1) / 2
            o.append(f'<rect class="hl" x="{cx0 - 8}" y="{y0}" width="{code_w + 16}" height="{y1 - y0}" rx="4"/>')
            for e in ends:
                ey = sy + e * s
                o.append(f'<path class="lead" d="M{x0} {ym} L{edge - 80} {ym} C{edge - 40} {ym} {edge - 40} {ey} {edge} {ey}" fill="none" stroke-width="1.4"/>'
                         f'<circle class="dot" cx="{edge}" cy="{ey}" r="3.5"/>')
            o.append(f'<circle class="dot" cx="{x0}" cy="{ym}" r="2.5"/>')
            if n == 0:
                o.append(f'<text class="key" x="{x0 + 12}" y="{ym - 8}" style="font-size:12px">{esc(label)}</text>')
    # the lines a host uses without drawing them
    for key, note in (("requires", "checked against what the host offers"), ("example", "the line a host adds to a chain"),
                      ("edit", "returns the edit the host hooks in")):
        o.append(f'<text class="dim" x="{x0 + 12}" y="{min(rows[key])}" style="font-size:12px;font-style:italic">{esc(note)}</text>')
    o.append(f'<g transform="translate({sx} {sy}) scale({s})">{strip}</g>')

    # what the host gives every strip
    px, py_ = P("power")
    ax, ay = P("activity")
    o.append(f'<path class="host" d="M{px} {py_ - 9} L{px} {sy - 26}" fill="none" stroke-width="1.4"/>'
             f'<circle class="hostdot" cx="{px}" cy="{py_}" r="3.5"/>')
    o.append(f'<text class="hostink" x="{px - 8}" y="{sy - 30}" text-anchor="end" style="font-size:12px">power light, from the host: on, or bypassed</text>')
    o.append(f'<path class="host" d="M{ax + 14} {ay} L{notes_x - 8} {ay}" fill="none" stroke-width="1.4"/>'
             f'<circle class="hostdot" cx="{ax + 14}" cy="{ay}" r="3.5"/>')
    for k, t in enumerate(("activity meter, from the", "host: how much the unit", "changes what it touches,", "measured in the run")):
        o.append(f'<text class="hostink" x="{notes_x}" y="{ay + 4 + k * 15}" style="font-size:12px">{t}</text>')
    ly = P("layer")[1]
    for k, t in enumerate(("the layer knob's range", "comes from the model", "the host has loaded")):
        o.append(f'<text class="dim" x="{notes_x}" y="{ly - 8 + k * 15}" style="font-size:12px">{t}</text>')
    ry = P("ratio")[1]
    o.append(f'<line x1="{notes_x}" y1="{ry - 4}" x2="{notes_x + 9}" y2="{ry - 4}" stroke="#3cc13c" stroke-width="2.4" stroke-linecap="round"/>'
             f'<text class="dim" x="{notes_x + 15}" y="{ry}" style="font-size:12px">neutral value</text>')
    for k, t in enumerate(("the threshold has no", "neutral value: ratio 1", "and makeup 1 leave the", "stream as it was")):
        o.append(f'<text class="dim" x="{notes_x}" y="{sy + fy * s - 22 + k * 15}" style="font-size:12px">{t}</text>')
    o.append("</svg>")
    (DOCS / "img" / "anatomy.svg").write_text("\n".join(o) + "\n", encoding="utf-8")


def fill_index(us):
    """The unit cards on the home page, between its units markers."""
    f = DOCS / "index.html"
    text = f.read_text(encoding="utf-8")
    a, b = "<!-- cards:start -->", "<!-- cards:end -->"
    by = {u.id: u for u in us}
    i, j = text.index(a) + len(a), text.index(b)
    text = text[:i] + "\n" + "\n".join("        " + card_frame(by[k], caption=True) for k in ("compressor", "multiband")) + "\n" + text[j:]
    cards = "\n".join(
        f'        <a class="card" href="units.html#{u.id}"><h3><span class="vpre">{esc(vau.collection.prefix(u))}</span>{esc(u.m["title"])}{' <span class="meterbadge">meter</span>' if u.m["category"] == "meter" else ""}</h3><p>{esc(u.m["what"])}.</p>'
        f'<span class="after">{esc(u.public()["space"])} · {"inspired by " + esc(u.m["inspired_by"]) + " · " if u.m.get("inspired_by") else ""}needs {esc(", ".join(u.needs()))}</span></a>' for u in us)
    a, b = "<!-- units:start -->", "<!-- units:end -->"
    i, j = text.index(a) + len(a), text.index(b)
    f.write_text(text[:i] + "\n" + cards + "\n" + text[j:], encoding="utf-8")


# ---------------------------------------------------------------------------------------------
# VAU audio: the Audio Collection, with each unit's sweep on the model it was tuned on
# ---------------------------------------------------------------------------------------------

AUDIO_CAPS = {"stream", "output", "ordered", "stats", "pca", "directions", "contrasts"}


def audio_values(u) -> dict:
    """The values an Audio Collection card starts at: the collection's defaults and placement, and
    the host features it sets (Keep size)."""
    vals = {p["key"]: num(p["default"]) for p in u.m["params"] if "default" in p}
    vals.update({k: num(v) for k, v in (u.m.get("host_defaults") or {}).items()})
    t = u.m["targets"][0] if u.m["targets"] else None
    if t:
        pd = u.m.get("place_default", 6)
        vals["_target"] = [t, str(pd)]
    return vals


def tuning_rows(u, core) -> str:
    """What the collection changes, setting by setting, beside the Core Collection's."""
    rows = []
    cm = {p["key"]: p for p in core.m["params"]}
    if u.m["title"] != core.m["title"]:
        rows.append(f'<tr><td>Name</td><td>{esc(vau.collection.name(core))}</td><td>{esc(u.m["title"])}</td></tr>')
    for p in u.m["params"]:
        c = cm.get(p["key"], {})
        for k, word in (("default", "default"), ("max", "top of the range")):
            if k in p and p.get(k) != c.get(k):
                rows.append(f'<tr><td>{esc(p["label"])}, {word}</td><td>{esc(num(c.get(k, "")))}</td><td>{esc(num(p[k]))}</td></tr>')
        if p.get("hidden") and not c.get("hidden"):
            rows.append(f'<tr><td>{esc(p["label"])}</td><td>shown</td><td>hidden: it has no effect on this model</td></tr>')
    for k, v in (u.m.get("host_defaults") or {}).items():
        label = next((h["label"] for h in vau.hostfx.HOST_PARAMS if h["key"] == k), k)
        rows.append(f'<tr><td>{esc(label)} (host feature)</td><td>off</td><td>{"on" if v else "off"}</td></tr>')
    if "place_default" in u.m:
        rows.append(f'<tr><td>Placement</td><td>{esc(str(example_values(core).get("_target", ("", ""))[1]))}</td><td>{esc(str(u.m["place_default"]))}</td></tr>')
    return "".join(rows)


def build_audio():
    reg = vau.Registry(collection="audio").load()
    if reg.errors:
        raise SystemExit(f"Audio Collection units failed to load: {reg.errors}")
    core = vau.Registry().load()
    look = vau.collection.interface("audio")
    tm = vau.collection.tuning("audio")["model"]
    byid = {u.id: u for u in reg}
    index, sections = [], []
    for g in look["groups"]:
        index.append(f'        <span class="ui-cat">{esc(g["title"])}</span>')
        for uid in g["units"]:
            u = byid[uid]
            m = u.m
            index.append(f'        <a href="#{u.id}">{esc(m["title"])}</a>')
            vals = audio_values(u)
            bar = esc(m.get("short") or m["title"])
            card = (f'<figure class="uc"><div class="uc-strip"><div class="uc-top"><span class="uc-led"></span><b>{bar}</b></div>'
                    f'<div class="uc-card" data-vau-card="{u.id}" data-values="{esc(json.dumps(vals))}"></div></div>'
                    f'<p class="uc-hint">When a control is turned, the sweep beside it marks the nearest setting it was recorded at.</p></figure>')
            rows = []
            for p in m["params"]:
                if p.get("hidden"):
                    continue
                rng = f'{num(p["min"])} to {num(p["max"])}' if "min" in p else (", ".join(map(str, p["choices"])) if p.get("choices") else "")
                if p["kind"] == "direction":
                    rng = "a direction the host keeps"
                safe = (f'{num(p["safe"][0])} to {num(p["safe"][1])}' if p.get("safe") else "")
                rows.append(f'<tr><td><code>{esc(p["key"])}</code></td><td>{esc(p["label"])}</td><td>{esc(rng)}</td><td>{esc(num(p.get("default", "")))}</td>'
                            f'<td>{esc(safe)}</td><td class="tip"><code>{esc(p.get("tip", ""))}</code></td></tr>')
            note = f'<p class="au-note">{esc(m["note"])}</p>' if m.get("note") else ""
            sections.append(f"""      <article class="unit reveal" id="{u.id}">
        <div class="unit-top">
          {card}
          <div class="unit-main">
            <div class="unit-head"><h2>{esc(m["title"])}</h2><span class="id">{esc(m["id"])}</span>{space_tag(u)}</div>
            <p class="what">{esc(m["what"])}</p>
            <div class="au-listen" data-au="{u.id}"></div>
            {note}
          </div>
        </div>
        <details class="unit-more">
        <summary>Tuning, presets and parameters</summary>
        <h3>What the collection changes</h3>
        <div class="table-wrap"><table><thead><tr><th>Setting</th><th>Core Collection</th><th>Audio Collection</th></tr></thead><tbody>{tuning_rows(u, core.get(u.id)) or '<tr><td colspan="3">nothing beyond its measured ranges</td></tr>'}</tbody></table></div>
        {presets_table(u)}
        <h3>Parameters</h3>
        <div class="table-wrap"><table>
          <thead><tr><th>Key</th><th>Label</th><th>Range</th><th>Default</th><th>Held on the model</th><th>Tip</th></tr></thead>
          <tbody>{"".join(rows)}</tbody>
        </table></div>
        <p class="small">Held on the model is the part of the range in which the sound neither fell silent nor overdrove on the seeds measured. {f'Measured placements: {esc(", ".join(map(str, m["places"])))}.' if m.get("places") else ""}</p>
        <h3>Help</h3>
        <p class="help">{m.get("help", "")}</p>
        </details>
      </article>""")
    content = f"""    <svg width="0" height="0" style="position:absolute" aria-hidden="true">{CORE_DEFS}</svg>
    <div class="wrap">
      <p>The Audio Collection is the Core Collection's units tuned for an audio model: the same files and the same edits, with the names, defaults, ranges, host-feature settings and placements that were found to work on {esc(tm["name"])}, where a position is {esc(tm["positions"])} and the first position holds no attention sink. A host loads it with <code>vau.Registry(collection="audio")</code>, and everything it changes is in one file, <a href="{REPO}/blob/main/src/vau/collections/audio.json"><code>src/vau/collections/audio.json</code></a> (<a href="spec.html#5h-the-audio-collection-and-mlx-versions">SPEC 5h</a>). Hosts whose model runs in MLX can use <code>vau.mlx</code>, the MLX versions of Neuron, Quantise and Abliterate.</p>
      <p>Each sweep is {esc(tm["name"])} playing a warm drone (seed 1), rendered once and recorded, with one control moved at a time from the unit's example line and the others held where they were. <b>Original</b> is the model unchanged, and a setting marked <span class="au-bad-key">!</span> fell silent or overdrove. The sweeps start from the Core Collection's example lines, which are not this collection's defaults; indeed, it was the settings at which Lookback and Running Average fell silent that led the collection to turn Keep size on for both. The presets' own lines were not rendered, so choosing a preset marks the nearest setting of each control.</p>
      <nav class="unit-index" aria-label="Units">
{chr(10).join(index)}
      </nav>
{chr(10).join(sections)}
    </div>"""
    (DOCS / "audio.html").write_text(page(
        "audio.html", "VAU audio · Vector Abliteration Units",
        f"The Audio Collection: the Vector Abliteration Units tuned for an audio model, {tm['name']}, with each unit's sweep to listen to, its presets and what the collection changes.",
        f"VAU audio · the Audio Collection · {len(byid)} units in VAU {vau.__version__}", "VAU audio",
        f"{NUMWORD.get(len(byid), str(len(byid))).capitalize()} of the same units, tuned for an audio model, {esc(tm['name'])}, and recorded on it. Each has the names, defaults and ranges that work there, the presets measured on the model, and a sweep to listen to. For the units on a language model, see <a href=\"units.html\">VAU text</a>.",
        content, scripts=["vau-catalogue-audio.js", "vau-audio.js", "vau-card.js", "vau-cards.js", "vau-listen.js"], styles=["vau-card.css", "vau-core.css"]), encoding="utf-8")
    return list(byid.values())


def main():
    (DOCS / "img").mkdir(parents=True, exist_ok=True)
    build_spec()
    build_explain(units())
    build_look()
    us = build_units()
    w, h = build_units_svg(us)
    build_anatomy(us)
    fill_index(us)
    au = build_audio()
    print(f"wrote docs/audio.html ({len(au)} units), docs/spec.html, docs/units.html ({len(us)} units), docs/img/units.svg ({w}x{h}), docs/img/anatomy.svg, docs/vau-core.css, and the unit cards in docs/index.html")


if __name__ == "__main__":
    main()
