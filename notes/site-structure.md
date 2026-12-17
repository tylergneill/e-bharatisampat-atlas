# site structure

What we have learned about **ebharatisampat.in from the site itself** — its
endpoints, its identifiers, and which of its behaviours will mislead a reader
of its own pages. Add to it; prune only what is disproven.

**Corpus figures are not here.** `make audit` re-derives them and writes
them into `about.html`. Text-acquisition mechanics are not here either: they
live with the fetcher, in rivulet's `extract/ebharatisampat/fetch_fulltext.py`.

## The site was rebuilt in autumn 2026 ("VERSION 4.0.0")

Seen 2026-11-06. Routes are extensionless now (`unicodetype`, `readunicode`,
`readbook3`), though the `.php` forms of the listing, metadata and search pages
still answer 200. **Plain curl needs no clearance cookie** on any endpoint
tried that day: the headers show nginx + `PHPSESSID`, no BitNinja.

## Endpoints

| endpoint | serves |
|---|---|
| `readSearch.php?id=` / `readunicode?id=` | the metadata page — the tier-2 route |
| `readbook3?bookid=X&bookname=Y` | the flat-text reader, **whole book inline** in one page |
| `read_chapter?bookid=X` | the chaptered reader |
| `ebook_pdf?bookid=X` | the PDF reader, present only when a scan exists |
| `get_unicode.php` (POST `b_id`,`my_id`) | the old AJAX text endpoint — **still live**, byte-identical (serial 2503: 803,232 B, as journalled 2026-08-15) |
| `filter_books_unicode.php`, `filter_books_ai.php`, `filter_books.php` | POST, JSON: the three listings (below) |

**The pre-rebuild reader URLs are dead.** `readbook3.php?bookid=<id>&pageno=…`
and `read_chapter.php?bookid=<id>` return an empty shell that JS-redirects to
the listing; `ebook/index.php?bookid=<id>` is a 404.

**The new reader `bookid` encodes the SERIAL, not the base64 id**, and
`bookname` the Devanagari title. Each is wrapped five times: decode base64,
then four rounds of reverse-the-string-and-decode-base64. So links are
buildable from data we already hold. **`bookname` is optional**: without it
both readers serve the whole book (2503: 415,733 B against 415,753 with it,
checked 2026-11-09) and only the browser-tab title goes blank.

**A wrong `bookid` still answers 200, with some other book.** The decode is
lenient: one mangled character in 2503's id still opened 2503, and a mangled
PDF id opened Manusmṛti's PDF page with a blank `PDF_URL` (checked
2026-11-11). So a reader link is verified by *which* book it opens, never by
its status: the text readers declare `var BOOK_ID = '<serial>'`; the PDF
reader carries no serial, only `PDF_URL` and a `<title>` that is the work's
`title_eg`. A placeholder page ("Book not found.", serial 5263) holds 29
Devanagari characters, and `read_chapter` carries "No chapters found for
this book." in its page script on every book, so a placeholder cannot be
recognised by string match on the raw page. rivulet's `check_source_links`
relies on all of this.

**`readunicode.php`, `readpdf.php` and `readSearch.php` are one endpoint.**
The first two are redundant aliases; all three return the same metadata page.
The page's `<h5>LABEL: value</h5>` rows became
`<div class="book-meta-item"><span class="label">…</span><span class="value">…</span>`;
the title moved to `<h1 class="book-title">`, and TEXT/PDF are now the
`book-actions` buttons. The field set is unchanged.

The download buttons are **login-gated** (`login.php`) on both readers:
`readbook3` offers PDF / Word / Text, `read_chapter` Text only (its PDF and
Word links are commented out). Metadata-page buttons read "Read Unicode",
"Read Chapter" (singular now) and "Read E-Book". Checked 2026-11-09.

