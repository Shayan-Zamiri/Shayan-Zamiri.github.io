#!/usr/bin/env python3
"""Generate resume/resume.html and static/ShayanZamiri_CV_GameProgrammer.pdf from data/resume.yaml."""

from __future__ import annotations

import html
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "resume.yaml"
HTML_OUT = ROOT / "resume" / "resume.html"
PDF_OUT = ROOT / "static" / "ShayanZamiri_CV_GameProgrammer.pdf"

BROWSER_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def render_inline_md(text: str) -> str:
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc(text))


def linkify_highlight(text: str, project_link: dict | None) -> str:
    rendered = render_inline_md(text)
    if not project_link:
        return rendered
    url = esc(project_link["url"])
    for token in ("Wise Feline", "Wizard of Legend 2"):
        if token in rendered:
            rendered = rendered.replace(
                token,
                f'<a href="{url}"><strong>{token}</strong></a>',
                1,
            )
            break
    return rendered


def render_html(data: dict) -> str:
    p = data["profile"]

    skill_rows = []
    for grp in data["skills"]:
        names = ", ".join(esc(item["name"]) for item in grp["items"])
        skill_rows.append(
            f"""
            <div class="skill-row">
              <div class="skill-cat">{esc(grp["group"])}</div>
              <div class="skill-list">{names}</div>
            </div>
            """
        )

    exp_blocks = []
    for exp in data["experience"]:
        company_name = esc(exp["company"])
        if exp.get("url"):
            company_html = f'<a class="company-link" href="{esc(exp["url"])}">{company_name}</a>'
        else:
            company_html = f'<span class="company-name">{company_name}</span>'

        meta_parts = []
        if exp.get("project_badge"):
            meta_parts.append(f'<span class="meta-project">{esc(exp["project_badge"])}</span>')
        if exp.get("location"):
            meta_parts.append(f'<span class="meta-text">{esc(exp["location"])}</span>')
        if exp.get("total_duration"):
            meta_parts.append(f'<span class="meta-duration">{esc(exp["total_duration"])}</span>')

        meta_html = " &middot; ".join(meta_parts) if meta_parts else ""

        role_rows = []
        for role in exp["roles"]:
            role_rows.append(
                f"""
                <div class="role-row">
                  <div class="role-left">
                    <span class="role-title">{esc(role["title"])}</span>
                    <span class="role-type">({esc(role["type"])})</span>
                  </div>
                  <div class="role-period">{esc(role["period"])}</div>
                </div>
                """
            )

        proj_link = exp.get("project_link")
        bullets = []
        linked_once = False
        for h in exp["highlights"]:
            if proj_link and not linked_once and (
                "Wise Feline" in h or "Wizard of Legend 2" in h
            ):
                b_html = linkify_highlight(h, proj_link)
                linked_once = True
            else:
                b_html = render_inline_md(h)
            bullets.append(f"<li>{b_html}</li>")

        exp_blocks.append(
            f"""
            <article class="exp-item">
              <div class="exp-head">
                <div class="exp-company">{company_html}</div>
                <div class="exp-meta">{meta_html}</div>
              </div>
              <div class="roles">{"".join(role_rows)}</div>
              <ul class="bullets">{"".join(bullets)}</ul>
            </article>
            """
        )

    selected_projects = [proj for proj in data["projects"] if not proj.get("commercial")]
    project_blocks = []
    for proj in selected_projects:
        links_html = " &middot; ".join(
            f'<a href="{esc(lnk["url"])}">{esc(lnk["label"])}</a>'
            for lnk in proj.get("links", [])
        )
        tags_str = " &middot; ".join(esc(t) for t in proj.get("tags", []))
        proj_bullets = "".join(
            f"<li>{render_inline_md(b)}</li>" for b in proj.get("bullets", [])[:2]
        )
        project_blocks.append(
            f"""
            <article class="proj-item">
              <div class="proj-head">
                <div class="proj-title">{esc(proj["short_title"])}</div>
                <div class="proj-links">{links_html}</div>
              </div>
              <div class="proj-tags">{tags_str}</div>
              <ul class="bullets">{proj_bullets}</ul>
            </article>
            """
        )

    edu_items = []
    for edu in data["education"]:
        edu_items.append(
            f"""
            <div class="edu-item">
              <div class="edu-row">
                <span class="edu-degree">{esc(edu["degree"])}</span>
                <span class="edu-period">{esc(edu["period"])}</span>
              </div>
              <div class="edu-sub">{esc(edu["institution"])}</div>
            </div>
            """
        )

    honor_items = "".join(f"<li>{esc(h)}</li>" for h in data["honors"])

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(p["name"])} — Resume</title>
  <style>
    @page {{
      size: A4;
      margin: 14mm 15mm;
    }}

    * {{
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }}

    body {{
      font-family: "Segoe UI", "Inter", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
      color: #171615;
      background: #ffffff;
      font-size: 10pt;
      line-height: 1.48;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }}

    a {{
      color: #2f577d;
      text-decoration: none;
    }}

    a:hover {{
      text-decoration: underline;
    }}

    strong {{
      color: #111110;
      font-weight: 600;
    }}

    .page {{
      width: 100%;
      max-width: 180mm;
      margin: 0 auto;
    }}

    /* Header */
    .header {{
      display: flex;
      justify-content: space-between;
      align-items: flex-end;
      padding-bottom: 10pt;
      border-bottom: 1.5pt solid #2f577d;
      margin-bottom: 14pt;
      gap: 14pt;
    }}

    .name {{
      font-size: 22pt;
      font-weight: 700;
      letter-spacing: -0.02em;
      color: #171615;
      line-height: 1.1;
    }}

    .headline {{
      font-size: 10.2pt;
      font-weight: 600;
      color: #2f577d;
      margin-top: 3pt;
      white-space: nowrap;
    }}

    .contact-col {{
      text-align: right;
      font-size: 9pt;
      line-height: 1.55;
      color: #46433d;
      white-space: nowrap;
    }}

    .contact-col .sep {{
      color: #b0aca2;
      margin: 0 4pt;
    }}

    /* Sections */
    .section {{
      margin-bottom: 15pt;
    }}

    .section:last-child {{
      margin-bottom: 0;
    }}

    .section-title {{
      font-size: 9.8pt;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.07em;
      color: #9a542d;
      border-bottom: 0.75pt solid #d8d4cb;
      padding-bottom: 3pt;
      margin-bottom: 8pt;
      break-after: avoid;
    }}

    .summary {{
      color: #2c2a27;
      font-size: 9.9pt;
      line-height: 1.52;
    }}

    /* Skills */
    .skills-grid {{
      display: flex;
      flex-direction: column;
      gap: 5pt;
    }}

    .skill-row {{
      display: grid;
      grid-template-columns: 145pt 1fr;
      gap: 10pt;
      align-items: baseline;
    }}

    .skill-cat {{
      font-weight: 700;
      color: #171615;
      font-size: 9.4pt;
    }}

    .skill-list {{
      color: #33312d;
      font-size: 9.4pt;
    }}

    /* Work Experience */
    .exp-item {{
      margin-bottom: 12pt;
      break-inside: avoid;
    }}

    .exp-item:last-child {{
      margin-bottom: 0;
    }}

    .exp-head {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 10pt;
      margin-bottom: 2.5pt;
    }}

    .exp-company {{
      font-size: 11pt;
      font-weight: 700;
      color: #171615;
    }}

    .company-link {{
      color: #171615;
      border-bottom: 0.75pt solid #cbd5e1;
    }}

    .exp-meta {{
      font-size: 8.8pt;
      color: #6b6860;
      text-align: right;
    }}

    .meta-project {{
      color: #9a542d;
      font-weight: 500;
    }}

    .meta-duration {{
      font-weight: 600;
      color: #33312d;
    }}

    .roles {{
      margin-bottom: 4.5pt;
    }}

    .role-row {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 10pt;
      line-height: 1.4;
    }}

    .role-title {{
      font-weight: 600;
      color: #2f577d;
      font-size: 9.9pt;
    }}

    .role-type {{
      color: #6b6860;
      font-size: 8.9pt;
      margin-left: 3pt;
    }}

    .role-period {{
      font-size: 9pt;
      font-weight: 600;
      color: #46433d;
      white-space: nowrap;
    }}

    .bullets {{
      list-style: disc;
      padding-left: 14pt;
      color: #2c2a27;
    }}

    .bullets li {{
      margin-bottom: 3.5pt;
      font-size: 9.5pt;
      line-height: 1.46;
    }}

    .bullets li:last-child {{
      margin-bottom: 0;
    }}

    /* Page 2 Start */
    .page-break {{
      break-before: page;
    }}

    /* Selected Projects */
    .proj-item {{
      margin-bottom: 11pt;
      break-inside: avoid;
    }}

    .proj-item:last-child {{
      margin-bottom: 0;
    }}

    .proj-head {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 10pt;
      margin-bottom: 1.5pt;
    }}

    .proj-title {{
      font-size: 10.4pt;
      font-weight: 700;
      color: #171615;
    }}

    .proj-links {{
      font-size: 8.8pt;
      white-space: nowrap;
    }}

    .proj-tags {{
      font-size: 8.5pt;
      color: #6b6860;
      margin-bottom: 4pt;
    }}

    /* Education & Honors */
    .edu-block {{
      break-inside: avoid;
    }}

    .edu-item {{
      margin-bottom: 7pt;
    }}

    .edu-item:last-child {{
      margin-bottom: 0;
    }}

    .edu-row {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 10pt;
    }}

    .edu-degree {{
      font-weight: 700;
      color: #171615;
      font-size: 9.8pt;
    }}

    .edu-period {{
      font-size: 9pt;
      font-weight: 600;
      color: #46433d;
    }}

    .edu-sub {{
      color: #6b6860;
      font-size: 9.2pt;
    }}

    .honors-list {{
      list-style: disc;
      padding-left: 14pt;
      color: #2c2a27;
    }}

    .honors-list li {{
      font-size: 9.5pt;
      line-height: 1.48;
      margin-bottom: 3.5pt;
    }}

    .honors-list li:last-child {{
      margin-bottom: 0;
    }}
  </style>
