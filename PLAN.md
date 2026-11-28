# PLAN — NodeTrail

**The one plan.** Where the project is, what comes next, and how each phase is judged done. It replaces
`docs/v2/plan-english-pack.md` (20 Nov 2026), which stays for its history and full log; that plan came from the owner's proposal
(`docs/v2/english-pack-proposal.vi.md`) and the strategy agreed on 18 Nov 2026. What the product does: `SPEC.md`. How we work:
`AGENTS.md`. What waits on the owner: `dolater.md`. Experiments: `research/`.

**Keep it current.** Update the Status column and the Log in the same pull request that lands the work or records a decision.
Status values: `done`, `built` (code done, gate not measured), `in progress`, `next`, `planned`, `specified`, `parked`, `cut`.

## Goal and order of priority
NodeTrail is one codebase with three kinds of value, in a fixed order:
1. **Learning:** the owner reaches IELTS 7.0 overall in summer 2027 (exam assumed 1 Jul 2027 until the owner sets a date),
   then friends and family use it free.
2. **Measured independently:** progress comes from independent tests every 4 weeks, never from NodeTrail's own estimates.
3. **Better algorithms from the data:** knowledge tracing, forgetting, reliable generated content.
4. **A portfolio** for ML engineer, AI engineer and data science roles: case studies with hypothesis, method, results and
   limits, negative results kept.

Time is split as about 65% learning English with NodeTrail, 25% building and research, 10% writing up. The exam comes first:
if building eats study time, stop at the nearest gate. Budget: 30–40 hours a week.

## Where we are (20 Nov 2026)
- **Built and in CI:** phases 0–3 and most of phase 4; the validation system (V1–V5); the two maps and "Hôm nay"; FORGET-001
  collection. 2,290 API tests and 240 web unit tests pass; 39 browser tests run on the whole stack in CI.
- **No phase gate is measured yet.** Every gate waits on the owner or on a reviewer: the owner's daily use and baseline test,
  a teacher's labels, examiner-banded essays, recordings labelled by a phonetics-trained reviewer.