**One `readbook3` GET now holds the whole book**, where `get_unicode.php`
needs one request per chunk. Checked 2026-11-09 against the cache by
Devanagari word multiset, after rivulet's `strip_markup` (which lifts the
`title=` glosses -- skip that and a sacūrṇika book looks ~1% short): 1618
(1 chunk), 2503 (1) and 640 (318) are **identical**; 6779 (1864 chunks, the
deepest; 9.3 MB, 3.1 s) has 651 words more than the cache and 1 fewer; 304
(51) has ~900 fewer, nearly all repeats the chunk walk wrote twice. The page's
own scripts only call highlights / reading-history APIs; nothing loads text
on scroll. The journal records 412,045 requests for the whole tier-3 walk; one
GET per book would be ~5,600.

**`get_unicode.php` reports its own end, but only past the last row.** Asking
for a `my_id` beyond the book returns a PHP warning, so that answer is certain.
A run of empty or repeated chunks before that point is only a guess that the
book has ended. The old chunk walk saved a resume cursor wherever such a guess
stopped it. Later passes started from that cursor, past the real text, got the
warning straight away and marked the book complete. That lost two whole books:
8569, with 543 KB at `my_id=0`, and 10441, with 1.6 MB in `my_id` 0–1. rivulet
uses the endpoint only as a fallback now. It walks from `my_id=0` every time
and keeps no cursor.

**The TOC is the one difference left between the readers**: `read_chapter`'s
"Note Book" sidebar (hidden by default) has a "Title" tab listing chapters;
`readbook3`'s has only Notes / Highlights. The chapter headings can be
extracted: rivulet's `extract` pulls them out, and their count is recorded as
`divisions` in `text_extract_notes.jsonl`.

**Texts change in place, silently.** Serial 2718 (Agnipurāṇa, `read_chapter`)
ended at chapter 291 when fetched 2026-08-15; on 2026-11-10 the same id serves
through chapter 383, with no new id, date or notice. The first 70% matches
line for line. Only a refetch reveals this kind of change.

**PDF-only books gain text later, slowly.** On 2026-10-21 we refetched the
metadata page of every 2026 upload that the August scrape had found PDF-only.
"Has text" here means the metadata page shows a "Read Unicode" link. We did
not inspect the PDFs, so a text layer added inside a PDF would not show up.
Results:

- 9 of the 2,494 had gained a text reader, all flat text.
- All nine were uploaded between 16 January and 4 March 2026: 10274, 10285,
  10405, 10414, 10434, 10485, 10496, 10497 and 10545.
- Nothing uploaded from April on had gained text.
- None of the 147 books added since the scrape arrived with text.
- No book had lost its PDF.
- 8 control books that already had text still had it.

**What this supports:**

- Supported: text is added after upload.
- Suggestive only: it is added in batches, working forward through upload
  dates. Two observations cannot show a pace.
- Not shown: how the text was made (OCR, typed, imported) or whether it was
  proofread. Write "gained searchable text", not "was OCR'd".
- Not shown: anything about books uploaded before 2026, which were not rechecked.
- The site keeps no version history, so all we know is each book's state on
  the days we checked.

**Serials are consecutive but not gapless.** As of 2026-10-21, 12880–13026
all existed, each one book. 13027–13031, 13039 and 13071 did not.

**What the stored text itself contains** (first 2,078 refetched, 2026-11-10):
- a placeholder instead of text: "Book content is empty." (`readbook3`) or
  "No chapters found for this book." (`read_chapter`), 12 books;
- web error pages pasted in where a part failed to load ("Unauthorized",
  "Google Docs encountered an error", a Google 502), 59 books, mid-sentence;
- the whole book twice over, 6 books;
- a broken tag (`<a name='\ …` never closed), 1 book (3161).

**The new reader page truncates some books.** 122, 1104 and 3334 stop
mid-paragraph at 48%, 15% and 45% of the text `get_unicode.php` still serves
word for word (checked 2026-11-10). In those pages, and no other of 2,636, the
container's last `<p>` is never closed. 3334 stops inside "&lt; =&lt;6,", so a
literal `<` in the text may be what breaks the renderer (unconfirmed).
rivulet's `extract` handles each and records it in
`data/text_extract_notes.jsonl`.

