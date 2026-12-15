"""Build static pages from content, templates and browser assets using Python's standard library."""
import argparse
import json
import os
from pathlib import Path
import re
from html import escape
import shutil
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
CONTENT = ROOT / "content"
ORIGIN = os.environ.get("SITE_ORIGIN", "").rstrip("/")
PUBLIC = os.environ.get("SITE_PUBLIC") == "1"

def read(name):
    return json.loads((CONTENT / f"{name}.json").read_text())

def e(value):
    return escape(value, quote=True)

def template(name, values):
    source = (ROOT / "templates" / f"{name}.html").read_text()
    return re.sub(r"{{(\w+)}}", lambda match: values[match[1]], source)

def verified_url(value):
    parsed = urlsplit(value)
    return ((parsed.scheme == "https" and bool(parsed.netloc))
            or (parsed.scheme == "mailto" and "@" in parsed.path))

def links(items):
    if not items:
        return ""
    return '<ul class="link-list">' + "".join(
        f'<li><a class="text-link" href="{e(item["url"])}">{e(item["label"])}</a></li>' for item in items
    ) + '</ul>'

def details_text(title, body):
    return f'<div><h2>{e(title)}</h2><p>{e(body)}</p></div>'

def write(path, main, title, description, structured, kind="website"):
    base = "../" * len(Path(path).parts) if path else "./"
    page_url = f"{ORIGIN}/{path}" if ORIGIN else ""
    social_image = f"{ORIGIN}/assets/social-card-portraits.jpg" if ORIGIN else f"{base}assets/social-card-portraits.jpg"
    canonical = (
        f'<link rel="canonical" href="{e(page_url)}">\n  <meta property="og:url" content="{e(page_url)}">'
        if page_url else ""
    )
    html = template("base", {
        "title": e(title), "description": e(description), "robots": "index,follow" if PUBLIC else "noindex,nofollow",
        "type": kind, "social_image": e(social_image), "base": base, "canonical": canonical,
        "structured": json.dumps({"@context": "https://schema.org", **structured}).replace("<", "\\u003c"),
        "main": main,
    })
    target = DIST / path / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html)

def project_cards(projects):
    cards = []
    for project in projects:
        slug = e(project["slug"])
        cards.append(f"""
        <article class="project-card">
          <a class="project-visual" href="projects/{slug}/" tabindex="-1" aria-hidden="true">
            <img src="assets/{slug}.webp" width="960" height="570" alt="" loading="lazy" decoding="async">
            <span>Concept illustration</span>
          </a>
          <div class="project-copy">
            <div class="project-meta"><span>{e(project["domain"])}</span><span class="project-status">{e(project["status"])}</span></div>
            <h3><a href="projects/{slug}/">{e(project["title"])}</a></h3>
            <p>{e(project["summary"])}</p>
          </div>
        </article>""")
    return '<div class="project-grid">' + "".join(cards) + '</div>'

def field_atlas(fields):
    cards = []
    connection_names = ["Health", "Knowledge", "Tools", "Performance"]
    for field, label in zip(fields, connection_names):
        cards.append(f"""
          <details class="field-item" data-domain="{e(label.lower())}">
            <summary><span>{e(field["name"])}</span><i aria-hidden="true"></i></summary>
            <div><p>{e(field["body"])}</p><ul class="topic-list">
            {"".join(f"<li>{e(topic)}</li>" for topic in field["topics"])}
            </ul></div>
          </details>""")
    return '''<div class="field-atlas" data-atlas>
      <div class="atlas-map" aria-hidden="true">
        <span class="atlas-ring ring-one"></span><span class="atlas-ring ring-two"></span>
        <span class="atlas-ring ring-three"></span><span class="atlas-core">KBK</span>
        <span class="atlas-node health"></span><span class="atlas-node knowledge"></span>
        <span class="atlas-node tools"></span><span class="atlas-node performance"></span>
      </div>
      <div class="field-list">''' + "".join(cards) + "</div></div>"

