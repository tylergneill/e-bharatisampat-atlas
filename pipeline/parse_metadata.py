"""Stage 2c: data/metadata_cache/*.html -> docs/data/metadata.json (no network).

Reads the tier-2 cache -- one reshaped `readSearch.php` page per distinct work,
written by `fetch_metadata` -- and emits a JSON array, one object per work.

The cache stores markup rather than fields on purpose, so this stage is cheap to
rerun: getting an extraction wrong costs a reparse of local files, never a
second scrape. Run it against a partial fetch freely.

Output goes to `docs/data/`, tracked and published, because the frontend reads
it -- unlike the gitignored `data/` artifacts this stage reads.

**This file is shaped for the atlas, not as an archive of the page.** Anything
derivable is dropped, because it ships to every visitor:

- reader URLs and the `SOURCE` url. The frontends rebuild reader links from
  the serial (`readerId` in docs/app.js), and the `SOURCE` url is
  `source_url(id)`
- each reader's label (constant per format)
- `pdf`'s endpoint (always `ebook/index`), so `pdf` is a bare boolean
- the thumbnail filename -- only its embedded upload date is kept
- the source cache filename

The cache remains the archive; re-derive from it, not from this file.

Each cached file is a flat list of `<h5>LABEL&nbsp;:&nbsp;VALUE</h5>` rows. 22
labels occur across the corpus; only TITLE / DOMAIN / SERIAL NO. appear on all
11066, and an absent row is itself the signal -- see notes/site-structure.md.

Run: python -m pipeline.parse_metadata
"""

import argparse
import html
import json
import re
import sys
from pathlib import Path

from pipeline.config import (CATALOGUE_PATH, METADATA_CACHE_DIR, METADATA_PATH,
                             SHELVES_CACHE_DIR)
from pipeline.parse_listings import first_listed
from pipeline.upload_dates import date_by_first_walk
from pipeline.upload_dates import decode as decode_upload
from pipeline.upload_dates import interpolate_additions
from pipeline.upload_dates import interpolate_unstamped

# One row. The label runs to the first colon that is not part of the value;
# labels are upper-case ASCII plus space, dot and hyphen ("SERIAL NO.",
# "SUB-DOMAIN"), which no value starts with.
ROW_RE = re.compile(
    r"<h5>([A-Z][A-Z .\-]*?)\s*(?:&nbsp;|\s)*:(?:&nbsp;|\s)*(.*?)</h5>",
    re.S,
)
# TEXT / PDF / SOURCE rows carry an anchor; the endpoint name precedes it.
ANCHOR_RE = re.compile(r'<a\s[^>]*href="([^"]+)"[^>]*>(.*?)</a>', re.S)
TAG_RE = re.compile(r"<[^>]+>")
SERIAL_RE = re.compile(r"Ebharati-(\d+)")
BOOKID_RE = re.compile(r"[?&]bookid=([^&\"]+)")
ID_RE = re.compile(r"[?&]id=([^&\"]+)")

SITE_ROOT = "https://www.ebharatisampat.in"

# Label -> output key. Keys are snake_case; the site's own wording is preserved
# in meaning, not in punctuation. Order here is the order fields appear in the
# output record, which is roughly the site's own row order.
FIELDS = {
    "TITLE": "title",
    "AUTHOR": "author",
    "PUBLISHER": "publisher",
    "PUBLISH YEAR": "publish_year",
    "DOMAIN": "domain",
    "SUB-DOMAIN": "sub_domain",
    "PAGES": "pages",
    "LANGUAGE": "language",
    "EDITOR": "editor",
    "SECOND EDITOR": "second_editor",
    "TRANSLATOR": "translator",
    "PRIMARY COMMENTATOR": "primary_commentator",
    "SECONDARY COMMENTATOR": "secondary_commentator",
    "TERTIARY COMMENTATOR": "tertiary_commentator",
    "COMMENTARY NAME": "commentary_name",
    "PRINTER": "printer",
    "BOOKS CONTRIBUTOR": "books_contributor",
}
# Handled specially rather than copied through.
STRUCTURAL = {"SERIAL NO.", "THUMBNAIL", "TEXT", "PDF", "SOURCE"}


def clean(value: str) -> str:
    """Row value -> plain text: drop markup, unescape entities, collapse space."""
    text = html.unescape(TAG_RE.sub(" ", value))
    # Non-breaking spaces survive unescaping as U+00A0; the site uses them as
    # padding, so they are whitespace here.
    return " ".join(text.replace(" ", " ").split())


def parse_rows(page: str) -> list[tuple[str, str]]:
    """Every `<h5>` row as (label, raw value), in document order."""
    return [(m.group(1).strip(), m.group(2)) for m in ROW_RE.finditer(page)]