**The reader endpoint is a TOC flag, not a content class.** `read_chapter`
means the book has a navigable chapter list, `readbook3` a single flat text.
Median body sizes are within 1.5% of each other, so **entries in both groups
are whole works** — the name invites the opposite reading. The flag is on the
metadata page's button href, so tier 2 captures it without a reader fetch.

**Reading is anonymous.** Only the site's own Download buttons are login-gated. Every route the pipeline uses works logged out.

## Identifiers

| id | in listings? | unique? | ties collections? |
|---|---|---|---|
| `sno` | yes | **no** | **no** |
| base64 `id` | yes | yes | **yes** |
| `SERIAL NO.` | **no** | yes | yes |

- **`sno` is a per-page row counter**, 1–1000, recycled every page. It carries
  no identity — never key on it.
- **base64 `id` is the catalogue-wide key.** 11066 distinct ids across 13620
  rows; the ~2554 duplicates *are* the unicode/pdf overlap — the same work as
  text and as scan.
- **`SERIAL NO.` is 1:1 with `id`** and spans all the shelves. Before the
  rebuild it appeared only on book pages; **the JSON listings now carry it as
  `id`** (checked: 11242 ↔ `NDIxODAzNzU3OTgxOTcwMQ==`). The listings do not
  carry the base64 id, except inside their HTML fragments' `readunicode?id=`
  hrefs.

The snapshot's `book_id_encoded` is exactly the listing's opaque `id`, which is
what lets the snapshot be joined to the live catalogue.

## Three shelves, not one

