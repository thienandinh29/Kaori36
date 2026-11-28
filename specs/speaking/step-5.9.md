# Step 5.9: "báo lỗi" (tell us it is wrong), fillers in the sentence, and the word that follows the audio

Spec: `spec.md`; steps 5.3a, 5.3b, 5.7. Owner's go-ahead: 28 Nov 2026 ("do 1 and 2 and 3"), after the owner showed another app's marking view. No score, no band,
no new model call.

## What the learner does
1. **Reports a mistake in one click** on any hint, any AI point and the transcript: "Không phải lỗi" (it is fine), "Máy chép sai" (the recogniser mis-heard),
   "Gợi ý sai" (it is an error but the suggestion is wrong), "AI bịa chi tiết" (the AI said something the answer does not say; AI points only), "Khác", with an
   optional short note. For the **transcript**, the learner may type what they really said, word for word. A report can be taken back.
2. **Sees fillers in their sentence** ("um", "uh", "er"…) highlighted neutrally, next to the hints and repeats. They are counted, not corrected.
3. **Sees the word being spoken light up** while the recording plays, in the sentence.

## Why (what it measures)
Today the owner would type references for 20 answers and judge 20 hints by hand (`dolater.md`). Reports collect the same judgement as a by-product of use:
- **How often a hint or an AI point is wrong**, by kind: reports over hints shown. It counts only what the owner chose to report, so it is a **lower bound on the
  false-alarm rate**, never the rate itself. Said plainly in the report.
- **The recogniser's word error rate** from the transcripts reported with "what I really said", reusing the WER tool (fillers kept and removed, 95% interval).
- **Nothing here is a label for a gate.** The owner's judgement is learner feedback, Bronze (`SPEC.md`: the owner is not the judge of correct English). It tells us
  where to look and what to fix; a teacher's labels decide whether a gate is met.

## How it is built
- **Migration 0054 (additive):** `speaking_reports` (answer, learner, target `hint` | `ai_point` | `transcript`, kind, the reference to the hint or point, what was
  really said, a note), one report per answer, target and reference (a second report on the same thing replaces the first).
- **API:** `POST /speaking/answers/{id}/reports`, `DELETE /speaking/reports/{id}`; every answer in a result or a practice carries its `reports`.
- **Report tool:** `python -m app.speaking.reports summary` writes the counts and the word error rate to git-ignored `data/private/speaking-reports.json`.
- **Web:** a small report button and form (`report-button.tsx`), fillers as a mark in `lib/speaking/inline.ts`, the word that follows the audio (`inline-text.tsx`,
  `exam-result.tsx`). Texts in Vietnamese.

## What is measured
Unit tests: the report's validation (which kind goes with which target), replacing and removing, owner-or-tester only, the summary's counts, its word error rate against
the WER tool, the filler marks, the active word. API tests on a real database. A browser test (report a hint and the transcript, the filler marked, the active word).
**Not claimed:** that reports are complete (only what the owner reports); that a reported hint is wrong in fact (a teacher decides).

## Tasks
- [x] T1 Migration 0054; the service and routes; tests
- [x] T2 The report tool; tests
- [x] T3 The report button and form; fillers and the active word; Vitest; Playwright
- [x] T4 Run for real; docs

## Built (28 Nov 2026)
- Migration `0054_speaking_reports.sql`; `app/speaking/reports.py` (checks, storage, the summary, `python -m app.speaking.reports summary --learner ID`);
  `POST /speaking/answers/{id}/reports`, `DELETE /speaking/reports/{id}` and `reports` on every answer of a result or a practice; web
  `components/speaking/report-button.tsx` (the provider and the button), fillers as a mark and `activeWord` in `lib/speaking/inline.ts`, the lit word in
  `inline-text.tsx`, the audio events in `exam-result.tsx`, the proxy paths, texts and styles.
- **Choices made in building:** which kind fits which target is checked in code (a hint cannot be "AI bịa chi tiết"; a transcript is only "Máy chép sai"); a
  reference keeps only its allowed keys (text, suggestion, times; or the quote), so nothing else is stored; a second report on the same thing replaces the first;
  at most 100 per answer; a filler is marked only where nothing else is, and never struck; the lit word stays on through a short gap (half a second) and goes
  dark in a pause; the button sits on every hint, every AI point and the transcript, not on the sentence's marks (they are the same hints).
- **Run for real** (the API, the proxy, the database): a transcript report with what was said through the proxy (201), a hint report that breaks the rule
  refused (422), the report listed on the result, the summary tool (counts, and the word error rate once a transcript report has "what I said"), delete
  through the proxy (204, then 404, a GET 405, a cross-origin delete 403). **That check found a real bug the mocked browser test could not see: the proxy
  refused the new path (404) until it was added to its allow-list** (`lessons.md`).
- **Checks:** 5 unit and flow tests of the report rules, storage, replacing, ownership and the summary; 8 Vitest (the decoder, the key, the filler marks, the
  active word); a Playwright test (a filler marked, the word that follows the audio, a hint reported and taken back, the transcript reported with what was said).
- **Not claimed:** that a reported hint is wrong in fact; that the counts are rates (only what the owner reports: a lower bound). Real answers of the owner's
  have not been reported yet.