def parse_reader(value: str) -> str | None:
    """A TEXT/PDF row -> just its endpoint name.

    Everything else in the row is derivable and so is dropped: the anchor's
    `bookid` encodes the serial, and the label is constant per format ("Read
    Unicode" / "Read E-Book").

    The endpoint is what survives because it is the only bit carrying
    information: `read_chapter` means the site paginates the work by chapter
    (so a table of contents exists), `readbook3` means one flat text. On the
    PDF side it is always `ebook/index`, which is why `pdf` is stored as a
    plain boolean instead.
    """
    anchor = ANCHOR_RE.search(value)
    if not anchor:
        return None
    return clean(value.split("<a")[0]) or None


def source_url(book_id: str) -> str:
    """The metadata page a record came from."""
    return f"{SITE_ROOT}/readSearch.php?id={book_id}"


def parse_file(path: Path) -> dict:
    """One cached page -> one record. Missing rows are simply absent keys."""
    page = path.read_text(encoding="utf-8")
    rows = parse_rows(page)

    record: dict = {}
    extra: dict = {}

    for label, raw in rows:
        if label in STRUCTURAL:
            continue
        value = clean(raw)
        if not value:
            continue
        if key := FIELDS.get(label):
            record[key] = value
        else:
            # A label the corpus census did not turn up. Kept rather than
            # dropped, so a site-side addition surfaces instead of vanishing.
            extra[label] = value

    by_label = {label: raw for label, raw in rows}

    # Identity. The base64 id is the catalogue-wide join key and lives only in
    # the SOURCE row; the serial is the human-facing number. The SOURCE url
    # itself is not stored -- `source_url(id)` rebuilds it.
    if source := by_label.get("SOURCE"):
        if found := ID_RE.search(html.unescape(source)):
            record["id"] = found.group(1)
    if serial := by_label.get("SERIAL NO."):
        if found := SERIAL_RE.search(clean(serial)):
            record["serial"] = int(found.group(1))

    # The thumbnail filename's only use here is the upload date -- the site's
    # only signal about the digital record rather than the printed book. The
    # filename itself is dropped (the atlas links out rather than rendering
    # covers); it stays in the cache should that change. Both naming
    # conventions and the exact-10-digit rule live in `upload_dates`; do not
    # re-derive them here (its docstring explains what that costs).
    if thumb := by_label.get("THUMBNAIL"):
        name = html.unescape(TAG_RE.sub("", thumb)).replace(" ", " ").strip()
        when, _ = decode_upload(name)
        if when:
            record["uploaded"] = when.date().isoformat()

    # Readers. `text` holds the endpoint name because it varies and carries the
    # TOC flag; `pdf` is a bare true because its endpoint never varies. Absence
    # means that format does not exist for the work -- every work has at least
    # one, and 50% have only the PDF.
    if raw := by_label.get("TEXT"):
        if endpoint := parse_reader(raw):
            record["text"] = endpoint
    if raw := by_label.get("PDF"):
        if parse_reader(raw):
            record["pdf"] = True

    if extra:
        record["extra"] = extra
    return record


def clean_title_eg(value: str | None) -> str | None:
    """The shelf's `title_eg`, or None if it has nothing to add.

    81 values carry entity residue ("Dhammapala&#039s"), and 2 are Devanagari
    rather than romanized, which the Devanagari title already covers.
    """
    if not value:
        return None
    value = " ".join(html.unescape(value).split())
    if not value or re.search("[ऀ-ॿ]", value):
        return None
    return value


