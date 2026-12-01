# Step 4.3g (plan CP4b, step 2): explanations, traps and the learner flag on Reading and Listening pages

Spec: `spec.md` ("Why the wrong answer tempted you"), `step-4.3f.md` (offline explanations, blind trap pick, planted-test bar met 30 Nov 2026).
Owner's go-ahead: 1 Dec 2026 ("alright start cb4b"). This is **PR 2 of the three** in `spec.md`: learner pages and the flag (step 3 is "Theo dạng câu hỏi" and the Hôm nay link).

## What it does
After a learner answers a served bank question — in Reading practice (`/doc/{slug}`), on a submitted timed Reading test (`/doc/{slug}/thi`), or on a submitted whole-passage Listening test (`/nghe/bai/{slug}`):

- **Code names the trap** for a wrong True/False/Not Given answer (the six chosen/key pairs, e.g. `false_for_not_given` → *"Nhầm SAI với KHÔNG CÓ THÔNG TIN"*), a wrong completion answer (`too_many_words`, `wrong_form`, `spelling`, `other`), and a wrong headings paragraph where the learner chose a heading that belongs to another paragraph (`wrong_part`).
- **Stored explanations** (from `reading_explanations`, made offline in step 4.3f) are attached **only** when:
  1. `status = 'verified'` (never `generated`, `dropped` or `unsupported`),
  2. both `passage_sha256` (NFC) and `item_sha256` match the current passage and question,
  3. the learner has **not** flagged that item's explanation.
