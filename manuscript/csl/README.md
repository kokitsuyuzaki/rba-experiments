# Citation style

Genome Biology uses the Springer NLM/Vancouver numeric style with bracketed in-text citations.

- `genome-biology.csl` — the journal's own entry in the official CSL repository
  (`https://github.com/citation-style-language/styles/blob/master/dependent/genome-biology.csl`,
  eISSN 1474-760X). It is a *dependent* style: it carries no formatting rules of its own and
  declares `springer-vancouver-brackets` as its independent parent.
- `springer-vancouver-brackets.csl` — that parent
  (`https://github.com/citation-style-language/styles/blob/master/springer-vancouver-brackets.csl`),
  title "Springer - NLM/Vancouver (citation-sequence, brackets)", `citation-format="numeric"`.

`scripts/phase7/build_manuscript.sh` passes the parent to pandoc, because pandoc's citeproc does not
resolve a dependent style's parent by itself. Both files are kept so the chain is auditable.
Downloaded 2026-12-27. Licence: CC BY-SA 3.0 (stated in each file's `<rights>` element).
