"""Backfills missing Keywords (tags) and Hashtags into existing metadata.json files.

Why this exists
---------------
Videos generated while a custom AI provider was selected ended up with empty
``tags``/``hashtags`` because metadata_generator.py had no custom-provider
support. That bug is fixed, but the already-generated files still contain the
empty values. This script regenerates just those two fields using the currently
configured provider.

Safety
------
* Only ``tags`` and ``hashtags`` are touched. Title, description, thumbnails,
  videos and every other file are left alone.
* The ``Keywords:`` / ``Hashtags:`` lines inside the description are updated in
  place; the rest of the description is preserved byte-for-byte.
* Every metadata.json is backed up to ``metadata.json.bak`` before writing.
* Folders that already have both fields are skipped (safe to re-run).
* ``--dry-run`` shows what would change without writing anything.

Usage
-----
    python backfill_keywords_hashtags.py --dry-run
    python backfill_keywords_hashtags.py
    python backfill_keywords_hashtags.py --only Panoramic_Rear_View_Mirror
"""
import argparse
import json
import os
import re
import shutil
import sys
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.path.join(BASE_DIR, "app_files")
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

import metadata_generator as mg  # noqa: E402

CREATED_DIR = os.path.join(BASE_DIR, "files_created")


def derive_keyword(folder_name, meta):
    """Recovers the search keyword from the folder name or the stored title.

    Folder names are the keyword with underscores (e.g. Air_Fryer_Toaster_Oven),
    which is exactly what the pipeline used, so it is the most reliable source.
    """
    keyword = folder_name.replace("_", " ").strip()
    if keyword:
        return keyword
    title = (meta.get("title") or "").strip()
    title = title.split("|")[0]
    title = re.sub(r"(?i)^\s*top\s*\d+\s*(best)?\s*", "", title).strip()
    title = re.sub(r"\b20\d\d\b", "", title).strip()
    return title or folder_name


def clean_tags(raw):
    """Normalises an LLM tag response into a comma-separated string."""
    raw = (raw or "").replace("\n", ", ").replace("*", "").strip()
    parts = [t.strip() for t in re.split(r"[,\n]", raw) if t.strip()]
    out, seen, total = [], set(), 0
    for t in parts:
        t = re.sub(r"[^a-zA-Z0-9\s.\-]", "", t).strip()
        if not t or t.lower() in seen:
            continue
        if total + len(t) < 450:
            out.append(t)
            seen.add(t.lower())
            total += len(t)
    return ", ".join(out)


def clean_hashtags(raw):
    """Normalises an LLM hashtag response into space-separated #tags."""
    raw = (raw or "").replace("*", "").replace("\n", " ").strip()
    if not raw:
        return ""
    parts = [p for p in re.split(r"[\s,]+", raw) if p]
    tags = []
    for p in parts:
        p = re.sub(r"[^A-Za-z0-9_#]", "", p)
        if not p.strip("#"):
            continue
        tags.append(p if p.startswith("#") else "#" + p.lstrip("#"))
    # De-duplicate while keeping order.
    return " ".join(dict.fromkeys(tags))


def fallback_tags(keyword, meta):
    """Keyword + product titles, used when the LLM returns nothing."""
    terms = [keyword]
    desc = meta.get("description") or ""
    # Product lines look like: "✅ 1. Product Title"
    for m in re.finditer(r"✅\s*\d+\.\s*(.+)", desc):
        terms.append(m.group(1).strip())
    out, seen, total = [], set(), 0
    for t in terms:
        t = re.sub(r"[^a-zA-Z0-9\s.\-]", "", t).strip()
        if t and t.lower() not in seen and total + len(t) < 450:
            out.append(t)
            seen.add(t.lower())
            total += len(t)
    return ", ".join(out)


def fallback_hashtags(keyword):
    words = [w for w in re.findall(r"[A-Za-z0-9]+", keyword) if len(w) > 2]
    tags = []
    if words:
        tags.append("#" + "".join(w.capitalize() for w in words))
    tags += ["#AmazonFinds", "#ProductReview"]
    return " ".join(dict.fromkeys(tags))


def replace_description_section(desc, label, value):
    """Replaces the value after ``Keywords:`` / ``Hashtags:`` in the description.

    Only that single line is rewritten; everything else is preserved exactly.
    """
    pattern = re.compile(rf"({re.escape(label)}:)[ \t]*(.*?)(?=\n)", re.DOTALL)
    if pattern.search(desc):
        return pattern.sub(lambda m: f"{m.group(1)} {value}", desc, count=1)
    # Line missing entirely: insert before the disclaimer if present.
    marker = "This video description contains Amazon affiliate links"
    if marker in desc:
        return desc.replace(marker, f"{label}: {value}\n\n{marker}", 1)
    return desc.rstrip() + f"\n\n{label}: {value}\n"


