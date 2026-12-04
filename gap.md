# gap.md — the guard rail: what an agent must not change, and the gaps we know about

**Why this file exists.** The owner wants any agent (Claude Code, Codex, others) to be unable to change something important by
accident. Read this before you change or add anything. It does not replace `AGENTS.md`, `SPEC.md` or `PLAN.md`; if it disagrees
with them, say so and ask the owner (`AGENTS.md` rule), do not pick one silently.

**The protocol (owner's rule, 29 Nov 2026).** Whenever you change or add something, check it against this file in the same
change, and update this file if it moves a gap, adds a protected thing or closes a gap. A pull request that touches a protected
item in section 1 without the owner's written go is wrong, however green CI is.

## 1. Protected: change only with the owner's explicit go (and in `SPEC.md` first where it is a rule)
| What | Where | Why |
|---|---|---|
| The product's rules | `SPEC.md`, "Contract" | The one list of rules the code keeps; a change to a rule is the owner's decision, made there first |
| No Speaking band from a model, except the labelled 5.11 trial range; only the approved owner-only raw average on free-speech pronunciation | `SPEC.md` "Scores shown to learners"; `specs/speaking/spec.md` "The band", "Pronunciation" | 5.12 is replay and 5.14 is an experimental aggregate with coverage. Neither is a pronunciation band or evidence. |
| Fixed gate bars and thresholds | `PLAN.md` gates; `step-4.3f.md` ("at least 18 of 20 caught, at most 2 of 20 alarms, trap keep at least 50%"); `evals/baselines/` | Set before a run so a result cannot be tuned to pass; raise a baseline only with the owner |
| Merged baselines and committed results | `evals/baselines/*.json`, `evals/verifier/*.yaml` | They are the record, including negative results; never overwrite a past result, add a new file; an incomplete report (`meets_bar: null`) may be completed in place; a completed one is never rewritten |
| Merged migrations | `supabase/migrations/` (0056 is the latest) | Additive only; never edit one that has been merged |
| Frozen contest code and data | `AGENTS.md`, "English only: what is frozen" | Keeps CI green only; do not build on it, read it for ideas or refactor it |
| The owner's review decisions and labelled data | Bronze labels, `data/private/` (git-ignored) | Never overwritten by an import; private data and recordings are never committed |
| Secrets | `.env` | Never read, print or commit; document variables in `.env.example` |
| Already-decided items | `HANDOFF.md`, "Already decided, do not reopen" | Target 7.0; no Speaking band as evidence; Cambridge material never enters the shared bank |
| History | `docs/archive/`, the `PLAN.md` Log | Add rows, never rewrite old ones |

**Also never:** push to `main`, force push, skip or quarantine a failing test to get green, lower a bar, show sample or synthetic
data as real, show a learner an unchecked explanation or trap name, or spend beyond a cap the owner stated.

## 2. Known gaps between the documents and the code (so nobody "fixes" them the wrong way)
Checked on `main` at `54a3908` (29 Nov 2026) unless marked *reported*. Fixing these is a docs-only change and needs no go beyond
the owner's request for it; fix them in one small pull request, each to what the code and `PLAN.md` Log already say.
**Closed on 29 Nov 2026: G1–G3 (`#180`) and G4–G8 (`docs/close-gap-g4-g8`).** Keep the closed rows as a record.

| # | Gap | Right fix |
|---|---|---|
| G1 (closed) | `HANDOFF.md` line 7 said #179 was "merged when CI is green" | Say `main` at `54a3908`, #179 merged; keep the next steps |
| G2 (closed) | `SPEC.md` said "Last checked 20 Nov" and "79 paths" | Recounted from the app's OpenAPI: 103 paths on 29 Nov; the date says only the route count was re-checked, the feature rows were last read in full on 20 Nov (G7 is the open part). No rule edited |
| G3 (closed) | `step-4.3f.md` named `reading_explain_check`; the code reuses `reading_check` | Now names `reading_check` and says the other task was tried and removed |
| G4 (closed) | `.env.example` had no `ASR_URL=` or `TESTERS_MAY_RECORD=` | Added `ASR_URL=`, `ASR_MEMORY_LIMIT=`, and `TESTERS_MAY_RECORD=` (empty, with comments) to `.env.example` |
| G5 (closed) | `PLAN.md` "Where we are (20 Nov 2026)" and the `README.md` honest-status section cited 20 Nov numbers | Updated to the 29 Nov numbers in the `PLAN.md` Log and `HANDOFF.md` |
| G6 (closed) | `PLAN.md` phase table listed Phase 5 as "specified" while 5.1–5.11 were built | Status updated to `in progress` (`5.1–5.5`, `5.7–5.11` and `5.6` part 1 built; gate unmeasured) |
| G7 (closed) | `SPEC.md` feature 10 "Explanations of wrong answers" was "specified" | Updated to `partly built: made and checked offline; no learner page until the planted test passes` (4.3d pasted tests built) |
| G8 (closed) | `dolater.md` "Last updated 20 Nov" and old counts; `specs/listening-reading/tasks.md` and `specs/speaking/tasks.md` top checklists lagged the built steps | Updated `dolater.md` date, Reading counts, and `.env.example`/Speaking notes; ticked built items in both `tasks.md` files |

## 3. Known gaps in what is measured (never close these by wording)
- **Speaking 5.14:** the original-audio mean covered 12/18 recordings in the synthetic rerun. The paired scorer tied `sheep` and `ship` against the same target. Agreement with a pronunciation rater on learner recordings is unmeasured. The 5.11 retry also used ASR errors in its grading rationale. See `evals/baselines/speaking-full-regression-1.json`.
- **Speaking 5.12:** low recogniser confidence selects clips for replay. The replay cutoff and the usefulness of the clips
  on the owner's real recordings have no independent measurement.
- **CP2b has a runner and a 100-case draft** (`specs/listening-reading/step-4.2g.md`). The controls, the
  original keys behind the key swaps and the two-defensible-answer cases await English teacher review.
  The live run has no results yet.
- **No phase gate is measured.** Every gate waits on the owner or a reviewer. Do not write "passed", "verified" or "accurate" for
  any gate until its measured number is in `evals/` and the bar is met.
- **CP4b part 3's fresh planted run finished 40 of 40 on 30 Nov and met the planted-test bar** (`evals/baselines/reading-explain-planted-2.json`: caught 20/20 [83%–100%], false alarms 1/20 [0%–25%], trap keep 7/12 = 58% [28%–85%]). Planted faults are easier than model faults and the trap-keep interval is wide on 12 traps. Step 2 has learner pages and flags (`step-4.3g.md`). In a fresh database, both approved questions from the committed bank have disputed `item_ok` labels, so the serving rule excludes both. Explanation and tag correctness still waits on a teacher's Gold sample.
- **Backup free checker retired:** `dots-studio/dots-3-note-preview:free` returns HTTP 404 on OpenRouter (observed 30 Nov).
- **Content is draft** until a teacher reviews it; checks are Bronze or Silver, never Gold.
- **One learner.** N-of-1 data supports no general claim; reports say so.
- **Not run on real data:** Speaking 5.1–5.11 were run on synthetic speech or a few real answers; no rater has used the rater
  page; 4.3d was tested with a scripted model only.
- **Money:** US$0.287 of the US$0.30 explanation cap is spent; more generation needs a new cap from the owner.

## 4. Decisions waiting on the owner (an agent may propose, never decide)
The US$10 checker credit; the next
explanation cap; CP4c, CP6 and Speaking order; the notice wordings for 5.3b and 5.11; the privacy review before
`TESTERS_MAY_RECORD`; the SPK-001 corpus licence (signed on the owner's word, 29 Nov; (c): the owner will publish only method, results and benchmark, never data, and the licence text is not yet checked for it; the licence note is written and the corpus is installed; its text is still unread by an agent); a teacher and a trained rater. Full list: `dolater.md`.

## 5. Before you open a pull request: a 60-second check
1. Did I touch anything in section 1? If yes, where is the owner's go, quoted?
2. Did I change the rules, a bar or a baseline? That is `SPEC.md` first, and the owner's call.
3. Did I add or close a gap? Update sections 2 to 4 of this file.
4. Did I run every check in `AGENTS.md`, "Checks", and say what I did not run?
5. Is my claim a measured number with its interval, or a guess? Label guesses "assumption".
