# Step 5.7: your sentence with the corrections in it, a pause strip, and "practise this answer again"

Spec: `spec.md`, step 5.2 (the pauses), 5.3a and 5.3b (the hints and the AI points). Owner's go-ahead: 28 Nov 2026 ("1 and 2 go"), after the
owner showed another app's result page. **No score, no band, no new model call, no new rule.** The other app's per-answer band and four
criterion chips are not taken (IELTS rates a whole test, and a band from a model's opinion is against the rules).

## What the learner sees
1. **The transcript with the corrections in it.** Under each answer the transcript is shown as sentence, with every hint at its place: a
   struck-through word or phrase and the suggested replacement beside it. Three kinds of mark, all labelled "gợi ý, có thể sai":
   - a grammar or word-choice hint (LanguageTool) or an AI issue with a "có thể nói": the words struck, the suggestion beside them;
   - a possibly-missing -s/-ed ending: **not struck**, only underlined with the suggestion in small type (it may be pronunciation or the
     recogniser);
   - a repeat (step 5.3a): muted and dotted, never struck: hesitation is counted, not corrected.
   A mark can be clicked to hear that moment when the audio is still there. Where two marks cover the same words, the tool's hint wins
   over the AI's, and the AI's still shows in its own list. Answers without word timings show the plain transcript as before.
2. **A pause strip** under the audio: the answer's length as a bar, the stretches you spoke dark and the pauses as gaps, a pause inside
   a clause outlined in amber, a pause between clauses in grey, a pause of 2 s or more in red. Click anywhere on it to hear from there. It is the
   same pauses the numbers count (step 5.2), drawn; nothing new is measured and no verdict is made.
3. **"Luyện lại câu này"** on each answer of a finished test: starts guided practice (`/noi/luyen`) on that very question, with the idea help
   and up to three tries with shrinking time (step 5.4b). Not offered inside guided practice itself, which has its own repeat.

## How it is built
- **API:** `measures` gains `timeline` (the speaking stretches in seconds, gaps shorter than a pause merged) and `pause_marks` (each pause
  with its start, end, `kind` between or inside, and `long`). Made in the same worker step as the other measures. **Answers measured
  before this have neither and show no strip** (the audio may be gone, so they are not re-measured).
- **Web:** `lib/speaking/inline.ts` (pure: words and hints to marks to pieces), `components/speaking/inline-text.tsx`,
  `pause-strip.tsx`, the Vietnamese texts, the button in `exam-result.tsx`. The hints' word ranges come from the seconds each hint already
  stores; an AI point's quote is found in the words by matching normalised words.

## What is measured
Unit tests: the timeline (merging short gaps, leading and trailing silence), the pause marks (kind, long), the word ranges from seconds,
the quote search, overlap rules, the pieces; the decoders. A browser test on a mocked result (corrections in place, an ending apart, a
repeat muted, the strip, the button starting a practice). A run for real with the real recogniser on synthetic clips with planted pauses.
**Not claimed:** that a suggestion is right; that the strip's pauses are the ones an examiner would hear; anything about a band.

## Tasks
- [x] T1 `timeline` and `pause_marks` in the measures; tests
- [x] T2 `inline.ts`, the inline text, the strip, the button; decoders; texts; Vitest
- [x] T3 Playwright on a mocked result; run for real; docs

## Built (28 Nov 2026)
- `speech_runs` and `pause_marks` in `app/speaking/measures.py` and `transcribe.measures_of` (no migration: they live in the stored `measures`
  JSON); web `lib/speaking/inline.ts`, `components/speaking/inline-text.tsx`, `pause-strip.tsx`, the button and the AI points feeding the
  sentence in `exam-result.tsx` and `answer-feedback.tsx`, styles in `english.css`.
- **Choices made in building:** a hint's words are found from the seconds it already stores (nothing new in the database), an AI point's quote by
  matching normalised words; a tool's hint beats an AI point on the same words and a repeat gives way to both; an AI issue appears in the sentence only
  if it has a "có thể nói"; an ending is underlined and never struck; repeats and the strip need an answer of 15 s or more for the repeats (the
  language checks skip shorter ones) but the strip works for any answer measured after this change; the practice button is on the strict test's
  result only; the pauses on the strip are exactly the ones step 5.2 counts (no new threshold).
- **Run for real** (the recogniser Whisper small.en, the worker step, the API and a browser): a synthetic 12 s clip with one planted pause of
  about 1.7 s gave two speech stretches (0.78 to 4.32 s and 6.06 to 10.86 s) and one pause mark between clauses from 4.32 to 6.06 s, as planted, and
  the page drew it. **Synthetic speech and the sentence view on a mocked result only: no real answer of the owner's has been looked at.**
- **Checks:** API tests of the timeline (short gaps closed, long gaps open, silence), the pause marks and the stored result; 8 Vitest on the word
  ranges, the quote search, overlaps and pieces; a Playwright test on a mocked result (a struck hint, an ending apart, a muted repeat, the strip,
  the button starting a practice with the right question).
- **Not claimed:** that a suggestion is right; that the strip's pauses are what an examiner would hear. **Answers measured before this have no
  strip** (they are not re-measured: their audio may be gone).
