# Step 5.8: the four IELTS criteria as a page, in plain units, with examples and practice

Spec: `spec.md` ("The band"); steps 5.2, 5.3a, 5.7. Owner's go-ahead: 28 Nov 2026 ("alright make it"), after the owner showed another app's
four-criteria report. **We take its structure, not its numbers: no band, no 4-to-9 bars, no score of any kind** (`SPEC.md`: no Speaking band or criterion
score from a model's opinion; IELTS rates a whole test, not one answer).

## What the learner sees (the result of a finished test, above the answers)
A panel with the four IELTS criteria as tabs, each part in **its own unit**, never a band:
- **Fluency and coherence (FC):** speech rate (words a minute), pauses inside a clause and between clauses (a minute), pauses of 2 s or more, fillers
  and repeated phrases (per 100 words), the longest fluent run.
- **Lexical resource (LR):** lexical diversity (MTLD), the share of words above B1, words the list does not know, the words repeated most.
- **Grammatical range and accuracy (GRA):** grammar hints per 100 words, and the missing -s/-ed endings per 100 words **apart** (they may be pronunciation
  or the recogniser).
- **Pronunciation (P):** a link to Phát âm for read-aloud practice. Step 5.12 adds replay clips to this tab for the owner after a finished mock.
Each part has **"Xem ví dụ"**: the answers where it shows most (up to 3), each a button that scrolls to that answer, with its sentence, hints and pause
strip (step 5.7). Each tab has **a button that practises the weakest answer for that criterion** (guided practice, step 5.4b). Numbers are shown as
numbers: no colour says good or bad.
Below the panel, **"Các lần thi gần đây"**: the same numbers for the last sittings side by side (a trend, as numbers), and **your rater's criterion bands**
(entered with `app.progress.cli --criteria`, step V4 T6) in their own table, labelled as the rater's, never computed by NodeTrail.

## Rules
- Nothing here is a score. The weakest answer is chosen by one stated number per criterion (below), not by a judgement; ties go to the earlier answer.
- Language numbers (vocabulary, grammar, repeats) use only answers with 15 s or more of speech that were checked (5.3a); the panel says how many answers
  they come from. A number that cannot be measured is shown as "chưa đo", never 0.
- **Weakest answer, by criterion:** FC the most pauses inside a clause per minute (answers with 10 s or more of speech); LR the lowest MTLD among answers
  with one, else the most repeated content words; GRA the most grammar hints per 100 words. P none.
- The rater's bands come from `progress_tests` through `app/progress` only (the one package allowed to read it) and never reach the learning engine.

## How it is built
- `app/speaking/criteria.py` (pure): `build(answers)` gives the numbers, the examples and the weakest answers of one sitting; used by the finished
  test's result (`criteria`) and by `GET /speaking/trend` (the last 12 finished strict sittings and the rater's speaking criterion bands). No migration.
- Web: `lib/speaking/criteria.ts` (decoders), `components/speaking/criteria-panel.tsx` and `trend-table.tsx`, texts, tests.

## What is measured
Unit tests of the pooling (rates from counts over time, word-weighted means, `null` not 0), the examples and the weakest answers, ties; API tests against a real
database (the result's `criteria`, the trend with a rated mock, owner only); Vitest on the decoders; a Playwright test on a mocked result (the tabs, an
example scrolling to its answer, the practice button, no band anywhere). **Not claimed:** that any number means a level; that the weakest answer is
the one an examiner would pick.

## Tasks
- [x] T1 `criteria.py` with tests
- [x] T2 The result's `criteria` and `GET /speaking/trend`; tests
- [x] T3 The panel and the trend table; decoders; texts; Vitest
- [x] T4 Playwright on a mocked result; run for real; docs

## Built (28 Nov 2026)
- `app/speaking/criteria.py` (pure); `criteria` in the finished test's result and `GET /speaking/trend` in `app/services/speaking_tests.py` and
  `app/api/speaking.py` (the rater's bands are read through `app/progress`, the only package that touches `progress_tests`); web
  `lib/speaking/criteria.ts`, `components/speaking/criteria-panel.tsx`, `trend-table.tsx`, the scroll-to-answer in `exam-result.tsx`, the proxy path,
  texts and styles. No migration.
- **Choices made in building:** every number is pooled from counts over time or weighted by words, never averaged per answer; a number that cannot be
  measured is "chưa đo" (no LanguageTool: no grammar rate; MTLD needs 50 words); the fluency tab uses every measured answer, the vocabulary and
  grammar tabs only checked answers of 15 s or more and say how many; the examples and the weakest answer are chosen by the stated numbers
  (ties: the earlier answer), fluency's weakest needs an answer with 10 s of speech and at least one pause inside a clause; the trend is the last 12
  finished strict tests; the rater's table shows the rater's four bands and overall band as entered, labelled by who marked.
- **Run for real** (the recogniser Whisper small.en, the worker step, the API, a rated mock entered with the real `app.progress.cli`, a browser) on
  three **synthetic** answers: the panel pooled 3 answers (115 words, 45 s), the language numbers came from the one answer of 15 s or more, the
  grammar rate read "not measured" (no LanguageTool here), fluency's weakest was none (the planted pauses were between clauses, not inside), the trend
  held the sitting and the rated mock. Plumbing numbers only.
- **Checks:** 7 unit tests of the pooling, examples and weakest answers, 3 API tests on a real database (the result's criteria, the trend newest
  first with the rater's speaking bands and another skill's left out, owner only), 4 Vitest, 2 Playwright tests on mocked results.
- **Not claimed:** that a number means a level; that the weakest answer is the one an examiner would pick; that the criteria names match IELTS's own
  sub-skills (the other app's "linkers" and "topic development" are not measured by code and are not shown).
