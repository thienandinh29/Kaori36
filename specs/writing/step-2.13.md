# Step 2.13: the grammar checker and the error rate, measured on the Write & Improve Corpus 2024

**Status: specified (30 Nov 2026).** Proposed by the agent (29 Nov), the owner downloaded the corpus (30 Nov). Research only,
offline, on the owner's laptop: **nothing a learner sees changes**, no model is called, and no rule in `SPEC.md` moves.

## Why
Writing marks errors with LanguageTool and ERRANT (step 2.2) and plans to use **errors per opportunity** next to sentence
complexity as its main measure (step 2.11). Neither has been measured: we do not know how often a flag is right, which
errors it misses, how much of what learners get wrong `data/writing/error-map.yaml` covers, or whether the error rate tracks
proficiency at all. The corpus gives about 5,050 essay sets by 766 learners, the first and final drafts annotated with
grammatical errors by experts, and an indicative CEFR label on each final draft (Nicholls, Caines and Buttery, 2024,
https://doi.org/10.17863/CAM.112997). The annotations are expert labels; the CEFR labels come from certified but
non-operational examiners, a weaker tier.

## The licence, and the rules it gives this step
Read by the agent from the text the owner pasted (29 Nov). The owner writes `data/private/wi-2024/LICENCE.txt` after
signing; every command refuses to start without it.
- Non-commercial research and education only; nothing derived from it in a product that is sold.
- **Models only locally hosted, or through an API that keeps no data for training.** The gateway's providers (DeepSeek, the
  free OpenRouter models) do not meet this, so **no command in this step imports the gateway** (a test checks it). This also
  applies to the chat with the agent: only names, counts and column headers go into the chat, never corpus text
  (`scripts/corpus_layout.py` prints exactly that).
- Never given to anyone, whole or in part, on GitHub or Hugging Face: the corpus stays in git-ignored `data/private/wi-2024/`.
- **No derived item (a model, data statistics) released without CUP&A's prior approval.** "You may publish the results of
  research", citing the paper. So the reports stay in `data/private/wi-2024/` until CUP&A says whether committed metrics
  (precision and recall, a correlation) count as "data statistics". Nothing derived is committed before that answer, and
  no model is trained on the corpus in this step.
- Excerpts of under 100 words may be published; this step publishes none.

## What is measured
**M1. The checker against the experts.** For each annotated draft: the experts' edits are ERRANT's typed edits between the
original and its correction (or the release's own edits, if it ships them typed; decided after the layout is read). The
app's edits come from the app's own path (`analyse_grammar`: LanguageTool on the original, the minimal-correction check,
ERRANT types). Reported, per ERRANT type and per CEFR level, with 95% intervals from a bootstrap **over learners** (one
learner's essays are not independent):
- precision and recall of detection (spans overlap) and of the typed edit (span and type); F0.5, as in grammar correction
  work;
- **map coverage:** the share of the experts' edits whose type has a row in the error map with a node, and the most
  frequent types without one (A2 to B2 first, where the owner's grammar nodes are).

Precision is a lower bound: an expert writes one correction, and a right flag that differs from it counts as wrong. A sample
of disagreements is not read by the agent (it is corpus text); the owner may read 20 locally, as Bronze.

**M2. Does the error rate track level?** For each final draft: errors per opportunity for articles (per noun phrase),
agreement and tense (per finite verb) and noun number (per noun), opportunities counted by code with spaCy, and the
complexity measures of step 2.2. Computed twice: from the experts' errors (is the measure itself sound?) and from the app's
flags (does it survive the checker's noise?). Reported: Spearman correlation with the CEFR label and the median per level,
with learner-bootstrap intervals; and first draft against final draft within each set (paired). **The bar, fixed before the
run (an assumption):** the rate tracks level when the correlation is negative with an interval excluding 0 and the medians
fall from B1 to B2 to C1. The first-to-final change is revision after the platform's own feedback, not learning, and is
reported as that.

## Not claimed
- Nothing about IELTS bands: the labels are indicative CEFR levels and the prompts are not IELTS Task 2. The band gate still
  needs the owner's examiner-banded essays (step 2.12).
- Nothing about Vietnamese learners in particular (the corpus's learners come from many countries; whether it records first
  language is read from the layout).
- Not the gate's "error → node mapping ≥ 90% correct": whether a mapping is right for teaching is a teacher's judgement. M1
  says what the map misses, not whether its rows are right.
- No change to what is flagged or shown. If M1 finds error types with low precision, showing them differently (for example
  as "có thể") is the owner's decision, proposed with the numbers.

## Tasks
- [ ] T1 (owner) sign, write `data/private/wi-2024/LICENCE.txt` (signed, date, the rules above in your words), put the corpus
  in `data/private/wi-2024/`, run `python3 scripts/corpus_layout.py data/private/wi-2024` and paste its output (names,
  counts, headers; no text). Built: the layout script (30 Nov).
- [ ] T2 (agent) the adapter: the release to one row per draft in `data/private/wi-2024/drafts.jsonl` (set, learner, version,
  CEFR label, original, corrected or edits), refusing without the licence note or outside `data/private/`; tests on a
  made-up corpus in the same layout.
- [ ] T3 (agent) M1, `python -m app.evalkit.wi_checker`: resumable, LanguageTool results cached under `data/private/`
  (profile `writing`, on the laptop; LanguageTool cannot be built in the cloud sandbox), report to
  `data/private/wi-2024/checker-report.json`.
- [ ] T4 (agent) M2, `python -m app.evalkit.wi_error_rate`: the opportunity counts as pure functions with unit tests (they
  are the tracker's later, step 2.11), report to `data/private/wi-2024/error-rate-report.json`.
- [ ] T5 (owner) run both on the laptop and read the reports; the agent writes the findings here without corpus text; the
  email to CUP&A (`dolater.md`) decides what may be committed.