def method_steps(steps):
    return '<ol class="method-grid" data-method>' + "".join(
        f'<li><details><summary>{e(step["name"])}<i aria-hidden="true"></i></summary><p>{e(step["body"])}</p></details></li>'
        for step in steps
    ) + '</ol>'

def note_list(notes):
    rows = []
    for note in notes:
        title = e(note["title"])
        meaningful_status = "Planned" if note["status"] == "planned" else (
            f'<time datetime="{e(note["date"])}">{e(note["date"])}</time> · {note["minutes"]} min read')
        heading = title if note["status"] == "planned" else f'<a class="text-link" href="notes/{e(note["slug"])}/">{title}</a>'
        rows.append(f'<article><div class="note-meta"><span>{e(note["category"])}</span><span>{meaningful_status}</span></div>'
                    f'<div><h3>{heading}</h3><p>{e(note["summary"])}</p></div></article>')
    return '<div class="note-list">' + "".join(rows) + '</div>'

def contact_section(site):
    return f'''<div class="contact-box"><h3>Contact</h3>{links(site["links"])}
      {"" if site["links"] else "<p>Public contact details will be added when they’re confirmed. You can save a draft introduction here in the meantime.</p>"}
      <details class="intro-draft" hidden>
        <summary class="button light">Draft an introduction</summary>
        <form>
          <label for="interest">What would you like to explore?</label>
          <select id="interest" name="interest">
            <option>Open source</option><option>Research collaboration</option><option>AI and software engineering</option>
            <option>Digital health</option><option>Human performance</option><option>Content creation</option>
            <option>Entrepreneurship</option><option>Something else</option>
          </select>
          <label for="message">A few lines about your idea</label>
          <textarea id="message" name="message" rows="4" maxlength="1500" placeholder="I’m interested in…"></textarea>
          <div class="actions"><button class="button light" type="submit">Copy draft</button>
            <button class="button nav-cta" type="button" data-download>Download draft</button></div>
          <output class="draft-status" aria-live="polite"></output>
        </form>
      </details></div>'''