</head>
<body>
  <div class="page">
    <header class="header">
      <div>
        <h1 class="name">{esc(p["name"])}</h1>
        <div class="headline">{esc(p["headline"])} &mdash; UE5 / C++</div>
      </div>
      <div class="contact-col">
        <div>
          <a href="{esc(p["website"])}">{esc(p["website_display"])}</a>
          <span class="sep">|</span>
          <a href="mailto:{esc(p["email"])}">{esc(p["email"])}</a>
        </div>
        <div>
          <a href="{esc(p["github"])}">GitHub</a>
          <span class="sep">|</span>
          <a href="{esc(p["linkedin"])}">LinkedIn</a>
          <span class="sep">|</span>
          <a href="{esc(p["twitter"])}">X / Twitter</a>
          <span class="sep">|</span>
          <a href="{esc(p["youtube"])}">YouTube ({esc(p["youtube_label"])})</a>
        </div>
      </div>
    </header>

    <section class="section">
      <h2 class="section-title">Summary</h2>
      <p class="summary">{esc(p["summary"])}</p>
    </section>

    <section class="section">
      <h2 class="section-title">Technical Skills</h2>
      <div class="skills-grid">
        {"".join(skill_rows)}
      </div>
    </section>

    <section class="section">
      <h2 class="section-title">Work Experience</h2>
      {"".join(exp_blocks)}
    </section>

    <section class="section">
      <h2 class="section-title">Selected Technical Projects</h2>
      {"".join(project_blocks)}
    </section>

    <section class="section edu-block">
      <h2 class="section-title">Education</h2>
      {"".join(edu_items)}
    </section>

    <section class="section edu-block">
      <h2 class="section-title">Honors &amp; Olympiads</h2>
      <ul class="honors-list">
        {honor_items}
      </ul>
    </section>
  </div>
</body>
</html>
"""


def find_browser() -> Path:
    for path in BROWSER_CANDIDATES:
        if path.exists():
            return path
    for name in ("chrome", "google-chrome", "msedge"):
        found = shutil.which(name)
        if found:
            return Path(found)
    raise FileNotFoundError("Neither Chrome nor Edge was found for PDF generation.")


def main() -> int:
    data = yaml.safe_load(DATA_FILE.read_text(encoding="utf-8"))
    HTML_OUT.parent.mkdir(parents=True, exist_ok=True)
    PDF_OUT.parent.mkdir(parents=True, exist_ok=True)

    HTML_OUT.write_text(render_html(data), encoding="utf-8")
    print(f"Wrote {HTML_OUT}")

    browser = find_browser()
    file_url = HTML_OUT.resolve().as_uri()
    cmd = [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={PDF_OUT.resolve()}",
        file_url,
    ]
    print(f"Running: {' '.join(cmd)}")
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr, file=sys.stderr)
        return proc.returncode

    if not PDF_OUT.exists() or PDF_OUT.stat().st_size == 0:
        print("Error: PDF output was not generated.", file=sys.stderr)
        return 1

    print(f"Generated {PDF_OUT} ({PDF_OUT.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
