#!/usr/bin/env python3
"""Check all pages and build dist/wiki.json. Standard library only.

  python tools/build.py            build into dist/
  python tools/build.py --check    check only
"""
import hashlib, json, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPLIT_AT = 500_000  # bytes; bigger wikis load page texts one section at a time
SERVERS = {"survival", "oneblock", "network"}
RARITIES = {"", "common", "uncommon", "rare", "epic", "legendary", "mythic", "divine"}
LAYOUTS = {"guide", "item", "boss", "lore"}
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]*$")
LINK = re.compile(r"\[\[([a-z0-9/-]+)(?:\|([^\]]*))?\]\]")


def parse(text):
    """Front matter between two --- lines, then the page. Values: text, or a list of '- ' lines, or [a, b]."""
    text = text.lstrip("\ufeff").replace("\r\n", "\n")
    m = re.match(r"---\n(.*?)\n---[ \t]*\n?(.*)$", text, re.S)
    if not m:
        raise ValueError("the page must start with a block between two --- lines")
    meta, key = {}, None
    for line in m[1].split("\n"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        item = re.match(r"\s*-\s+(.*)$", line)
        if item and key:
            if not isinstance(meta[key], list):
                meta[key] = []
            meta[key].append(unquote(item[1]))
            continue
        kv = re.match(r"([a-z_]+)\s*:\s*(.*)$", line)
        if not kv:
            raise ValueError(f"cannot read this line at the top of the page: {line!r}")
        key, value = kv[1], kv[2].strip()
        if value.startswith("[") and value.endswith("]"):
            meta[key] = [unquote(v) for v in value[1:-1].split(",") if v.strip()]
        else:
            meta[key] = unquote(value)
    return meta, m[2]


def unquote(v):
    v = v.strip()
    if len(v) > 1 and v[0] == v[-1] == '"':
        return v[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    if len(v) > 1 and v[0] == v[-1] == "'":
        return v[1:-1].replace("''", "'")
    return v


def as_list(v):
    if isinstance(v, list):
        return v
    return [s.strip() for s in str(v or "").split(",") if s.strip()]


def plain(md):
    md = re.sub(r"<!--.*?-->", " ", md, flags=re.S)
    md = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", md)
    md = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", md)
    md = re.sub(r"[#>*_`|]|-{3,}", " ", md)
    return " ".join(md.split())


def load(root):
    errors, sections, pages = [], {}, []
    for folder in sorted((root / "pages").iterdir()):
        if not folder.is_dir():
            errors.append(f"pages/{folder.name}: put pages inside a section folder")
            continue
        sec = {"id": folder.name, "title": folder.name.replace("-", " ").title(),
               "summary": "", "layout": "guide", "order": 100}
        meta_file = folder / "_section.md"
        if meta_file.exists():
            try:
                meta, _ = parse(meta_file.read_text("utf-8"))
                sec.update({k: meta[k] for k in ("title", "summary", "layout") if k in meta})
                sec["order"] = int(meta.get("order", 100))
            except (ValueError, UnicodeError) as e:
                errors.append(f"pages/{folder.name}/_section.md: {e}")
        if sec["layout"] not in LAYOUTS:
            errors.append(f"pages/{folder.name}/_section.md: layout must be one of {sorted(LAYOUTS)}")
        sections[folder.name] = sec
        for f in sorted(folder.iterdir()):
            where = f"pages/{folder.name}/{f.name}"
            if f.name == "_section.md":
                continue
            if f.suffix != ".md" or not SLUG.match(f.stem):
                errors.append(f"{where}: file name must be small letters, numbers and '-', ending .md")
                continue
            try:
                meta, body = parse(f.read_text("utf-8"))
                page = {
                    "id": f"{folder.name}/{f.stem}", "section": folder.name, "slug": f.stem,
                    "title": str(meta.get("title", "")).strip(),
                    "server": str(meta.get("server", "")).strip(),
                    "category": str(meta.get("category", "")).strip(),
                    "rarity": str(meta.get("rarity", "")).strip().lower(),
                    "icon": str(meta.get("icon", "")).strip(),
                    "summary": str(meta.get("summary", "")).strip(),
                    "tags": as_list(meta.get("tags")),
                    "facts": meta.get("facts") if isinstance(meta.get("facts"), list) else [],
                    "order": int(meta.get("order") or 100),
                }
            except (ValueError, UnicodeError) as e:
                errors.append(f"{where}: {e}")
                continue
            if str(meta.get("hidden", "")).lower() == "true":
                continue  # hidden pages never reach the site
            body = re.sub(r"<!--.*?-->\n?", "", body, flags=re.S).strip()
            if not page["title"]:
                errors.append(f"{where}: 'title' is missing")
            if page["server"] not in SERVERS:
                errors.append(f"{where}: 'server' must be one of {sorted(SERVERS)}")
            if page["rarity"] not in RARITIES:
                errors.append(f"{where}: unknown rarity {page['rarity']!r}")
            if not page["summary"]:
                errors.append(f"{where}: 'summary' is missing (one short sentence)")
            if page["icon"] and not (page["icon"].startswith("images/") and ".." not in page["icon"]
                                     and (root / page["icon"]).is_file()):
                errors.append(f"{where}: icon file {page['icon']!r} is not in images/")
            for img in re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)", body):
                if not (img.startswith("images/") and ".." not in img and (root / img).is_file()):
                    errors.append(f"{where}: picture {img!r} must be a file in images/")
            page["body"] = body
            pages.append(page)
    return errors, sections, pages


def changed_dates(root):
    """Page id -> date of its last commit. Empty without git (the newest list is then empty)."""
    try:
        log = subprocess.run(["git", "-c", "core.quotepath=off", "log", "--format=@%cI", "--name-only", "--", "pages"],
                             cwd=root, capture_output=True, text=True, encoding="utf-8", check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return {}
    dates, date = {}, ""
    for line in log.splitlines():
        if line.startswith("@"):
            date = line[1:]
        elif line.startswith("pages/") and line.endswith(".md"):
            dates.setdefault(line[6:-3], date)
    return dates


def build(root=ROOT, write=True):
    errors, sections, pages = load(root)
    ids = {p["id"] for p in pages}
    broken = []

    def link(page):
        def sub(m):
            target, text = m[1], (m[2] or "").strip()
            if target in ids:
                title = next(p["title"] for p in pages if p["id"] == target)
                return f"[{text or title}](/wiki/{target})"
            broken.append(f"{page['id']}: link to {target} (no such page, or hidden)")
            return text or target.split("/")[-1].replace("-", " ").title()
        return sub

    for p in pages:
        p["body"] = LINK.sub(link(p), p["body"])
        p["text"] = plain(p["body"])[:600]
    for w in broken:
        print("warning:", w)
    for e in errors:
        print("ERROR:", e)
    if errors:
        return 1

    pages.sort(key=lambda p: (p["section"], p["order"], p["title"].lower()))
    dates = changed_dates(root)
    for p in pages:
        p["changed"] = dates.get(p["id"], "")
    popular = []
    if (root / "popular.txt").is_file():
        popular = [l.strip() for l in (root / "popular.txt").read_text("utf-8").splitlines() if l.strip() and l[0] != "#"]
        for missing in [i for i in popular if i not in ids]:
            print("warning: popular.txt:", missing, "is not a page")
    used = {p["section"] for p in pages}
    bodies = {p["id"]: p.pop("body") for p in pages}
    index = {
        "version": 1,
        "sections": sorted((s for s in sections.values() if s["id"] in used),
                           key=lambda s: (s["order"], s["title"])),
        "pages": pages,
        "popular": [i for i in popular if i in ids],
    }
    dumps = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    whole = dumps({**index, "bodies": bodies})
    files = {}
    if len(whole.encode()) <= SPLIT_AT:
        files["wiki.json"] = whole
    else:
        index["parts"] = {}
        for sec in sorted(used):
            part = dumps({k: v for k, v in bodies.items() if k.startswith(sec + "/")})
            name = f"wiki-{sec}.json"
            files[name] = part
            index["parts"][sec] = f"{name}?v={hashlib.sha1(part.encode()).hexdigest()[:8]}"
        files["wiki.json"] = dumps(index)
    print(f"{len(pages)} pages, {len(index['sections'])} sections, "
          + ", ".join(f"{n} {len(t.encode()) // 1024} KB" for n, t in files.items()))
    if write:
        dist = root / "dist"
        shutil.rmtree(dist, ignore_errors=True)
        dist.mkdir()
        for name, text in files.items():
            (dist / name).write_text(text, "utf-8", newline="\n")
        if (root / "images").is_dir():
            shutil.copytree(root / "images", dist / "images")
    return 0


if __name__ == "__main__":
    sys.exit(build(write="--check" not in sys.argv))
