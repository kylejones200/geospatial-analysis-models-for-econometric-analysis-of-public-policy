#!/usr/bin/env python3
"""Build a paste-ready HTML page for the Medium editor and serve it locally.

Medium does not parse pasted markdown. It does accept pasted rich text.
Open the page, use Copy title / Copy subtitle / Copy article body, paste into Medium.
"""

from __future__ import annotations

import html
import json
import re
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTICLE = ROOT / "ARTICLE.md"
OUT = ROOT / "build" / "medium" / "index.html"

PAGE = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — paste-ready</title>
<style>
 :root {{ color-scheme: light; }}
 body {{ margin:0; background:#f6f6f4; color:#1a1a1a;
        font:16px/1.4 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }}
 header {{ position:sticky; top:0; background:#1a1a1a; color:#fff; padding:14px 20px;
          display:flex; gap:10px; align-items:center; flex-wrap:wrap; z-index:5; }}
 header .t {{ font-weight:600; font-size:14px; margin-right:auto; max-width:42%; }}
 button {{ font:inherit; font-size:13px; padding:7px 13px; border:0; border-radius:5px;
          background:#1a8917; color:#fff; cursor:pointer; }}
 button.alt {{ background:#444; }}
 button:active {{ transform:translateY(1px); }}
 #ok {{ color:#7ee787; font-size:13px; }}
 main {{ max-width:740px; margin:28px auto 80px; padding:0 20px; }}
 .card {{ background:#fff; padding:36px 44px; border-radius:8px;
         box-shadow:0 1px 3px rgba(0,0,0,.10); }}
 #subtitle {{ font-family:Georgia,"Times New Roman",serif; font-size:22px; line-height:1.4;
             color:#555; margin:0 0 1.4em; font-style:italic; }}
 #body {{ font-family:Georgia,"Times New Roman",serif; font-size:20px; line-height:1.58;
         color:#242424; }}
 #body h2 {{ font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
            font-size:28px; line-height:1.25; margin:1.9em 0 .5em; letter-spacing:-.015em; }}
 #body h3 {{ font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
            font-size:21px; line-height:1.3; margin:1.6em 0 .4em; color:#3a3a3a; }}
 #body p, #body li {{ margin:0 0 1.1em; }}
 #body ul, #body ol {{ padding-left:1.4em; }}
 #body a {{ color:#1a8917; }}
 #body code {{ font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:.86em;
              background:#f2f2f0; padding:.12em .35em; border-radius:3px; }}
 #body pre {{ background:#f4f4f1; border-radius:6px; padding:16px 18px; overflow:auto;
             font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:14px;
             line-height:1.45; margin:0 0 1.3em; }}
 #body pre code {{ background:transparent; padding:0; font-size:inherit; }}
 #body strong {{ font-weight:700; }}
 .fig {{ background:#fff8dc; border:2px dashed #c9a227; border-radius:6px;
        padding:14px 18px; margin:1.5em 0; font-family:-apple-system,sans-serif;
        font-size:15px; line-height:1.5; color:#5a4a10; }}
 .fig b {{ display:block; font-size:13px; letter-spacing:.06em; text-transform:uppercase;
          color:#8a6d1f; margin-bottom:5px; }}
 .fig .cap {{ margin-top:7px; font-style:italic; }}
 .fig .path {{ margin-top:7px; font-family:ui-monospace,Menlo,monospace; font-size:12px;
              color:#7a6520; word-break:break-all; }}
 .hint {{ max-width:740px; margin:0 auto; padding:16px 20px 0; font-size:14px; color:#555; }}
 .hint ol {{ padding-left:1.3em; }} .hint li {{ margin:.3em 0; }}
</style>
<header>
  <span class="t">{title_esc}</span>
  <button onclick="copyTitle()" class="alt">Copy title</button>
  <button onclick="copySubtitle()" class="alt">Copy subtitle</button>
  <button onclick="copyBody()">Copy article body</button>
  <span id="ok"></span>
</header>
<div class="hint"><ol>
  <li><b>Copy title</b> → Medium title field.</li>
  <li><b>Copy subtitle</b> → Medium subtitle field.</li>
  <li><b>Copy article body</b> → click the Medium body and paste (Cmd+V). Headings, lists, and code keep formatting.</li>
  <li>Replace each yellow <b>FIGURE</b> marker: drag the PNG from the path shown, add the caption, delete the marker.</li>
</ol></div>
<main><div class="card">
<div id="subtitle">{subtitle_esc}</div>
<div id="body">
{body}
</div>
</div></main>
<script>
const TITLE = {title_js};
const SUBTITLE = {subtitle_js};
function flash(m){{ const o=document.getElementById('ok'); o.textContent=m;
  setTimeout(()=>o.textContent='',2400); }}
async function copyTitle(){{
  try {{ await navigator.clipboard.writeText(TITLE); flash('Title copied'); }}
  catch(e) {{ flash('Copy failed'); }}
}}
async function copySubtitle(){{
  try {{ await navigator.clipboard.writeText(SUBTITLE); flash('Subtitle copied'); }}
  catch(e) {{ flash('Copy failed'); }}
}}
async function copyBody(){{
  const el = document.getElementById('body');
  try {{
    await navigator.clipboard.write([new ClipboardItem({{
      'text/html': new Blob([el.innerHTML], {{type:'text/html'}}),
      'text/plain': new Blob([el.innerText], {{type:'text/plain'}})
    }})]);
    flash('Body copied — paste into Medium');
  }} catch(e) {{
    const r=document.createRange(); r.selectNodeContents(el);
    const s=getSelection(); s.removeAllRanges(); s.addRange(r);
    flash('Selected — press Cmd+C');
  }}
}}
</script>
</html>
"""


def table_to_list(text: str) -> str:
    lines = text.split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        if lines[i].startswith("|") and i + 1 < len(lines) and re.match(
            r"^\|[-: |]+\|$", lines[i + 1]
        ):
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip("|").split("|")]
                if len(cells) >= 2:
                    out.append(f"- **{cells[0]}** — {cells[1]}")
                i += 1
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out)


def inline(text: str) -> str:
    text = re.sub(
        r"\*\*(.+?)\*\*",
        lambda m: f"<strong>{html.escape(m.group(1))}</strong>",
        text,
    )
    text = re.sub(
        r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)",
        lambda m: f"<em>{html.escape(m.group(1))}</em>",
        text,
    )
    text = re.sub(
        r"`([^`]+)`",
        lambda m: f"<code>{html.escape(m.group(1))}</code>",
        text,
    )
    text = re.sub(
        r"\[([^\]]+)\]\((https?://[^)]+)\)",
        lambda m: f'<a href="{html.escape(m.group(2))}">{html.escape(m.group(1))}</a>',
        text,
    )
    text = re.sub(
        r"(?<![\"'>])(https://(?:github\.com/kylejones200/[^\s<]+|publish\.data\.ca\.gov/[^\s<]+|d1\.awsstatic\.com/[^\s<]+))",
        lambda m: f'<a href="{html.escape(m.group(1))}">{html.escape(m.group(1))}</a>',
        text,
    )
    return text


def fig_marker(n: int, rel: str, caption: str) -> str:
    abs_path = (ROOT / rel).resolve()
    return (
        f'<div class="fig"><b>Figure {n} — drag in, then delete this box</b>'
        f"<div>{html.escape(rel)}</div>"
        f'<div class="cap">Caption: {html.escape(caption)}</div>'
        f'<div class="path">{html.escape(str(abs_path))}</div></div>'
    )


def extract_fences(md: str) -> tuple[str, dict[str, str]]:
    fences: dict[str, str] = {}

    def repl(m: re.Match[str]) -> str:
        key = f"@@FENCE{len(fences)}@@"
        lang = m.group(1) or ""
        code = m.group(2).strip("\n")
        fences[key] = (
            f'<pre><code class="language-{html.escape(lang)}">'
            f"{html.escape(code)}</code></pre>"
        )
        return f"\n\n{key}\n\n"

    cleaned = re.sub(r"```(\w*)\n(.*?)```", repl, md, flags=re.S)
    return cleaned, fences


def md_to_body(md: str) -> str:
    md, fences = extract_fences(md)
    blocks = re.split(r"\n\n+", md.strip())
    html_parts: list[str] = []
    for block in blocks:
        block = block.strip()
        if not block or block == "---":
            continue
        if block in fences:
            html_parts.append(fences[block])
            continue
        if block.startswith("### "):
            html_parts.append(f"<h3>{inline(block[4:].strip())}</h3>")
            continue
        if block.startswith("## "):
            html_parts.append(f"<h2>{inline(block[3:].strip())}</h2>")
            continue
        if re.match(r"^>\s?", block):
            quote = " ".join(
                re.sub(r"^>\s?", "", line) for line in block.split("\n")
            )
            html_parts.append(f"<blockquote><p>{inline(quote)}</p></blockquote>")
            continue
        if block.startswith("1. "):
            items = []
            for line in block.split("\n"):
                m = re.match(r"^\d+\.\s+(.*)$", line.strip())
                if m:
                    items.append(f"<li>{inline(m.group(1))}</li>")
            html_parts.append("<ol>" + "".join(items) + "</ol>")
            continue
        if block.startswith("- "):
            items = []
            for line in block.split("\n"):
                if line.startswith("- "):
                    items.append(f"<li>{inline(line[2:].strip())}</li>")
            html_parts.append("<ul>" + "".join(items) + "</ul>")
            continue
        html_parts.append(f"<p>{inline(block)}</p>")
    return "\n".join(html_parts)


def build() -> tuple[str, str, Path]:
    raw = ARTICLE.read_text(encoding="utf-8")
    lines = raw.splitlines()
    title = lines[0].lstrip("# ").strip()
    subtitle = "Hint: prioritize fleet electrification where people and pollution meet"

    body_md = "\n".join(lines[1:])
    body_md = re.sub(r"^\*\*Hint:.*?\*\*\s*$", "", body_md, flags=re.M)
    body_md = re.sub(r"^\*Corrected draft.*\*\s*$", "", body_md, flags=re.M)
    body_md = table_to_list(body_md)
    body_html = md_to_body(body_md)

    inserts = [
        (
            "<h2>Map Density and Pollution</h2>",
            fig_marker(
                1,
                "outputs/population_density.png",
                "Population density by census tract — San Diego County (CalEnviroScreen 5.0)",
            ),
        ),
        (
            "<h2>Moran’s I on PM2.5</h2>",
            fig_marker(
                2,
                "outputs/pollution_levels.png",
                "PM2.5 by census tract — San Diego County (CalEnviroScreen 5.0)",
            ),
        ),
        (
            "<h2>Policy Implications</h2>",
            fig_marker(
                3,
                "outputs/priority_areas.png",
                "Fleet EV priority score: density × asthma × PM2.5 / income proxy (poverty)",
            ),
        ),
    ]
    for marker, fig in inserts:
        if marker in body_html:
            # place figure after the section heading for density; before Moran/policy
            if "Map Density" in marker:
                body_html = body_html.replace(marker, marker + fig, 1)
            else:
                body_html = body_html.replace(marker, fig + marker, 1)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        PAGE.format(
            title=title,
            title_esc=html.escape(title),
            subtitle_esc=html.escape(subtitle),
            title_js=json.dumps(title),
            subtitle_js=json.dumps(subtitle),
            body=body_html,
        ),
        encoding="utf-8",
    )
    return title, subtitle, OUT


def serve(port: int = 8767) -> None:
    build()
    root = OUT.parent

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(root), **kwargs)

        def log_message(self, fmt: str, *args) -> None:
            sys.stderr.write("  " + (fmt % args) + "\n")

    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/"
    print(f"Paste-ready article: {url}")
    print("Copy title → subtitle → body into Medium. Ctrl+C to stop.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--build-only":
        title, subtitle, dest = build()
        print(f"Built {dest}")
        print(f"Title: {title}")
        print(f"Subtitle: {subtitle}")
    else:
        port = int(sys.argv[1]) if len(sys.argv) > 1 else 8767
        serve(port)
