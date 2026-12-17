# TODO

**The backlog spine.** Every open item lives here. The top-level notes hold the
evidence and explain how things work.

Delete a finished item rather than keeping it checked. If it taught something
worth keeping, promote that to a top-level note or a code comment first. See
`../CLAUDE.md`.

## Interface

- [ ] **`ai_converted` is not a filter.** It shows as a badge and a "browse AI"
      shelf link, and About totals the shelf (`ai_shelf`). Before reporting a
      ratio, read `site-structure.md` "The proofread axis is real but not a census".
- [ ] **Use `languages` in the frontend.** Both builders emit the normalized
      set per work and nothing reads it. A filter or a third axis? That's a design question.
- [ ] **Show more metadata inline.** A work row shows author, publish year,
      size and format badges. Decide while browsing which other shipped fields
      (publisher, editor, commentators, translator, pages…) earn a place.
- [ ] **Check the diacritic-folded search in a browser.** `kadambari` should
      find `कादम्बरी` (14 works). The folding logic was tested, but nobody has
      seen it work on the page.
- [ ] **`WORK_LIST_CAP` does not bound a domain.** It caps each sub-domain, so
      दर्शनानि renders ~2100 works. Virtualized rendering would fix it, but not yet.
- [ ] **Prune `docs/styles.css`** (60 KB, inherited from the wikisource atlas
      and never pruned). Measure which rules are dead before cutting.

## Data

- [ ] **`all_stats` omits `last_changed`**, a `CONTRACT.md` field the fetch
      journal could supply.
- [ ] **Deduplicate author strings.** 3407 strings, 2521 of them singletons.
      Normalizing whitespace, case and punctuation collapses none, so matching
      needs orthographic rules, the way `languages.py` folds languages.
- [ ] **Short Devanagari stubs count as healthy text.** 3085 holds only two
      chapter headings (276 bytes), but no byte floor separates it from real
      one-verse texts. See `measuring-text.md`, "Every text lands in one bucket".
- [ ] **Positive Devanagari-run measure**, now scoped by
      `sagara-sangama/notes/scratch/language-aware-sizing-spec.md`. See
      `measuring-text.md` for what it must not do.
- [ ] **Re-run `make snapshot-analysis`** on the 2026-11 text, which now
      includes the apparatus. `scrape-vs-snapshot.md` was measured before that.
- [ ] `count_snapshot_sizes.py` prints a stale `(sibling observes ~1.975x)`
      beside the real ratio (1.880x when last checked).

## Retire the snapshot track

- [ ] **Delete** `config.snapshot_root`, `parse_snapshot.py`,
      `count_snapshot_sizes.py`, `build_snapshot_tree.py`, `snapshot_tree.json`,
      the `--snapshot` serve flag, Makefile group 1 and `snapshot-defects.md`.
      Delete `build_changelog`'s coverage overlay too (`--inventory`,
      `snapshot_ids`, `snapshot_works`). It measures the gap between the two
      corpora, so it has no one-track form. The tree also reports a false
      `pdf_count` of 0 on the snapshot track, and that goes with it. Before
      deleting, make sure the `raw_etexts` checkout is stored somewhere durable.