- **Content is still draft.** Grammar items, the word list, the sample lesson, the error map, the competency links and the
  pronunciation tips wait for a teacher. Reading: 30 OpenStax texts, 291 questions on the current passages (52 verified and
  waiting for the owner's review, 2 approved, 206 waiting for blind checks run by a daily batch).
- **Most time-critical:** the owner's **baseline test** on all four skills. Every week of learning before it is a week the
  progress study cannot see.

## Roadmap to summer 2027
| When | Focus | Done when | Status |
|---|---|---|---|
| 18 Nov – 31 Dec 2026 | **Stabilise and baseline.** Validation system; Reading MVP; the two maps and the recommendation engine; FORGET-001 collecting; a baseline from an independent test on four skills; KT-001 and FORGET-001 data collection starts | NodeTrail is the owner's daily study tool; the baseline is recorded | in progress: everything built; baseline and daily use pending |
| Jan – Feb 2027 | **Learn and research.** Daily use; the first essays rated by an independent rater; KT-001 report; FORGET-001 first numbers (after 4+ weeks) | A first ML case study with real data | planned |
| Mar – Apr 2027 | **AI reliability and analytics.** VER-001 benchmark of the question pipeline; Speaking (phase 5); human-in-the-loop review in steady use; learning analytics | Two more case studies with evidence | planned |
| May – Jun 2027 | **IELTS first.** Feature freeze except fixes; exam practice; independent mock tests | Exam readiness measured, not guessed | planned |
| Summer 2027 | **Exam and portfolio.** The exam and its result; reports, an English README, architecture docs, a demo | The portfolio is published; negative results stay in it | planned |

If the exam result falls short of 7.0, the honest record of the gap is still part of the portfolio. Realistic gains from the
studies the owner's research cites (to check in the papers): about +0.5 band after 200–240 hours of instruction (Elder and
O'Loughlin, 2003), +0.30 on average after about 284 hours (Kang et al., 2021), faster from bands 4–6 than above 6.5. A 7.0 is a
matter of structured hours.

## Product phases and their gates
A phase ends only when its gate is measured, with labels of the tier the gate names (`specs/validation/spec.md`). A missed
target is recorded with the number and the reason, never hidden.

| Phase | Goal (spec) | Gate (measured) | Status |
|---|---|---|---|
| 0 | Foundations: code sandbox, one-command start, CI runs the whole stack | Escape tests; code practice through the API; start confirmed on the owner's laptop | done |
| 1 | Roadmap, level test, vocabulary, grammar (`specs/level-test/`, `vocabulary/`, `web-english/`, `grammar-lessons/`) | Placement accuracy ≥ 90% with ≤ 20 questions (simulated now: 85% single-gap, 92% any state, the recorded baseline); verifier catch rate on 50 planted-error items; the owner studies daily for 2 weeks | built; gate pending (daily use, planted items, teacher review) |
| 2 | Writing, Task 2 then Task 1 (`specs/writing/`, steps 2.1–2.10) | Error → node mapping ≥ 90% on 100 errors checked by a teacher; QWK ≥ 0.7 against examiner bands on 50–100 private essays; band stability | built; gate waits on examiner-banded essays and a teacher |
| 3 | Pronunciation (`specs/pronunciation/`, steps 3.1–3.7c) | False alarms ≤ 10% on 50–100 of the owner's kept recordings labelled by a phonetics-trained reviewer (Gold), before any red mark; speechocean762 baseline recorded (sentence r 0.59, phone AUC 0.86) | built; gate waits on the reviewer's labels; 3.6b part 2 waits on the L2-ARCTIC licence check |
| 4 | Reading and Listening (`specs/listening-reading/plan.md`, checkpoints CP0–CP6) | Every question verified blind and reviewed before it enters the bank; an expert's labels against the checker on 50 items (agreement, kappa) | in progress (table below) |
| 5 | Speaking Part 1–3, then opening to testers (`specs/speaking/`; 5.4a examiner test built 27 Nov) | Per-user limits and a daily cost cap working; ≥ 5 of 10 testers still using it after 2 weeks; old errors falling over 4 weeks; word error rate and grammar-flag accuracy measured | specified; waits on the owner's decisions |

### Phase 4 checkpoints
| CP | Work | Status |
|---|---|---|
| CP1 | Texts: 30 OpenStax texts (B2–C1, licence read by the owner); Simple English Wikipedia (A2–B1) must be fetched on the owner's laptop | partly done (OpenStax done) |
| CP2a | Generation (DeepSeek) and blind check (free Ernie), every call logged with a cost cap; a daily batch checked up to 45 questions (19–28 Nov) | done: 267 verified, 14 needs_review; 76 stale unchecked dropped; daily task off |
| CP2b | Planted-error test of the checker on Reading items (50 faulty + 50 good) | next (needs the bank; "two defensible answers" faults need a teacher) |
| CP3 | Owner's review queue (`/duyet-doc`, by passage, keyboard) and the agreement report | built; the owner's review of 52 questions pending |
| CP4 | Reading practice and timed tests (`/doc`), Silver questions only | built |
| CP4b | Why the wrong answer tempted you: first on a test taken outside the app (`step-4.3d.md`), then on the bank's questions (planted-test gate) | in progress: 4.3d part 1 built (paste, check, mark, explain); part 2 built (pacing, the summary, words kept as cards); skill tags and time per question specified (`step-4.3e.md`) |
| CP4c | Exam details: time warnings, highlighting, side by side, play-once mode | proposed; order is the owner's call |
| CP5 | Listening: dictation and gap-fill (5a), whole passages (5b), shadowing; the audio check (4.4a) built ahead | built; the owner decides whether the machine voice is good enough for whole passages |
| CP6 | Gate report `docs/v2/reading-listening-eval.md` | planned (needs CP2b and the teacher's 50 labels) |

## Next, in order (the owner may reorder)
1. **Owner:** baseline test on four skills (a Cambridge book under exam conditions, scores recorded with `app.progress.cli`);
   daily use; find a teacher (reviewer brief in `specs/validation/reviewer-brief.vi.md`). These unblock more than any build.
   Reviewing the bank's Reading questions on `/duyet-doc` is optional now (when more drills are wanted).
2. **Speaking research and decisions:** a deep-research run (including recognisers that fit a CPU-only machine with about
   4 GB), then the recogniser and the transcript consent wording (`docs/v2/asr-candidates.md` recommends Whisper small.en).
3. **Build next: feedback on a Reading test taken outside the app** (`specs/listening-reading/step-4.3d.md`, CP4b first, owner's
   decision 22 Nov): paste the passage, questions, official key and your answers; code marks against the official key; the model
   explains each wrong answer with CP4b's trap list (unchecked label); vocabulary cards from the passage. Part 2 also gets position
   and pacing (passage 1–3, the learner's "đoán"/"không kịp" marks, a "có thể do thời gian" line; code only). Then CP4b for the bank's
   own questions, with skill tags on each question in the same call (`step-4.3e.md`: six sub-skills, Bronze, summaries only,
   never BKT) and time per question in the timed test, CP4c exam details, CP2b planted test, the CP6 report, then phase 5 Speaking. The bank stays for drills and
   Listening; reviewing it is optional now, not daily work.
3b. **Speaking first steps (owner's go, 27 Nov):** the examiner test is built (`/noi/thi`, step 5.4a) and the criterion
   bands in the progress study (`specs/validation/step-v4.md`, T6), 5.1 transcripts (Whisper small.en) and 5.2 fluency
   numbers and 5.3a grammar and vocabulary checks by code. and 5.4b guided practice. 5.6's feature extraction is built (the corpus waits on the owner's licence note). 5.3b (the model's feedback) is built behind a draft notice: the owner sets its wording and judges 20 points. 5.5 is built and shut: it opens when the owner's privacy review is done (was: then 5.5 accounts and limits for testers).
4. **Writing feedback quality (step 2.11):** measure stability on ~20 web essays (the owner collects them); the TR/CC
   structure checks are built (2.11b); then the blind check of claims (planted test first), "Sửa trước" to 3 items. Writing's main measure is
   errors per opportunity next to sentence complexity, not a band. A band closer to the examiner's (step 2.12: descriptor caps,
   a model per criterion) is built and compared with the pinned scorer by `writing_score develop`; it is measured only on
   examiner-banded essays, which are the owner's to collect.
5. **Ongoing:** fixes from the owner's use (the daily Reading blind-check batch ended 28 Nov).

## Research tracks (`research/`)
| Id | Question | Status |
|---|---|---|
| KT-001 | Does BKT predict the next answer better than simple baselines (past accuracy, moving average, Elo)? Time split; AUC, log loss, Brier, calibration; also on a public dataset | planned (needs a dataset's licence and the owner's answers) |
| FORGET-001 | What is forgotten after about a week, and does FSRS know? Does BKT overestimate retained grammar? | collecting since 18 Nov; first report after about 4 weeks (≥ 200 delayed reviews) |
| VER-001 | How reliable and costly is the generated-content pipeline? Defect escape, false rejection, review rate, cost per accepted item | planned (needs the teacher's 50 labels) |
| PRON-001 | Does comparing /æ/ only with /ɛ/ make that sound group usable? | done on synthetic speech: false alarms 60% → 10% |
| DIAG-001 | Can a cognitive diagnosis model (DINA, G-DINA, NeuralCDM) tell Reading sub-skills apart better than one overall skill? Public dataset with an expert Q-matrix | planned, after KT-001 (one learner cannot calibrate a CDM) |
| SPK-001 | Can a small model on fluency, vocabulary and grammar measures, trained on human-rated speech (Speak & Improve Corpus 2025, CEFR levels), estimate a speaking level well enough to show? QWK ≥ 0.75 on held-out speakers, then checked against the owner's rated mocks | planned, after Speaking 5.1–5.2 and the corpus licence read in full |

Deep knowledge tracing, a home-made LLM or a band model trained from scratch are not planned: there is not enough data, and
choosing the simple model that fits, and showing why, is the stronger evidence.

## Decisions waiting on the owner (detail in `dolater.md`)
- Order of the next builds: CP4b, CP4c, CP6, Speaking.
- Speaking: the transcript consent wording for 5.3 (the recogniser is chosen: Whisper small.en, 27 Nov); a trained rater for the mock test every 4 weeks; the Speak &
  Improve Corpus 2025 licence read in full (SPK-001).
- Whether the machine voice is good enough for whole-passage Listening.
- Licences to read: L2-ARCTIC (Vietnamese speakers, pronunciation benchmark), Simple English Wikipedia, the male voice's
  datasets.
- Paying reviewers or not; a paid checker or not (free models allow about 40 Reading checks a day).
- Before anyone else records: a privacy review of the voice policy. Before any paid tier: replace or relicense the NonCommercial
  sources.

## The owner's hands-on work (for the career goal)
The measurement and analysis are the owner's, not the agent's: the placement curve and the verifier catch rate with intervals
(phase 1); scorer selection, QWK and the fine-tuning notebook (phase 2); GOP and false-alarm evaluation (phase 3); the agreement
report against a teacher (phase 4); fluency measures and the tester report (phase 5). One decision-log entry a week in
`docs/v2/decision-log.md`, in the owner's words.

## Frozen and parked
- **Frozen (21 Nov 2026, owner's decision): everything that is not the English app.** Deep Research, the topic flow, code
  practice, uploads, other subjects (maths, Python, statistics) and the contest specs stay in the repository and keep passing
  CI, but nobody builds on them before the exam. The exact paths: `AGENTS.md`, "English only".
- **Parked English ideas** (later, if they earn their place): Elo item difficulty, mastery hysteresis wired with stored
  state, the classroom layer (slides, whiteboard), login and payment (login returns with phase 5's testers).

## Risks
- **The project eats study time.** Stop at the nearest gate.
- **No reviewer found.** Every gate needs Gold labels; without a teacher the app stays a well-tested draft. Finding one is
  the owner's single most important non-study task.
- **One learner.** N-of-1 data cannot support general claims; reports say so.
- **Free checker limits and drift.** Ernie is a free preview model: rerun the planted test before each batch; dots is the backup.
- **Scores are estimates.** Every score shown is a range until measured against examiners. Speaking: never a band from a
  model's opinion; a CEFR level with its IELTS range only after SPK-001's bar, and hidden again if the rated mocks disagree.
- **Solo practice has limits.** Speech-recognition feedback helps most with explicit corrections and with peers, least alone and
  for stress and intonation; one Vietnamese study saw no Speaking band gain. NodeTrail is one part of Speaking practice, next to
  speaking with a partner or teacher.
- **Licences.** NonCommercial and ShareAlike sources block a paid tier until replaced.

## Log
| Date | Change |
|---|---|
| 2026-11-28 | Speaking 5.10 built (`step-5.10.md`), owner's go "alright do 1 and 2 and 3" after the owner showed another app's teacher-marking view: **a rater marks a kept test** through the reviewer portal. The owner sends a kept, finished examiner test to a chosen rater by command (`make-batch --content speaking_test --learner ID`, privacy rule kept); the rater hears each answer and sees the questions and the machine transcript (no measure, hint or AI point), marks the four criteria as whole bands 0–9, may add an overall band, a comment and comments on passages selected in the transcript (quotes checked as exact substrings); stored as a Gold `ielts_rater` label; the owner reads the rater's own marks on the result page and enters them with `python -m app.progress.cli from-rater` (refuses a label with no overall band and a second entry). **Nothing is computed from the bands.** No migration, no model call. Run for real through the API and the web proxy on synthetic speech with a made-up rater; no real rater has used it |
| 2026-11-28 | Speaking 5.9 built (`step-5.9.md`), same go: **"báo lỗi"** on every hint, AI point and transcript (not an error, mis-heard, wrong suggestion, invented, other; the transcript with what was really said), stored in `speaking_reports` (migration 0054) and summarised by `python -m app.speaking.reports summary` (a lower bound on false alarms, and the recogniser's word error rate from the typed corrections; the owner's judgement is Bronze); **fillers marked in the sentence** and **the word being spoken lit while the audio plays**. A proxy gap found on the real stack (DELETE of a report returned 404 until its path was allowed) is in `lessons.md`. No band, no model call |
| 2026-11-28 | Speaking 5.8 built (`step-5.8.md`), owner's go "alright make it": the four IELTS criteria of a finished test as a page of **plain numbers in their own units** (fluency: speech rate, pauses inside and between clauses, long pauses, fillers, repeats, longest run; vocabulary: MTLD, share above B1, unknown; grammar: hints per 100 words with endings apart; pronunciation: not measured on free speech), each with "Xem ví dụ" (the answers where it shows most) and a button that practises the weakest answer, the last tests side by side, and the rater's own criterion bands in their own table (`GET /speaking/trend`, read through `app/progress`). **No band, no 4-to-9 bars, no colour that judges**: SPEC's rule is kept. No migration, no new model call. Run for real on synthetic answers with a rated mock entered through the real CLI; not looked at on the owner's real answers |
| 2026-11-28 | Speaking 5.7 built (`step-5.7.md`), owner's go "1 and 2 go" after the owner showed another app's result page: the transcript shown as a sentence with each hint in place (struck and replaced; a possibly-missing ending underlined, never struck; a repeat muted), a **pause strip** (the speech stretches and the pauses of step 5.2, drawn; click to hear from there) and "Luyện lại câu này" on a finished test's answer (starts guided practice on that question). **Not taken from that app:** a band per answer and four criterion chips (IELTS rates a whole test; no band from a model's opinion). No score, no migration, no new model call. Answers measured before this show no strip. Run for real on a synthetic clip with a planted pause; not looked at on a real answer yet |
| 2026-11-28 | Speaking 5.6 first half built (`step-5.6.md`), owner's go "build 5.6": SPK-001's **feature extraction**, `python -m app.speaking.spk001 check|extract MANIFEST`: any manifest of recordings to one row per recording of the app's own measures (5.2 fluency, 5.3a vocabulary and grammar-hint rates), resumable, output only under git-ignored `data/private/`, a speaker in two splits refused, and `corpus` rows refused until the owner's licence note exists (the experiment does not start before the licence is read and signed). **No corpus was touched and no adapter was written** (its layout is unread); the model, the evaluation, the report and the CEFR→IELTS range stay the owner's, and the level appears on no page until the bar is met. Run for real on four synthetic clips; the worker now builds its language step through the same `build_step` |
| 2026-11-28 | Reading blind checks done (CP2a, `step-4.2e.md` T5), owner's decision: the daily task is off; 267 verified, 14 needs_review, 2 approved, 6 rejected. The 76 unchecked questions of passages replaced on 20 Nov (never checkable) dropped as stale by the new `itemfile drop-stale`; import carries the drop and the label backfill skips them. 1 headings question stays unchecked (the free checker never answered) |
| 2026-11-28 | Writing: seconds per stage of an essay's analysis are recorded (owner's go): `analyse`, `checks`, `band`, `corrections`, `feedback`, `structure`, `evidence` and `total`, in the stored result under `_timings` (never sent to the browser) and in the log, to decide the web page's polling limit and any parallel model calls from measurements. No migration. Note in `step-2.1.md`; not yet read on real essays |
| 2026-11-28 | Speaking fixes from the owner's first real answers (owner's go): repeats ("for much for much") are counted apart from grammar hints and listed as hesitation; the AI feedback prompt addresses the learner as "bạn", is told what the tools counted as repeats and self-corrections, and code drops points that blame them (`step-5.3.md` and `step-5.3b.md`, "Fix"). First real data: 2 answers, transcript mishearings on names and accented words, 2 of 5 LanguageTool hints were repeats, 3 of 4 AI points good; the recogniser's word error rate is still unmeasured |
| 2026-11-28 | Speaking 5.3b built (`step-5.3b.md`), owner's go "build 5.3b": the model's written feedback on one answer's transcript, asked by a button after a notice, written by the worker through the gateway (task `speaking_feedback`), 2–5 points each quoting the transcript (checked by code: a point whose quote is not an exact substring is dropped; so are a missing-ending point and any talk of a band), labelled "gợi ý từ AI"; never a score, never evidence, owner only. **The consent wording is still the owner's decision: the notice is a draft marked "Bản nháp".** Migration 0053. Run for real on a synthetic transcript: 4 checked points, US$0.002; quality not measured |
| 2026-11-28 | Writing 2.12 part 2 built (`specs/writing/step-2.12.md`, "Build note, part 2"): `writing_score develop` now compares five band methods on the same folds (constant, feature baseline, the pinned scorer, a per-criterion descriptor model, and the mean of the last two) with QWK intervals, per-criterion QWK, range coverage, the effect of each cap, and a recommendation among the servable methods that says whether it clearly beats the baseline; the owner's choice is stored in `scorer.yaml` (`method`, `descriptors`) with `--write-descriptors`; `band_for` serves it (no band without a LanguageTool analysis). A flaw found while testing: the model kind was decided inside each fold; now once for the whole development set. Run for real on synthetic essays only. Nothing is measured on examiner-banded essays and no learner sees a different band |
| 2026-11-28 | Pronunciation recordings get a three-try cap (owner's go; migration 0052): a failure while the service was reachable (HTTP 5xx or 429, a hang past the timeout) is counted, the third marks the recording `failed`, and one with fewer failures goes first. A service that is not there (refused connection, still loading its weights) is not counted, so recordings are not lost during the first-start download. Fix note in `step-3.3.md` |
| 2026-11-28 | Speaking 5.5 built (`step-5.5.md`), owner's go "build 5.5" and four decisions: a one-time invite link per tester, **built but kept shut** (testers cannot record until the owner's privacy review sets `TESTERS_MAY_RECORD`), limits of 3 mock tests and 20 practice tries a Vietnam day (assumptions), and a report of counts plus the testers' own numbers (only for testers who accept an optional research notice, whose wording is a draft). The phase gate's "≥ 5 of 10 testers still using it after 2 weeks" is computed by `python -m app.testers.cli report` with an exact interval. Migration 0051. Run for real through the web proxy; no tester has used it yet |
| 2026-11-28 | Speaking 5.4b built (`step-5.4b.md`), guided mode (`/noi/luyen`, owner's go "build 5.4"; the strict mock was 5.4a): idea building for Part 2 and 3 before speaking (a shape, three opening questions, topic words authored per cue card and theme and checked against the word list; never a script, never during speaking), then the same question again up to three times with 100%, 75% and 50% of the time (assumptions), each try's numbers side by side with no verdict; only the first try counts as evidence of fluency. A try is a `guided` sitting, so the worker is unchanged. Migration 0050. Run for real on unrelated synthetic clips: plumbing only; whether repeating helps is the owner's N-of-1 check |
| 2026-11-28 | Speaking 5.3a built (`step-5.3.md`), 5.3 split in two: 5.3a is code on our own machines (no model call, so no new consent): the memorised-phrase and repeated-text check, LanguageTool and ERRANT grammar hints (GRAMMAR and CONFUSED_WORDS only) each playable at its moment, a possibly-missing -s/-ed ending kept apart from grammar, vocabulary numbers (MTLD, share above B1, unknown, repeated words); answers under 15 s of speech get numbers only; hints never move mastery. 5.3b, the model's written feedback with checked quotes, sends the transcript to a provider and waits on the owner's consent wording. Migration 0049. Run for real on synthetic speech without LanguageTool (its image cannot be built here); hints tested with a scripted LanguageTool. Migration 0049 |
| 2026-11-28 | Speaking 5.2 built (`step-5.2.md`): fluency numbers under each transcript and pooled for the test: speech and articulation rate, pauses (found in the raw audio, counted between clauses and inside a clause), long pauses, fillers, the longest fluent run, the share of the time asked; counts only, no verdict, no model call. Found on the real recogniser: Whisper writes a full stop at a long pause, so punctuation as a clause end made pauses decide their own class; the clause ends now come from a parse of the words alone (approximate: run-on speech is missed). Migration 0048. Run on synthetic speech with planted pauses; the owner checks five of their own answers |
| 2026-11-28 | Worker fixes from a code review (owner's go): an essay left `analysing` by a stopped worker is queued again at worker start; failed essays no longer count towards the day's limit; a Speaking answer is tried at most three times (migration 0047) and a failing one goes behind the others; essays run before transcription; the transaction no longer stays open during the transcript call. Owner's decision: Writing's `part_missing` is a hint, not an issue (the model's "answers" claim has no quote to check; `step-2.11.md`). Pronunciation's retry loop not yet changed |
| 2026-11-27 | Writing 2.12 part 1 built: the official Task 2 band descriptors read (ielts.org PDF, May 2023; the owner's environment now allows ielts.org); four caps in `data/writing/caps.yaml` with their quoted lines (no paragraphing → CC ≤ 5 by code; part missing → TR ≤ 5, no position → TR ≤ 4, position flips → TR ≤ 6 from 2.11b, notes only); the proposed two-paragraph cap dropped (no descriptor line supports it). Descriptor features per criterion in `descriptor_features.py`. Nothing applied or wired in; nothing a learner sees changes |
| 2026-11-27 | Speaking 5.1 built, owner's decision Whisper small.en: the recognition service `asr/` (faster-whisper int8, the verbatim prompt, no previous-window conditioning, voice activity detection, words under 50 ms dropped; weights pinned by revision and SHA-256; compose profile `asr`; a ninth CI job, so 18 checks), the worker transcribes each examiner-test answer, the result page shows it labelled "Máy chép lại, có thể sai", the WER tool for the owner's typed references. Consent `speaking-v1` (the transcript outlives the 24-hour audio). Migration 0046. Run here on espeak speech: learner errors and fillers kept, 12 s in 2 s, 0.76 GB; nothing invented over 8 s of noise. Real-voice WER is the owner's |
| 2026-11-27 | Progress study T6 built: a rated Writing or Speaking sitting stores the rater's four criterion bands (`--criteria fc=7,lr=7,gra=6,p=7`; Writing tr, cc, lr, gra), checked whole bands 0–9 from a rater or self, never with an answer key; the report names the lowest and its change since the last sitting with criteria. The skill's band stays the rater's. Migration 0045 |
| 2026-11-27 | Speaking 5.4a built (`/noi/thi`): a voice examiner reads authored Part 1–3 questions (five draft tests) with the real timing (Part 2: one minute to prepare, stopped at 2:00), each answer recorded and replayed afterwards, nothing shown while speaking, no score, no model call, no evidence. Owner only; audio cleared after 24 hours unless kept. Migration 0044. Checked with the fake microphone at shortened timing; a real test at real speed is the owner's |
| 2026-11-27 | From the owner's research on IELTS Speaking scoring and open scoring models (Bronze), the agent's three proposals approved: (A) rated Writing and Speaking mocks store the rater's four criterion bands, the report names the lowest (`step-v4.md` addition; NodeTrail never computes a band from them, the Speaking round-down rule being unpublished); (B) step 5.2 counts pauses between clauses and inside a clause; (C) SPK-001 compares a ready-made scorer and tries speechocean762 pronunciation models and error-free clauses as inputs. Not adopted: an LLM scoring criteria from the band descriptors (no evidence, unstable, against the band rule). Speaking 5.4a specified (`step-5.4a.md`, owner's go): a voice examiner test before transcription. Docs only |
| 2026-11-27 | Speaking band rule changed, owner's decision: "no Speaking band before the exam" becomes a CEFR level with its IELTS range, labelled an estimate, for a full mock only, from a model trained on human-rated speech (Speak & Improve Corpus 2025, Cambridge, non-commercial licence) that reaches QWK ≥ 0.75 on held-out speakers and agrees with the owner's rated mocks; never from an LLM, as a point or per criterion. Research track SPK-001 added (after 5.1–5.2). Prompted by a Speaking app the owner saw (full mock, then a band with sub-scores): the rest of its result page fits the existing spec. The owner's real band still comes from rated mocks every 4 weeks. Docs only |
| 2026-11-27 | Writing step 2.12 specified, owner's request (a band closer to the examiner's): descriptor caps (from code findings only; 2.11b's model findings shown as "có thể bị giới hạn", never applied without a `SPEC.md` change) and a ridge model per criterion on descriptor features, compared with the pinned scorer on the same splits; the simpler model wins on overlapping intervals. No band changes until the owner's examiner-banded essays exist. Not built |
| 2026-11-27 | Owner's request, after comparing another IELTS app's home page: **today's plan with progress** (the first list of the day is fixed in `today_plans`, migration 0043; each activity marked "Đã xong" from today's answers by assumed thresholds, a rough time each, "1/4 đã xong"), **this week's study days** (`GET /today/week`, Monday–Sunday from saved answers; a calendar, no streak: `SPEC.md` non-goal kept and clarified) and **dictionary search** over the word list (`/tu-dien`, `GET /vocab/search`, English or Vietnamese with diacritics). Specs `specs/two-layer-map/step-m5.md`, `specs/vocabulary/step-dictionary.md`. The owner asked why another app lists 10,929 cards against our 3,663 words: cards per sense and phrase, from Oxford lists we cannot import; more NGSL-family lists (TSL, BSL) stay a later choice after the 50-entry check |
| 2026-11-27 | Reading 4.3d part 2, second half built: the passage's words above the learner's level (level test, else B1) and the B1+ words of the sentences that decided wrong answers, each with its sentence and the word list's draft gloss, kept as saved-phrase cards (gap-fill on the passage sentence, FSRS, `/tu-vung`). No model call. Migration 0042. Usefulness on real passages not measured |
| 2026-11-27 | Reading 4.3d part 2, first half built: the passage's place (1–3) and the learner's "đoán"/"không kịp" marks on the check step; a "không kịp" answer gives no evidence; the summary across pasted tests per question type (share right with an exact 95% interval, the top trap) and the pacing line ("có thể do thời gian" when late errors are 20+ points higher and half are blank or marked; thresholds assumed). Migration 0041. Vocabulary cards next. Tested with a mocked model and API only |
| 2026-11-27 | Reading diagnosis, from the owner's research on cognitive diagnostic assessment (Bronze), the agent's recommendation approved: pacing in 4.3d part 2 (passage position, "đoán"/"không kịp" marks; a "không kịp" answer gives no evidence, added to `SPEC.md`); skill tags on each question and time per question in the timed test (`step-4.3e.md`), tags Bronze and in summaries only, BKT unchanged; a CDM is research on public data (DIAG-001, after KT-001). Docs only |
| 2026-11-26 | Vocabulary: Wiktionary coverage measured (`specs/vocabulary-import/step-wiktionary.md`, owner's request): kaikki.org's wiktextract dump would add a British IPA to 713 of the 981 words without one (IPA 73% → 93%); its British IPA agrees with ours on 93% after notation folds; Vietnamese translations for 68%. Nothing imported; Wiktionary's licence and an enrichment step are the owner's decisions |
| 2026-11-23 | Reading 4.3d part 1 built (CP4b first): paste a test taken elsewhere on `/doc/bai-cua-ban`, the model lists the questions, code reads the official key and the learner's answers, the learner confirms, code marks, each wrong answer explained with the trap list (code names T/F/NG and completion traps) and labelled "chưa kiểm chứng". Owners only; one BKT observation per answered question, once per test fingerprint. Migration 0040. Real-paste accuracy not measured |
| 2026-11-22 | Owner's decision: Reading feedback on tests taken outside the app (Cambridge books, official samples) comes next, as CP4b's first step (`step-4.3d.md`): pasted, marked by code against the official key, wrong answers explained with the trap list, vocabulary cards, evidence once per question; the pasted test stays private. The generated bank stays for drills and Listening; its review is optional. Cambridge material never enters the bank |
| 2026-11-22 | Writing 2.11b built: each Task 2 question's parts (authored; for an own question proposed by code and ticked by the learner, owner's decision), one separate `writing_structure` call describing position and paragraphs with quotes checked in their paragraph, and code's findings (missing part, no position, flipped position, "có thể chưa được phát triển" as a hint). Owners only, never evidence; precision not measured. Migration 0039 |
| 2026-11-21 | Writing step 2.11 from an outside review of the feedback (owner's adjustments): stability measurement (tool built; ~20 web essays to collect), TR/CC structure checks with development as a hint, a blind check of claims by Gemini after a planted test, "Sửa trước" to 3 items, and errors per opportunity next to complexity as Writing's main measure |
| 2026-11-21 | Writing step 2.10, owner's request: write on your own Task 2 question (checked, private to the essay) and a timed 40-minute exam mode on any Task 2 question (server clock, late marked) |
| 2026-11-21 | Writing step 2.9 from an outside review: errors grouped by kind, word count apart from Task Response, complexity as reference, the 0.25 raw-score threshold labelled an assumption, rewrites checked for kept meaning (new facts, flipped negations, dropped argument) |
| 2026-11-21 | Writing: a band per criterion (TR, CC, LR, GRA) specified, owner's request (`specs/writing/spec.md` 8b): shown as a range only where that criterion reaches QWK ≥ 0.7 on held-out examiner-banded essays, never without the overall band. Import of item files now brings newer checks into decided questions (#131) |
| 2026-11-20 | Speaking guided mode, owner's decision: idea building for Part 2/3 (a way to build an answer, never a script) and the same question up to three times with shrinking time for fluency; only first tries count as evidence |
| 2026-11-20 | The owner's Speaking research read (Bronze): it confirms our recogniser measurements. Added to `specs/speaking/spec.md`: recogniser settings, pauses from the raw audio, checks before feedback, a missing -s/-ed never a grammar error, uncertain words, and **no Speaking band before the exam** (the progress study gives it). Solo-practice limits under Risks |
| 2026-11-20 | Lighter loading: `CLAUDE.md` no longer loads `MAP.md` (read on demand); the product's rules live only in `SPEC.md` (Contract), and `AGENTS.md` points to them |
| 2026-11-20 | `PLAN.md` becomes the one plan, with `AGENTS.md` (how we work) and a rewritten `SPEC.md` (what the product does and the rules it keeps), all checked against the code. The target is 7.0 overall (the owner's setting in `data/maps/ielts-competencies.yaml`, 18 Nov); the older plan's 6.5 came from the 14 Nov proposal. Earlier history: `docs/v2/plan-english-pack.md` |
| 2026-11-20 | Say-word: one attempt per recording (migration 0037). Writing 2.6–2.8, CP5b whole passages, shadowing fixes, OpenStax passages cleaned (106 new questions); CP4b specified |