def process_folder(folder_path, dry_run=False, retries=2):
    meta_path = os.path.join(folder_path, "metadata.json")
    if not os.path.exists(meta_path):
        return "no-metadata", None

    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)

    has_tags = bool((meta.get("tags") or "").strip())
    has_hashtags = bool((meta.get("hashtags") or "").strip())
    if has_tags and has_hashtags:
        return "already-done", None

    folder_name = os.path.basename(folder_path.rstrip(os.sep))
    keyword = derive_keyword(folder_name, meta)

    tags = meta.get("tags") or ""
    hashtags = meta.get("hashtags") or ""
    if not isinstance(tags, str):
        tags = ""
    if not isinstance(hashtags, str):
        hashtags = ""

    if not tags.strip():
        for attempt in range(retries + 1):
            raw = mg.call_llm(
                f"Generate 15 comma-separated American English (US) tags for {keyword}. "
                f"Output ONLY tags."
            )
            tags = clean_tags(raw)
            if tags:
                break
            if attempt < retries:
                time.sleep(2)
        if not tags:
            tags = fallback_tags(keyword, meta)
            print(f"    [fallback] tags derived locally")

    if not hashtags.strip():
        for attempt in range(retries + 1):
            raw = mg.call_llm(
                f"Generate 5 American English (US) hashtags for {keyword}. "
                f"Output ONLY hashtags."
            )
            hashtags = clean_hashtags(raw)
            if hashtags:
                break
            if attempt < retries:
                time.sleep(2)
        if not hashtags:
            hashtags = fallback_hashtags(keyword)
            print(f"    [fallback] hashtags derived locally")

    if not tags and not hashtags:
        return "failed", None

    # Update the description lines in place.
    desc = meta.get("description") or ""
    if tags:
        desc = replace_description_section(desc, "Keywords", tags)
    if hashtags:
        desc = replace_description_section(desc, "Hashtags", hashtags)

    meta["tags"] = tags
    meta["hashtags"] = hashtags
    meta["description"] = desc

    if dry_run:
        return "would-update", {"keyword": keyword, "tags": tags, "hashtags": hashtags}

    # Back up before the first write only, so re-runs never clobber the original.
    backup = meta_path + ".bak"
    if not os.path.exists(backup):
        shutil.copy2(meta_path, backup)

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=4, ensure_ascii=False)

    # Keep the plain-text tag file in sync (used by the upload flow).
    tags_txt = os.path.join(folder_path, "yt_tags.txt")
    try:
        with open(tags_txt, "w", encoding="utf-8") as f:
            f.write(tags)
    except OSError as e:
        print(f"    [warning] could not write yt_tags.txt: {e}")

    return "updated", {"keyword": keyword, "tags": tags, "hashtags": hashtags}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true",
                        help="Show what would change without writing files")
    parser.add_argument("--only", default=None,
                        help="Process a single folder name (e.g. Panoramic_Rear_View_Mirror)")
    parser.add_argument("--delay", type=float, default=1.0,
                        help="Seconds to wait between folders (default 1.0)")
    args = parser.parse_args()

    if not os.path.isdir(CREATED_DIR):
        print(f"[ERROR] {CREATED_DIR} not found.")
        return 1

    mg.load_settings()
    print(f"Provider : {mg.LLM_SERVICE}")
    print(f"Mode     : {'DRY RUN (no files written)' if args.dry_run else 'WRITE'}")
    print()

    folders = sorted(
        os.path.join(CREATED_DIR, d) for d in os.listdir(CREATED_DIR)
        if os.path.isdir(os.path.join(CREATED_DIR, d))
    )
    if args.only:
        folders = [f for f in folders if os.path.basename(f) == args.only]
        if not folders:
            print(f"[ERROR] Folder '{args.only}' not found.")
            return 1

    counts = {}
    for i, folder in enumerate(folders, 1):
        name = os.path.basename(folder)
        print(f"[{i}/{len(folders)}] {name}")
        try:
            status, info = process_folder(folder, dry_run=args.dry_run)
        except Exception as e:
            print(f"    [ERROR] {e}")
            status, info = "failed", None

        counts[status] = counts.get(status, 0) + 1
        if info:
            print(f"    keyword : {info['keyword']}")
            print(f"    tags    : {info['tags'][:90]}")
            print(f"    hashtags: {info['hashtags'][:90]}")
        elif status == "already-done":
            print("    already has tags + hashtags, skipped")
        elif status == "no-metadata":
            print("    no metadata.json, skipped")

        if i < len(folders) and args.delay > 0:
            time.sleep(args.delay)

    print()
    print("=" * 50)
    for k in sorted(counts):
        print(f"{k:14s}: {counts[k]}")
    print("=" * 50)
    if args.dry_run:
        print("Dry run complete. Re-run without --dry-run to apply.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
