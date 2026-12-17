# Measuring the text

How the byte figures come to be, and the mistakes that shaped the method.
Corpus figures here are dated measurements, so re-derive them before you quote them.

## Fetch, store the response as served, parse separately

**Only the network stage sees the source, so never let it be the only copy.**
Before November 2026 the fetcher stripped markup at fetch time and kept only
its own reading of each response. That made two bugs permanent:

- **The `title=` apparatus.** EBS publishes variant readings and glosses in
  anchor tooltips. Tag stripping threw the attributes away along with the
  tags until 2026-08-21. That hit about a quarter of books (10 of 39
  sampled), and the loss was systematic. A book missing 6% of its text still
  passed a 0.999 size-ratio screen, so **size comparisons cannot detect a
  systematic extraction loss.**
- **`toc` / `divisions` / `measured_at`.** An older fetcher wrote these straight
  into `text_sizes.jsonl`, so they existed in no other file, and a rebuild with
  `make count-sizes` deleted them.

Now each reader page is stored gzipped in `data/raw_cache/` before anything
is extracted. Extraction is a pure function of that file (`make fetch-text
ARGS="--reextract"`, minutes, no network). Chapter counts are recorded as
`divisions` in `text_extract_notes.jsonl`. The raws cost about 1 GB gzipped. A
refetch costs ~5,600 requests and about 6 hours, so keeping the raws is the
cheaper side by far.

The same rule applies to anything else a fetch measures: write it to a journal
the fetch owns, never only into a derived file that a later stage rebuilds.

## The size fields subtract; a positive measure would add

`raw_bytes` → `content_bytes` → `transliterated_bytes` is subtraction. The
code removes markup and known furniture (`text_measure.strip_furniture`) and
transliterates what is left, so the figures are only as good as the stripping.
English front matter and publisher boilerplate survive into `content_bytes`.
Measured 2026-08-24, markup was 28.2% of raw bytes corpus-wide, but the median
book lost only 11.5%. A few deeply paginated books carry the aggregate.

The proposed fix is to count only contiguous Devanagari runs. That has to be an
**extra column, never a replacement.** A positive Devanagari test scores
romanized Sanskrit as nothing: serial 2367 is the whole Rigveda in roman
transliteration, 1.4 MB with no Devanagari. Label the new figure
Devanagari-script content, not Sanskrit content. Detecting romanized Sanskrit
is a separate and harder problem. The other Atlases share this work, so its
scope is in `sagara-sangama/notes/scratch/language-aware-sizing-spec.md`.

## Every text lands in one bucket

The audit (`_text_size_ids`) sorts each measured work into exactly one of three
buckets: Devanagari text, empty (under `MIN_TEXT_BYTES`), or text in another
script (Devanagari share under `NO_DEVANAGARI_SHARE`). That threshold was read
off a gap in the corpus; the comment beside it gives the gap.

**The share test runs first, so a short stub that is all Devanagari counts as
healthy text.** Serial 3085 `candrikabinduh` is two chapter headings, 276
bytes. **A byte floor cannot catch it.** Genuine short texts sit on both sides
of it: 2942, the Gāyatrī mantra (255 bytes), the one-verse Rāmāyaṇas 2938 and
3177 (~565), and Upaniṣad excerpts 4155 and 4149 (323, 483). What condemns 3085
is that its text is nothing but its own chapter headings, so a test would have
to look for that. A hand verdict cannot fill the gap either. `manual_verdicts.json` may only narrow a finding the measurement
made, never assert one. That guard keeps hand-written claims from going stale.

**"The site lists a reader" means the site claims text exists, not that it
does.** For a while 2736 could not be read (login wall at the time). That made
it a third state, claimed but untestable, distinct from both empty and has-text.
It was fetched in 2026-11 once reading became anonymous.