Since the rebuild: `unicodetype` (proofread text), `ai_books` ("AI-converted
books", unproofread text) and `pdf` (scans). Each pages through a POST JSON
endpoint (`limit`, `offset`, `sort`, and `cat[]`-style facets), **capped at 100
records per request**. The whole site takes about 150 requests at roughly 6 s
each. Each record carries the **serial** (as `id`), `thumbimg`, `pdfurl`,
category, sub-category, author, publisher, contributor, language, an English
`title_eg`, and on the text shelves `correct_ocr`.

`title_eg` is romanized, sometimes English, and messy (typos,
Shri/Sri/Shree). The Atlas and Sāgarasaṅgama search it but never display it.
Measured against the 2026-11-06 catalogue: ~30% of values add nothing to the
Devanagari title, ~25% split compounds into words, ~15% carry spellings the
search fold cannot reach, and ~510 hold English words. If it misbehaves in
search, make it optional or drop it.

Full dump 2026-11-06:

| shelf | works | `correct_ocr` |
|---|---|---|
| unicode | 4242 | all `1` |
| ai | 1364 | all `0` |
| pdf | 9574 | absent |

- unicode ∩ ai = 0; union 5606. **Every one of our 5557 text works is on one
  of the two text shelves**; 49 shelf works have text we lack.
- AI shelf ≈ our journalled `unproofread=True` (1314 of 1316).
- Union of all three = 11212: our 11066 minus 1 (serial 8997, gone) plus 147
  new since the August scrape. 7 known works gained a PDF.

The PDF and text shelves overlap heavily — a work can be on both. None of
them is the catalogue: the union is.

**Language is free text**, not a controlled field, and most of the catalogue is
Sanskrit — but the exact share is a live figure on the About page, not a
constant to quote from here.

## The listings are unreliable — and this is why the atlas exists

The site cannot give a consistent account of its own holdings. Four independent
defects, all verified:

**1. The Unicode listing hides books that have text — explained by the
rebuild.** Well over a thousand works had a Unicode reader but were not on
`unicodetype.php`. They were the unproofread ones, now shelved separately as
`ai_books` (see "Three shelves"). "Has text" is still the union of two
shelves, never the Unicode one alone.

**2. The same URL returns different totals minutes apart.** Readings of 4061,
4192 and 4212 came from one clearance session on the same day. Within a single
session the number is stable; across sessions it is not. Probed for eight days
and abandoned unexplained — the mechanism was not worth further chase, and the
probe apparatus was deleted 2026-08-28. Membership does genuinely churn a
little (single-digit adds and removals over days), but that is a different and
much smaller phenomenon than a 151-swing in minutes. **Any site-sourced total
needs a date attached.**

**3. Facets were EXCLUSION lists — fixed by the rebuild.** Before it, the filter
parameters named values to leave *out*. Now they are **inclusion** lists
(2026-11-06): `cat[]=वेदः` gives 46; `sub_cat[]=आयुर्वेदः` gives 107, matching
its facet count, where the old complement trick gave 32; `author[]=कालिदासः`
gives 48; `cat[]=All` is harmless. The page keeps its state in
`?q=<urlsafe-base64(JSON {cat:[…], sort})>`. Legacy `?cat=a,b` and `?cat[]=a`
are still parsed, but as **inclusion**, so any complement URL built for the old
bug now shows the opposite of its intent. The JS skips updating the URL once
it passes 1800 characters.

`search.php` still honours `type` (कालिदासः: author 125, book 2; still 125
on 2026-11-11) and links to `readSearch?id=`. Its `<select name="type">` is
gone, replaced by a hidden `<input name="type">`, and its count line is now
`Showing\n1–10of 125 results`: an en dash, no space before "of".

**4. The PDF listing overshoots slightly** — it lists a handful of works whose
scan does not resolve. Discovered by accident through a *text* discrepancy;
nothing we run would otherwise have caught it, and the PDFs themselves have
never been fetched. So "has a PDF" means the metadata page shows a link,
nothing more.

## The proofread axis is real but not a census

Since the rebuild the site states it outright: unproofread texts are shelved
as "AI-converted books" (`correct_ocr` 0 in the shelf JSON), proofread ones as
"Unicode Books" (`correct_ocr` 1). Before that it showed only as a banner in
the `readbook3` reader HTML ("This text is machine converted"), invisible to
the listings and the metadata. rivulet's `fetch_fulltext` still probes that
banner and journals it as `unproofread`; the two agree on 1,314 of 1,316
books (checked 2026-11-06).

Two cautions, unchanged by the rebuild:

- **Do not report the corpus-wide ratio on its own.** It is **batch structure,
  not per-book judgement**: the flag tracks when a book was ingested, not how
  carefully it was read.
- **"Proofread" is not evidence of finished proofreading.** The site runs a
  two-stage *Proofread → Review* workflow tracked to a page offset inside each
  book, and leaks per-book progress notes into the served text. Every such
  note found so far sat on a book journalled `unproofread=False` while stating
  it was incomplete. Neither `False` nor a place on "Unicode Books" means more
  than "not flagged as machine-converted".

## Thumbnail filenames are the only "when was this added" signal

The site publishes no upload date. The thumbnail filename embeds a Unix
timestamp, and `pipeline/upload_dates.py` reads it — an inferred convention, not
a documented field, and **it already changed once mid-2023 without
announcement**. Re-verify on each pull. Serial order corroborates it
(ρ≈0.972); see `serial-bands.md`.

## Filing is inconsistent, and it is the site's inconsistency

- **Authorship and categorization are independent axes** — a work's category
  says nothing about who wrote it, and the two must not be rolled into one
  hierarchy.
- **Filing conflates author with commentator** in places, so an author node can
  collect works someone else wrote.
- **Superseded empty duplicates exist** — a serial can point at a record the
  site has since replaced, leaving the old one served but empty.

## The home page advertises a third set of totals

Since the rebuild its statistics block matches the listings (9,574 e-books,
4,242 Unicode, 2026-11-06). Its prose still claims "6,800 books" and "4,500+
searchable texts", and elsewhere "4,598 digitized texts" — still a third set of
numbers.

## Open

- **Serial uniqueness is snapshot-derived** and possibly circular — if the
  upstream scraper deduplicated on serial, our check would look exactly like
  this. Test against overlap works the snapshot never captured.
- **Is `readunicodetype.php?id=` an alias for `readunicode.php`?** Assumed, not
  verified.
