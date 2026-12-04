# HANDOFF — where the work stands

The state of the work for whoever picks it up next. **Update it at the end of every session or merged pull request**: overwrite
the sections below, do not append history (history goes in `PLAN.md`, "Log"). If this page disagrees with `PLAN.md`, `PLAN.md`
wins; fix this page.

**Last updated:** 4 Dec 2026, Speaking 5.14 on `feat/speaking-pronunciation-validation`, based on `origin/main` at `c93d38a` (#189).

## Just finished

- **Speaking 5.14 regression:** the 18-answer synthetic rerun had 2.4% word error and took 8:24 in Whisper. The built-in checks caught 3/6 planted errors. LLM language feedback had 75% precision and recall. Twelve confirmed recordings scored in 4:53 with a raw mean of 86.1, and two of three sound substitution pairs ordered correctly. The first band estimate failed validation. The retry used ASR errors to justify the ranges. See `evals/baselines/speaking-full-regression-1.json`.

- **Speaking 5.14 (4 Dec, owner approved):** finished mocks can queue confirmed recordings for a local pronunciation experiment. It reports raw phone closeness with coverage and opens a replayed word in the dictionary for a new read-aloud take. The mean has no independent comparison on real recordings yet.
- **Speaking 5.12** (`step-5.12.md`, local branch `feat/speaking-pronunciation-validation`): after a finished mock, the owner's Phát âm tab
  offers up to three clips where the local recogniser was uncertain about a word. The 0.50 probability cutoff selects clips for review.
  Usefulness on real recordings still waits on the owner and a rater.
- **CP4b step 2** (`step-4.3g.md`, migration 0057): Reading practice, timed Reading and whole-passage Listening return eligible explanations after answering. The flag hides the explanation for that learner. Migration 0057 stores trap codes and flags. The full API suite passed 2,727 tests with 26 skips after a Windows test-ID workaround. The 325 web unit tests, six focused phone-size tests and live proxy check passed. Three wider browser failures and a smoke-script failure are recorded in the step page. Both approved questions in the committed bank have disputed `item_ok` labels, so neither serves on a fresh database.
- **CP2b runner and 100-case draft** (1 Dec, `specs/listening-reading/step-4.2g.md`): the draft is ready
  for expert review before the live blind check. Each usable reply is saved for resume. The evaluation is unmeasured.
- **Speaking 5.3b, the model's feedback** (#169, 28 Nov; migration `0053`): on a result page, "Nhận xét bằng AI" under an answer with a transcript and 15 s of speech (owner only): a notice first (**a draft, labelled "Bản nháp": set its wording**, `dolater.md`), then the worker writes 2–5 points through the gateway (task `speaking_feedback`), each quoting the transcript; code drops a point whose quote is not an exact substring, a missing-ending point and any talk of a band. Never a score, never evidence. Run for real on a synthetic transcript (4 points, US$0.002); whether the points are right is the owner's judgement of 20 (`dolater.md`).
- **Pronunciation retry cap** (#166, 28 Nov; migration `0052`): a recording the service answered 5xx or 429 to, or hung on, is counted; the
  third failure marks it `failed` (audio cleared unless kept) and one with fewer failures goes first. A refused connection or a
  service still loading its weights is not counted. Tested with scripted failures only.
- **Speaking 5.5, testers, built and shut** (#165, 28 Nov; `specs/speaking/step-5.5.md`, migration `0051`): `python -m app.testers.cli add --label X`
  then `invite --tester ID` prints a one-time link `/vao/{token}` (7 days; the button on the page spends it, a link preview does
  not); the tester gets a 30-day HttpOnly session; limits of 3 mock tests and 20 practice tries a Vietnam day; `report` writes
  `data/private/testers-report.json` (counts, retention with an interval, own numbers only for testers who accepted the optional
  research notice). **Recording stays owner-only until you set `TESTERS_MAY_RECORD=true`** after the privacy review. The research
  notice wording is a draft on the join page.
- **Speaking 5.4b, guided practice** (#163, 28 Nov; `/noi/luyen`, migration `0050`): idea building for Part 2 and 3 before speaking (a shape, three
  opening questions, authored topic words; never a script), the same question again up to three times with 100%/75%/50% of the time,
  the numbers side by side; only the first try counts as evidence. A try is a `guided` sitting, so the worker is unchanged.
- **Speaking 5.3a, grammar and vocabulary checks by code** (#161, 28 Nov; migration `0049`): memorised-phrase and repeated-text check, LanguageTool and
  ERRANT hints each playable at its moment, a possibly-missing -s/-ed ending kept apart, vocabulary numbers; answers under 15 s
  skipped; no model call; never mastery. The model's feedback (5.3b) waits on the owner's consent wording.
- **Speaking 5.2, fluency numbers** (#160, 28 Nov; migration `0048`): speech rate, pauses found in the raw audio and counted
  between and inside clauses, fillers, the longest fluent run, shown under each transcript and pooled for the test; counts
  only. The clause split uses a parse of the words, not the recogniser's punctuation (it writes full stops at long pauses).
- **Worker fixes** (#159, 28 Nov): an essay left `analysing` by a stopped worker is queued again when the worker starts
  (one worker assumed); failed essays no longer count towards the day's limit; a Speaking answer is tried three times, then
  `failed`, a failing one going behind untried ones, and no row lock is held during the transcript call (migration `0047`);
  essays run before transcription. **Owner's decision:** Writing's `part_missing` is a hint, not an issue (the model's
  "answers" lists have no quote for code to check; `step-2.11.md`). Side effect: it no longer reaches 2.12's notes, so the
  `part_missing` rule in `data/writing/caps.yaml` cannot fire until the finding is promoted again.
- **Writing 2.12 part 1** (#158, 27 Nov): descriptor caps (`data/writing/caps.yaml`) and descriptor features per criterion;
  nothing applied or shown to learners.
- **Speaking 5.1 and progress study T6** (#156, 27 Nov): transcripts with Whisper small.en in the `asr/` service (migration
  `0046`, consent `speaking-v1`, the WER tool) and the rater's four criterion bands (migration `0045`).
- **Speaking 5.4a, the examiner test** (`/noi/thi`, #154): five draft tests, voice examiner with the real timing, answers
  recorded and replayed, no score; migration `0044`. Checked with the fake microphone at shortened timing; the owner's real
  test at real speed is not done.
- **Home page extras** (#151, owner's request 27 Nov): today's plan fixed for the day with "Đã xong" marks from today's
  answers, estimated minutes and "1/4 đã xong" (`specs/two-layer-map/step-m5.md`, migration `0043`); this week's study days
  as a calendar, no streak (`GET /today/week`); dictionary search `/tu-dien` (`specs/vocabulary/step-dictionary.md`).
- **Speaking band rule changed** (27 Nov, owner's decision, PR #154, docs): instead of "no Speaking band before the
  exam", a full mock test may show a CEFR level with its IELTS range ("ước tính") from a model trained on human-rated speech
  (Speak & Improve Corpus 2025) that passes SPK-001's bar (QWK ≥ 0.75 on held-out speakers) and agrees with the owner's rated
  mocks; never from an LLM, as a point or per criterion. New research track `research/experiments/SPK-001.yaml`. Prompted
  by a Speaking app the owner saw (a full mock, then a band with sub-scores, "practise your weakest answer", replay).
- **Reading 4.3d part 2, second half** (#152, 27 Nov): words from the passage kept as saved-phrase cards (gap-fill on
  the passage sentence, reviewed on `/tu-vung`); migration `0042`. No model call.
- **Reading 4.3d part 2, first half** (27 Nov, #149): the passage's place and "đoán"/"không kịp" marks on the
  check step, the summary across pasted tests per question type and the pacing line on `/doc/bai-cua-ban`; migration `0041`.
  Tested with a mocked model and API; thresholds are assumptions until real tests exist.
- **Reading diagnosis specified** (27 Nov, docs only): pacing in 4.3d part 2 (`step-4.3d.md`, "Position and pacing"),
  skill tags and time per question (`step-4.3e.md`), and the research track DIAG-001 (a CDM on public data, after KT-001).
  SPEC's evidence rule gains: a pasted answer marked "không kịp" gives no evidence. From the owner's CDA research (Bronze).
- **Wiktionary coverage** (#147): measured only; the enrichment step is the owner's decision (`dolater.md`, section 5).
- **Reading 4.3d part 1** (#142, 23 Nov): paste a Reading test taken outside the app on `/doc/bai-cua-ban`; the model lists the
  questions, code reads the official key and the learner's answers, the learner confirms, code marks, each wrong answer is
  explained with CP4b's trap list and labelled "chưa kiểm chứng". Owners only; one BKT observation per answered question, once
  per test fingerprint; migration `0040`. Tested with a scripted model only.
- **Writing 2.11b** (#139): Task 2 structure checks (every part answered, position, a hint on undeveloped paragraphs).
- **Daily Reading blind checks done** (#137–#146, 28 Nov): 267 verified, 14 needs_review, 2 approved, 6 rejected,
  112 dropped (76 of them stale questions of replaced passages, `itemfile drop-stale`), 1 unchecked. The daily task is off.

## Merged in #179 (CP4b part 3, the blind trap pick)
- **Owner's decision "go with option 1"** (`step-4.3f.md`, "Part 3"): the checker no longer sees trap names and picks each wrong option's trap from the closed list; a trap is kept only where its pick equals the generator's and is shown only once checked this way (`trap_checked`; the 6 old explanations need `explain check --redo-traps`). `explain generate --kinds`, `explain_planted build --exclude`; the planted test's bar has a third part (trap keep rate at least 50%, an assumption fixed before the run). 2,695 API tests pass.
- **The fresh planted run is complete (40 of 40 answered, 30 Nov, US$0.0000 spent on free Ernie): `meets_bar: true`** (`evals/baselines/reading-explain-planted-2.json`: caught **20/20 = 100%** [83%–100%], false alarms **1/20 = 5%** [0%–25%; `p35` claim 2], trap keep **7/12 = 58%** [28%–85%, wide interval on 12 traps]). Small CLI fixes: `settings.export_worker_environment()` in `explain.py`/`explain_planted.py`, POSIX `set` path, `--delay` for Baidu's upstream TPM throttle. Backup `dots-studio/dots-3-note-preview:free` now returns HTTP 404 on OpenRouter (retired). Learner explanation pages (step 2) are now unblocked pending the owner's go; US$0.287 of the US$0.30 generation cap is still spent (no more generation without a new cap).

## Merged in #178 (CP4b part 2, the planted test)
- **The planted test of the explanation checker was run and the bar was NOT met** (`specs/listening-reading/step-4.3f.md`, "Part 2: result"): `python -m app.reading.explain_planted build | run`; 40 cases from real
  explanations (20 unplanted, 20 with a fault made by code, 5 of each of four kinds). Ernie caught **15 of 20** (75%, exact 95%: 51% to 91%; the bar is 18) with 1 of 20 false alarms: every fault of three kinds (other
  passage's text, a quote from another paragraph, the key's claim naming a wrong option: 15 of 15) and **none of the trap swaps (0 of 5)**, because the check asks whether the passage supports a claim and a trap
  name is only a label on it. Under the spec this stops and goes to the owner; **nothing is shown to a learner and step 2 does not start**. Options (recommended first, in the step page): the checker picks the trap blind
  and a trap is kept only where both agree, then a fresh planted set; or no trap names for multiple choice and headings; or a second family for the trap. US$0.1347 of the US$0.30 cap spent. 56 explanations are
  committed (`data/english/reading-explanations/`), 6 `dropped` by code checks.

## Merged in #177 (CP4b on the bank, part 1)
- **Reading 4.3f** (`specs/listening-reading/step-4.3f.md`, migration `0056`): `python -m app.reading.explain generate | check | status | export | import`. One DeepSeek call per question
  (task `reading_explain`) writes, in Vietnamese, why the key is right and, for multiple choice and headings, the trap and reason for each wrong option or unused heading, with passage
  quotes, and proposes 1 to 3 skill tags (`step-4.3e.md`). Code checks it (closed trap and tag lists, quotes in the passage, evidence overlap, every wrong option covered by its exact text,
  Vietnamese 20 to 400 characters); then Ernie (the approved `reading_check` task) marks each claim supported or not and picks tags; a tag is kept where both agree (Bronze).
  Explanations travel as committed files like the questions (`data/english/reading-explanations/`; 6 so far). **Nothing is shown to a learner.** A cut was taken: the **planted-test tooling is
  part 2**, before any learner page (then step 2, learner pages and the flag; step 3, "Theo dạng câu hỏi" and the Hôm nay link). Run for real on 6 questions (US$0.0205): 5 passed code checks,
  1 headings question needed a tighter prompt; Ernie supported all 6, which says nothing about its catch rate. The whole bank is about US$0.8 and six daily check batches (the free limit is
  shared with the questions' own checks): the owner's call (`dolater.md`).
- **Not built:** the learner pages (blocked on the owner's decision after the planted test); the tag proposal for pasted tests (`step-4.3e.md` build step 1, code only); the per-skill lines; time per question.

## Merged in #175 (5.11 and the SPK-001 findings)
- **Speaking 5.11, a trial band range from an LLM** (`specs/speaking/step-5.11.md`, migration `0055`, **owner's decision on 28 Nov to change the rule**): on a finished full
  test (all three parts, at least 2 minutes of speech), after a notice (a draft wording), the owner gets a **range of 0.5 to 1 band for Fluency and Coherence, Lexical Resource and
  Grammatical Range and Accuracy only** (never an overall band, never Pronunciation, never a point, never evidence, never in the progress study), from the transcripts, the official
  band descriptors (`data/speaking/estimate/descriptors.yaml`) and the software's counts; quotes and ranges checked by code; up to 3 runs per test, the earlier ranges shown; the rater's
  bands beside it when a rater has marked the test (5.10), a measured comparison and a **warning after 2 misses in the first 3 rated tests**; `python -m app.speaking.estimate compare`.
  Run for real with DeepSeek (US$0.0125): one invented test gave stable ranges (fc 6-7, 5.5-6.5, 6-7; lr and gra 5-6). **Nothing says it is right until a rater marks a test.**
  Opening it to anyone else is the owner's decision after the comparison. **The notice's wording is a draft** (`messages/vi.ts`, `speakingEstimate`): set it before relying on it.
- **SPK-001 findings** (docs only, 28-29 Nov; `research/experiments/SPK-001.yaml`, `step-5.6.md` fix note): the ready-made comparison model `saugataroy/ielts-speaking-scorer` is trained on YouTube
  mock tests with title bands and weak teacher labels (MAE 0.87 band on 43 recordings, bias +0.41, data permissions unresolved), so it is compared as it is and never fine-tuned; on the owner's
  8 GB laptop it would run on the host outside Docker's 4 GB VM (not measured). The two Speak & Improve papers were read in full: **the corpus has no speaker id or first language**, a speaker may be
  in both train and test, only about 5% is C1, the tasks are Linguaskill-style with short answers, scores are single annotators' marks per part (2 to 5.5), every one of the 315 h has a score
  (Dev 35 h, Eval 35 h, Train 244 h), and a published baseline (Whisper small + BERT) reaches Pearson 0.746 on Dev. **The bar was reworded** (owner's decision, `SPEC.md` first): "QWK >= 0.75 on the
  corpus's eval split, the speaker overlap stated, and the owner's rated mocks as the only truly held-out check". Nothing runs until the owner signs the licence; the corpus adapter (T3) waits on its
  folder layout. A draft email with the three licence questions is in `dolater.md`.
- **Environment:** `arxiv.org` was added to the NodeTrail environment's allowed hosts (29 Nov, owner approved).
- **Sandbox note:** the Docker daemon in the cloud sandbox stops often; if it will not start, kill `containerd` and `dockerd`, start `containerd` by hand, then `dockerd --containerd=/run/containerd/containerd.sock`,
  and recreate the database with `docker compose up -d --wait db` (a broken container layer cannot be restarted). The Speaking browser specs that need the real stack fail under `next dev`; run them against `pnpm build` and `next start`.

## Merged in #174 (5.9 and 5.10)
- **Speaking 5.10, a rater marks a kept test** (`specs/speaking/step-5.10.md`, no migration): `make-batch --content speaking_test --learner ID`
  sends the owner's kept, finished examiner tests to a chosen `ielts_rater`; through `/kiem-duyet` the rater hears each answer, sees the questions and the
  machine transcript (no numbers, hints or AI points), marks the four criteria as whole bands 0-9, may add an overall band, a comment and comments on
  selected passages (quotes checked as exact substrings), stored as a Gold label. The owner reads it on the result page ("Nhận xét của giám khảo") and
  enters it with `python -m app.progress.cli from-rater --learner ID --sitting ID` (needs an overall band; refuses a second entry). Nothing is computed
  from the bands. Run for real through the API and the web proxy with synthetic speech and a made-up rater; **no real rater has used it**, and the
  Playwright specs mock the portal calls.
- **Speaking 5.9, báo lỗi, fillers, the lit word** (`specs/speaking/step-5.9.md`, migration `0054`): a one-click "báo lỗi" on every hint, AI point and transcript
  (the transcript with what was really said), `python -m app.speaking.reports summary --learner ID` (reports over hints shown: a lower bound on false alarms;
  the recogniser's word error rate from the typed corrections; the owner's judgement is Bronze), fillers marked in the sentence, and the word being
  spoken lit while the audio plays. Found on the real stack: the proxy refused DELETE of a report until its path was allowed (`lessons.md`).
- **Not done:** a second rater is needed before "how much do raters agree" can be said. (`TESTERS_MAY_RECORD=` was added to `.env.example` in `docs/close-gap-g4-g8`.)

## Merged in #173 (5.7 and 5.8)
- **Speaking 5.8** (`specs/speaking/step-5.8.md`, no migration): a finished test shows the four IELTS criteria as plain numbers (no band, no bars): fluency,
  vocabulary and grammar in their own units, pronunciation "not measured on free speech", each with "Xem ví dụ" and a button practising the weakest
  answer; the last tests side by side and the rater's own criterion bands (`GET /speaking/trend`, via `app/progress`). Run for real on synthetic answers.
- **Speaking 5.7** (`specs/speaking/step-5.7.md`, no migration): under each answer the transcript is a sentence with the hints in it (struck and
  replaced; endings underlined only; repeats muted; the AI's "có thể nói" too once asked), a **pause strip** drawn from the stored speech
  stretches and pauses (`measures.timeline`, `pause_marks`; click to hear), and "Luyện lại câu này" on a finished test (starts guided practice on
  that question). Answers measured before this show no strip. Run for real on a synthetic clip; not yet looked at on a real answer.

## Earlier, merged in #172 (5.6 first half)
- **Speaking 5.6, SPK-001 feature extraction** (`specs/speaking/step-5.6.md`, no migration): `python -m app.speaking.spk001 check|extract
  MANIFEST` turns any manifest of recordings into one row of the app's own measures each (`data/private/spk-001/features.jsonl`).
  It refuses a speaker in two splits and refuses `corpus` rows until the owner's `data/private/spk-001/LICENCE.txt` exists. **No
  corpus touched, no adapter written** (the corpus layout is unread, the licence unsigned); model, evaluation and report are the
  owner's; the level appears on no page before the bar. Run for real on four synthetic clips.

## In progress
**SPK-001 extraction (owner's laptop, owner-run):** dev and eval audio are installed on D: (junctions at `data/private/spk-001/sandi-corpus-2025` and `.../wav`); 312 of 8,825 recordings are extracted (`features.jsonl`, `--no-language`). Measured at 8 recogniser threads: 62.1 min of audio in 41.1 min (0.66 per minute of audio), so about 2 days for dev plus eval and about 7 for train. Start or resume with `cd apps\api; uv run python -m app.speaking.spk001 run ..\..\data\private\spk-001\sandi-corpus-2025\sandi-corpus-2025 --asr-url http://localhost:8050 --no-language --hours 8` (needs the `asr` container up with `ASR_THREADS=8` in the owner's private override and a pulled `main` with the `run` PR merged). The owner said on 30 Nov that this was heavier than expected: it is optional research, the exam comes first, and pausing it costs nothing. T4 (the model, evaluation and report) is the owner's. A GPU notebook for train was discussed (needs the licence clause on notebooks confirmed, `ASR_DEVICE` and `ASR_COMPUTE` settings and a check that GPU features match the laptop's); nothing built.

Writing 2.12 part 2 is merged (#168: five band methods compared, the per-criterion descriptor model, `scorer.yaml` `method` and `descriptors`, the served band); it was run end to end on
synthetic essays only, and the measurement waits on the owner's examiner-banded essays (`dolater.md`, Phase 2, has the commands).

## Open from the code review (28 Nov, none urgent)
- Writing stage timings are recorded (`_timings` in each new essay's result; the query is in `specs/writing/step-2.1.md`). Read them on
  ~10 real essays, then decide `POLL_LIMIT` (`essay-view.tsx`, 60 × 2 s, unchanged) and whether the model calls should run in parallel.
- An essay that crashes the worker process itself would be requeued at the next start and crash it again.
- Still not promoted: asking the model to quote the sentence that answers each question part, so `part_missing` can be
  checked and measured with `export_review` before it is an issue again.

## Next (build)
0. **Owner:** find a trained rater, even one who marks a few recordings asynchronously (`dolater.md`, Speaking 5.10): until then the rater page is untried by a person and the 5.11 range has nothing to be measured against. Take a full three-part test (at least 2 minutes of speech, "giữ bản ghi" ticked) and press "Ước lượng band (thử nghiệm)". Then read and sign the Speak & Improve licence (email draft in `dolater.md`); after that the agent writes the corpus adapter (needs its folder layout) and the owner times `extract` on Dev plus Eval (70 h; the owner's 8 GB laptop, host outside Docker).
1. The owner edits the five draft tests (`data/speaking/tests/`) and takes two full tests on `/noi/thi`; rated mocks are
   recorded with `--criteria`; about 20 typed references give 5.1's word error rate (`dolater.md`).
2. **Next CP4b build is step 3**, question-type summaries and the Hôm nay Reading link, when the owner asks for it. 5.3b waits on the owner's notice wording and feedback on 20 points. 5.5 waits on the privacy review. See `dolater.md` for guided practice, hint and pause checks.

## Next
1. **Owner first: try 4.3d on a real test** (`dolater.md`, section 1, ~40 min): one Cambridge Reading passage under exam
   conditions, pasted with its key and answers. Report how many questions were read wrongly, any wrong trap or explanation,
   and whether the three build choices in `specs/listening-reading/step-4.3d.md` ("Part 1 built") suit you. This is the only
   measure of the real model's parse accuracy.
2. **Owner:** confirm the build choices of 4.3d part 2 (`step-4.3d.md`: the first-paste row rule, kept words as saved phrases,
   which words are offered) after a real test or two.
   Spec-sized PR. Better after step 1, so part 2 builds on choices the owner has confirmed.
3. Then, in `PLAN.md` order: CP4b step 3, CP4c exam details, CP2b planted test, the CP6 report, phase 5
   Speaking. The owner may reorder.

## Waiting on the owner (not on a build)
- **The baseline test on four skills**: the most time-critical item; every week before it is invisible to the progress study.
- ~20 web essays for the Writing feedback stability run (`specs/writing/step-2.11.md`, 2.11a; the 60% bar stays
  "proposed" until the owner has seen the result).
- A teacher (reviewer brief: `specs/validation/reviewer-brief.vi.md`); every phase gate waits on Gold labels.
- Decisions: the wording of the 5.3b and 5.11 notices (drafts now) and the SPK-001 corpus licence (read, sign, answer its three questions); whether the machine voice is good enough for whole-passage Listening;
  licences (L2-ARCTIC, Simple English Wikipedia). Full list: `dolater.md`.

## Running on its own
Nothing. The daily Reading blind-check task was turned off on 28 Nov (the bank is checked, `step-4.2e.md` T5).

## Known issues and risks right now
- The free checker fails often (15 of 59 calls on 24 Nov). One headings question stays unchecked: it never answered in 3 runs.
- 4.3d explanations have no blind check yet (Gemini, after a planted test); keep the "chưa kiểm chứng" label.
- No phase gate is measured yet; all content is still draft until a teacher reviews it.

## Already decided, do not reopen
Speaking: no overall band, no Pronunciation band and no single point from an LLM, and no Speaking band as evidence; the only model range is the labelled trial range of 5.11 for three criteria, owner only (changed 28 Nov from "never a band from an LLM"); a CEFR level only after SPK-001's bar; target 7.0 overall; everything outside the English app is frozen (`AGENTS.md`, "English
only"); Cambridge material never enters the shared bank.
SPK-001's bar is on the corpus's eval split with the speaker overlap stated, and the owner's rated mocks are the only held-out check (reworded 29 Nov, the corpus has no speaker ids).