- **Blind-checked traps only:** for multiple choice and unused headings, a wrong option's `trap` name is returned and shown **only** when `trap` is set and `trap_checked` is `true` (`shown_trap` in `app/reading/explain.py`). Earlier explanations whose traps were not checked blind (`trap_checked` absent or false) keep their verified explanation text, with `trap: null`.
- **Shown order:** wrong options and unused headings are mapped from stored order to the fixed shuffled order the learner saw (`presented(item)`), labelled `A.`–`D.` or `1.`–`N.`, and sorted in shown order.
- **Headings with multiple errors:** a heading used in the wrong paragraph takes priority in the trap line. Otherwise, the first wrong paragraph with a stored explanation supplies the chosen heading. The remaining unused headings can be opened separately.
- **Wrong answer:** shows the Vietnamese trap name (when present), why the chosen option was wrong with passage quotes (when verified for that option), then why the key is right with passage quotes.
- **Right answer (or blank in a test):** shows why the key is right; other wrong options' explanations sit one tap away inside *"Vì sao các lựa chọn khác sai?"*.
- **Label and flag:** every shown explanation carries *"Giải thích tự động, đã kiểm tra chéo bằng máy; chưa được giáo viên duyệt."* and a one-click *"Giải thích này sai?"* button (`POST /reading/items/{item_id}/explanation-flag`). Flagging records a Bronze learner-feedback row in `reading_explanation_flags` (a flag can hide an explanation for that learner, never promote one) and hides it immediately and on future answers by that learner.
- A repeat flag keeps the original row. The explanation and its model-checked trap disappear together. A separate trap classified by code remains visible.
- **No verified explanation:** the question is served and graded as before, with the deciding sentence (`evidence`) only (plus code's trap line on a wrong T/F/NG, completion, or swapped-heading answer).
- **Recording traps for step 3:** `reading_answers` and `listening_answers` gain a nullable `trap` column (migration `0057`), storing the shown trap code for each wrong answer so step 3 ("Theo dạng câu hỏi") has real data from day 1.

## Rules kept
- No model calls in any request; no change to BKT evidence, grading, or the recommendation engine.
- Never show an unchecked explanation (`status != 'verified'`) or an unchecked trap name (`not trap_checked`).
- Reading and Listening passage privacy is unchanged: explanations and keys never leave the server before answering.
- The new flag route is added to the web proxy allow-list (`apps/web/app/api/backend/[...path]/route.ts`) and checked through the real proxy.
- A question withdrawn during a timed test still receives its grade. Its stored explanation is withheld.

## Migration (`0057_reading_explanation_flags.sql`, additive)
- `alter table reading_answers add column if not exists trap text;`
- `alter table listening_answers add column if not exists trap text;`
- `create table reading_explanation_flags (id bigint generated always as identity primary key, learner_id uuid not null references learners (id) on delete cascade, item_id text not null references reading_items (id) on delete cascade, reason text check (reason is null or length(reason) <= 300), flagged_at timestamptz not null default now(), unique (learner_id, item_id));`

## What is measured
- Pure unit tests for code traps (T/F/NG 6 pairs, completion rules, headings swap vs unused heading), `trap_checked` gating, fingerprint invalidation, and shown-order remapping.
- Real-database API tests for Reading practice, timed Reading tests, whole-passage Listening submit, `trap` persistence on `reading_answers` and `listening_answers`, hiding on learner flag (per learner, idempotent), and rejecting unknown learners/items.
- Web Vitest tests for strict decoding of `trap` and `explanation` (including backwards compatibility when absent) and Vietnamese trap naming (including `detail_not_main`).
- Phone-size Playwright browser tests covering wrong/right explanations, "Vì sao các lựa chọn khác sai?", and flagging on Reading practice, timed test, and Listening passage, plus a real-proxy check of `POST /api/backend/reading/items/{id}/explanation-flag`.

## Not claimed
- That any explanation or kept trap name is right without a teacher's Gold sample (30 shown explanations on the portal, `spec.md`).
- That naming the trap improves later Reading accuracy (hypothesis only; tracked once real data accumulates).
- That existing `generated` bank explanations are ready to show: only `verified` ones whose fingerprints match are served (`check` runs offline).

## Bank coverage

A fresh import of the committed bank has two approved questions. Both have `item_ok` disagreements between the code check and the blind checker, so neither qualifies for serving. Five of the six verified explanations belong to questions still awaiting approval. Real explanation accuracy awaits the teacher's Gold sample.

## Local verification

Ruff and mypy passed. The focused PostgreSQL suite passed 20 tests. Web typecheck, lint, Prettier with the checkout's line endings, and all 325 Vitest tests passed. Six phone-size Playwright tests passed across the three surfaces. A live Pixel 7 browser and the real web proxy checked pre-answer privacy, post-answer feedback and flag persistence. That run used one already verified bank question with an approval simulated in the disposable database.

The production API and web images built and the isolated stack reached healthy. The three simulation checks against the committed baselines passed. The full API suite passed 2,727 tests with 26 skips on Windows after shortening seven WAV fixture display IDs to fit the Windows environment limit. The tests and assertions were unchanged. A Linux attempt reported Docker `unexpected EOF` at 88%.

Repo-wide browser and smoke verification is still open. The full phone-size run passed 62 of 70 tests, including every CP4b test. Five of the eight failures passed on retry. The remaining tests could not find the Dictionary result for `important`, lacked the answer fixture for `third-conditional-1`, or timed out waiting for the essay analysis heading. The full smoke script reached the API, proxy, runner and vocabulary, then hit a Writing analysis error on the first pass. On the last retry the sandbox timeout step returned a response without the expected `status` field (`KeyError: 'status'`).

## Tasks
- [x] T1 Migration `0057_reading_explanation_flags.sql` and pure helper module `apps/api/app/reading/feedback.py` with unit tests
- [x] T2 Wire `ReadingPractice`, `ListeningPassages`, and `POST /reading/items/{item_id}/explanation-flag` with real-DB API tests
- [x] T3 Web proxy allow-list, decoders, client, i18n strings (`vi.ts`, `en.ts`), shared `ExplanationBox` component, and integration in Reading practice, Reading timed test, and Listening passage
- [x] T4 Vitest, focused Playwright, real-proxy verification, and documentation
- [ ] Repo-wide checks green before merge