def key_order(record: dict) -> dict:
    """Identity first, then bibliography, then readers -- stable across records."""
    lead = ["id", "serial", "title"]
    tail = ["uploaded", "added", "added_synthetic", "added_walk", "text", "pdf",
            "extra"]
    middle = [k for k in record if k not in lead and k not in tail]
    return {k: record[k] for k in [*lead, *middle, *tail] if k in record}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cache", type=Path, default=METADATA_CACHE_DIR)
    parser.add_argument("--out", type=Path, default=METADATA_PATH)
    parser.add_argument("--catalogue", type=Path, default=CATALOGUE_PATH,
                        help="drop cached works no longer listed (skipped if absent)")
    parser.add_argument("--shelves", type=Path, default=SHELVES_CACHE_DIR,
                        help="saved shelf walks, to date works with no thumbnail "
                             "stamp (skipped if absent)")
    args = parser.parse_args()

    if not args.cache.is_dir():
        print(
            f"metadata cache not found: {args.cache}\n"
            f"Run `make fetch-metadata` first -- this stage only reads what "
            f"that wrote, and costs no requests.",
            file=sys.stderr,
        )
        return 1

    paths = sorted(args.cache.glob("*.html"))
    if not paths:
        print(f"no cached pages in {args.cache}", file=sys.stderr)
        return 1

    args.out.parent.mkdir(parents=True, exist_ok=True)

    seen_ids: set[str] = set()
    duplicates = 0
    no_id = 0
    field_counts: dict[str, int] = {}
    unknown_labels: dict[str, int] = {}

    # The cache only grows, so a work the site has since removed would stay
    # here forever. The latest shelf walk says what is still listed; without a
    # catalogue on disk, keep everything rather than guess.
    #
    # The same walk says which texts are unproofread: the site shelves them as
    # "AI-converted books". That is a shelf fact, not on the metadata page, so
    # it is joined in here as `ai_converted`.
    #
    # And it carries `title_eg`, the site's romanized (sometimes English) title,
    # which the metadata page does not show. It is ad-hoc ASCII with typos and
    # mixed spellings (Shri/Sri/Shree), so it is for SEARCH ONLY, never shown.
    listed, ai_shelf, title_eg = None, set(), {}
    if args.catalogue.exists():
        rows = [json.loads(line)
                for line in args.catalogue.read_text(encoding="utf-8").splitlines()
                if line.strip()]
        listed = {row["id"] for row in rows}
        ai_shelf = {row["id"] for row in rows if row.get("collection") == "ai"}
        for row in rows:
            if row["id"] not in title_eg and (eg := clean_title_eg(row.get("title_eg"))):
                title_eg[row["id"]] = eg
    delisted = []

    records = []
    for path in paths:
        record = parse_file(path)
        book_id = record.get("id")
        if book_id in ai_shelf:
            record["ai_converted"] = True
        if book_id in title_eg:
            record["title_eg"] = title_eg[book_id]
        record = key_order(record)

        if listed is not None and book_id and book_id not in listed:
            delisted.append(record.get("serial"))
            continue
        if not book_id:
            no_id += 1
        elif book_id in seen_ids:
            duplicates += 1
        else:
            seen_ids.add(book_id)

        for key in record:
            field_counts[key] = field_counts.get(key, 0) + 1
        for label in record.get("extra", {}):
            unknown_labels[label] = unknown_labels.get(label, 0) + 1

        records.append(record)

    # `uploaded` is the measured stamp; `added` is when the item actually
    # arrived. They differ only where a stamp runs far past its serial
    # neighborhood -- a later touch to the record, not an arrival -- and
    # publishing that as an arrival date is what put old books in recent months.
    synthetic, early = interpolate_additions(records)

    # Works with no stamp at all -- since November 2026 the site draws new
    # covers in the browser, so there is no thumbnail filename to decode --
    # are dated by the first saved shelf walk that listed them instead. Keep
    # old walks on disk: they are this clock's only record.
    walk_dated, earliest_walk = 0, None
    if args.shelves.is_dir():
        seen, earliest_walk = first_listed(args.shelves)
        walk_dated = date_by_first_walk(records, seen, earliest_walk)
    # What neither clock dates -- no stamp, and already listed when our walks
    # began -- gets the serial-neighborhood estimate the late stamps get.
    serial_dated = interpolate_unstamped(records)
    undated = sum(1 for r in records if not r.get("added"))

    # A JSON array, not JSONL: the only consumer is a browser doing one
    # `fetch().json()`, which cannot stream lines. Compact separators for the
    # same reason `build_tree` uses them -- this file ships to visitors.
    with args.out.open("w", encoding="utf-8") as handle:
        json.dump(records, handle, ensure_ascii=False, separators=(",", ":"))
        handle.write("\n")

    print(f"cache:   {args.cache}")
    print(f"out:     {args.out}")
    print(f"records: {len(records)}  ({len(seen_ids)} distinct ids)")
    if delisted:
        print(f"dropped: {len(delisted)} cached but no longer on any shelf "
              f"(serials {sorted(delisted)})")
    elif listed is None:
        print(f"note:    no {args.catalogue.name}, so delisted works are kept")
    print(f"added:   {synthetic} synthetic (stamp >1y past its serial neighborhood; "
          f"{early} the same distance behind)")
    print(f"         {walk_dated} from the first shelf walk listing them "
          f"(no thumbnail stamp; walks since {earliest_walk})")
    print(f"         {serial_dated} unstamped, interpolated from serial neighborhood")
    print(f"         {undated} still undated")
    if no_id:
        print(f"WARNING: {no_id} records carry no id")
    if duplicates:
        print(f"WARNING: {duplicates} records repeat an id already seen")
    if unknown_labels:
        print(f"unrecognized labels (kept under `extra`): {unknown_labels}")

    size = args.out.stat().st_size
    print(f"size:    {size / 1e6:.1f}M")

    print("\nfield coverage:")
    for key, count in sorted(field_counts.items(), key=lambda kv: -kv[1]):
        print(f"  {count:6d}  {100 * count / len(paths):5.1f}%  {key}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