def build():
    site, projects, notes = read("site"), read("projects"), read("notes")
    slugs = {project["slug"] for project in projects}
    if ORIGIN:
        url = urlsplit(ORIGIN)
        if (url.scheme != "https" or not url.hostname or url.username
                or url.query or url.fragment):
            raise ValueError("SITE_ORIGIN must be an HTTPS site URL, optionally with a repository path")
    for records in (projects, notes):
        if len({record["slug"] for record in records}) != len(records):
            raise ValueError("Duplicate content slug")
        for record in records:
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", record["slug"]):
                raise ValueError(f'Invalid slug: {record["slug"]}')
    for note in notes:
        if note["status"] not in {"planned", "draft", "published"} or not set(note["related"]) <= slugs:
            raise ValueError(f'Invalid note metadata: {note["slug"]}')
        if note["status"] == "published" and (not note["date"] or not note["minutes"] or not note["paragraphs"]):
            raise ValueError(f'Missing publication metadata: {note["slug"]}')
    for item in site["links"] + [link for p in projects for link in p["links"]] + [ref for n in notes for ref in n["references"]]:
        if not verified_url(item["url"]):
            raise ValueError(f'Invalid outbound link: {item["url"]}')
    visible_notes = [note for note in notes if note["status"] != "draft"]
    # Copy only browser source; drafts, reference uploads, and tooling stay out of the deployment.
    DIST.mkdir(exist_ok=True)
    shutil.rmtree(DIST)
    shutil.copytree(ROOT / "src", DIST)
    person = {"@type": "Person", "name": site["name"], "jobTitle": "Medical doctor", "description": site["description"]}
    if ORIGIN:
        person["url"] = ORIGIN + "/"
    home = template("home", {"projects": project_cards(projects), "fields": field_atlas(site["fields"]),
                            "method": method_steps(site["method"]), "notes": note_list(visible_notes),
                            "contact": contact_section(site)})
    write("", home, "Kyle Bryce Khedun | Doctor, Builder & Explorer", site["description"], person)
    bio_versions = "".join(details_text(f"{label.title()} bio", body) for label, body in site["bios"].items())
    about = f'''<main id="main" class="shell detail-page">
      <a class="breadcrumb text-link" href="../#about">About</a>
      <p class="eyebrow section-label">Professional biography</p><h1>{e(site["name"])}</h1>
      <p class="detail-summary">{e(site["headline"])}</p>
      <div class="detail-sections">{bio_versions}</div>
      <a class="text-link" href="../#collaborate">Build with me</a>
      </main>'''
    write("about/", about, "About Kyle Bryce Khedun", site["bios"]["short"], person)
    paths = ["", "about/"]
    for project in projects:
        slug = e(project["slug"])
        visual = e(project["visual"])
        content = (
            details_text("The problem", project["problem"]) + details_text("Proposed approach", project["approach"])
            + details_text("Current stage", project["progress"]) + details_text("Next test", project["next"])
            + details_text("Ways to contribute", project["contribution"])
        )
        main = f'''<main id="main" class="shell detail-page">
          <a class="breadcrumb text-link" href="../../#projects">Selected projects</a>
          <p class="eyebrow section-label">{e(project["domain"])} · {e(project["status"])}</p>
          <h1>{e(project["title"])}</h1><p class="detail-summary">{e(project["summary"])}</p>
          <figure class="detail-visual"><img src="../../assets/{slug}.webp" width="960" height="570" alt="{visual}"><figcaption>Concept illustration</figcaption></figure>
          <div class="detail-sections">{content}</div>{links(project["links"])}
          <div class="actions"><a class="button primary" href="../../#collaborate">Build with me</a><button class="button secondary" type="button" data-share hidden>Share project</button><output aria-live="polite" class="share-status"></output></div>
          </main>'''
        route = f"projects/{project['slug']}/"
        paths.append(route)
        write(route, main, f'{project["title"]} | Kyle Bryce Khedun', project["summary"],
              {"@type": "WebPage", "name": project["title"], "description": project["summary"], "author": person})
    by_slug = {project["slug"]: project for project in projects}
    for note in notes:
        if note["status"] != "published":
            continue
        related = [{"url": f'../../projects/{slug}/', "label": by_slug[slug]["title"]} for slug in note["related"]]
        paragraphs = "".join(f"<p>{e(paragraph)}</p>" for paragraph in note["paragraphs"])
        main = f'''<main id="main" class="shell detail-page">
          <a class="breadcrumb text-link" href="../../#notes">Field Notes</a>
          <article><p class="eyebrow section-label">{e(note["category"])} · <time datetime="{e(note["date"])}">{e(note["date"])}</time> · {note["minutes"]} min</p>
          <h1>{e(note["title"])}</h1><p class="detail-summary">{e(note["summary"])}</p>
          <div class="article-body">{paragraphs}</div>
          {("<h2>References</h2>" + links(note["references"])) if note["references"] else ""}
          {("<h2>Related projects</h2>" + links(related)) if related else ""}
          </article></main>'''
        route = f"notes/{note['slug']}/"
        paths.append(route)
        write(route, main, f'{note["title"]} | Field Notes', note["summary"],
              {"@type": "Article", "headline": note["title"], "datePublished": note["date"], "author": person}, "article")
    robots = "User-agent: *\nAllow: /\n" if PUBLIC else "User-agent: *\nDisallow: /\n"
    if PUBLIC and ORIGIN:
        robots += f"Sitemap: {ORIGIN}/sitemap.xml\n"
        xml = "".join(f"<url><loc>{e(ORIGIN + '/' + path)}</loc></url>" for path in paths)
        (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{xml}</urlset>')
    (DIST / "robots.txt").write_text(robots)
    print(f"Built {len(paths)} pages in {DIST}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", action="store_true", help="build a public GitHub Pages site in docs/")
    args = parser.parse_args()
    if args.pages:
        DIST = ROOT / "docs"
        PUBLIC = True
    build()
    if args.pages:
        (DIST / ".nojekyll").touch()
