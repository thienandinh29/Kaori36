# SPEC — NodeTrail (what the product does, and the rules it keeps)

This is the product contract. It says **what** NodeTrail does for a learner and **which rules the code enforces**, so a change
that breaks one of them is a bug or needs the owner's decision. How we work: `AGENTS.md`. Where we are and what comes next:
`PLAN.md`. Each feature's detail: `specs/<feature>/`. Status words here: **built** (in the app, tested, in CI), **partly
built**, **specified** (a spec, no code), **planned**. Last checked against the code: 29 Nov 2026 (the route count, feature 10 status and this date; the remaining feature rows were last read in full on 20 Nov).

## Positioning and users
*An English learning app for Vietnamese learners: knows where you are, and leads you onward.* The four IELTS skills, A1 to C1.
- **First learner:** the owner (IELTS in summer 2027, target 7.0 overall). Then friends and family, free.
- **Later:** Vietnamese self-learners and university students; teachers and centres (a class view) after that.

## Problem
Median online-course completion is about 12.6% (Jordan, 2015). Self-learners don't know where to start, forget what they
learned, and get feedback that is either a single band score or a chatbot's opinion, with no idea what to practise next.
Vietnamese learners share specific weak points (final consonants, /θ ð/, articles, plural and third-person -s, tense choice)
that generic courses do not target.

## Core loop
Level test → grammar roadmap of CEFR milestones → **assess → learn → practise → adjust → review**, across vocabulary,
grammar, writing, pronunciation, reading, listening and speaking. Every skill feeds one mastery model, shown on two maps, and
one engine chooses each day's work.

## Features
| # | Feature | What the learner does (web page) | Status |
|---|---|---|---|
| 1 | **Hôm nay and the two maps** | 3–5 activities a day, each with "Vì sao?", fixed for the day with what was practised today marked, a rough time each, and this week's days with study as a calendar (`/`); the CEFR foundation map and the IELTS competency map as a graph with the weakest link marked (`/ban-do`) | built (M1–M4). Writing, Reading and Listening feed competencies; the links between maps are Bronze ("đề xuất") until a teacher checks a sample |
| 2 | **Level test and grammar roadmap** | Level test (`/kiem-tra`); milestones with hidden nodes (`/lo-trinh`); a failed milestone test opens its nodes and remediates the weakest prerequisite; practice per node (`/on-tap/...`); delayed re-checks of "known" nodes on the home page | built: 10 milestones, 19 hidden nodes, 76 draft items (owner-only until reviewed). A longer path (28 milestones, 51 nodes) is proposed, not live |
| 3 | **Vocabulary** | FSRS review cards with meaning, gap-fill, collocation, word form and recall items (`/tu-vung`); hear the word; say the word and see each sound; look a word up in the list by English or Vietnamese (`/tu-dien`) | built: 3,663 words (NGSL/NAWL + 130 authored), draft until a teacher checks a sample |
| 4 | **Grammar lessons** | A lesson before practice: English voice, English and Vietnamese subtitles by level, a board, checkpoints (`/hoc/{node}`) | partly built: the player and one sample lesson; lessons from licence-checked textbooks are specified |
| 5 | **Writing (Task 2 and Task 1)** | Write in the browser (`/viet`); the result (`/bai-viet/{id}`): "Sửa trước" (at most 5 things), grammar errors (LanguageTool, ERRANT, mapped to nodes), feedback on the four criteria with quoted evidence, hint-first self-correction, a paragraph rewrite, saved phrases as cards, repeated errors across essays; Task 1 facts checked against the chart's data; your own Task 2 question, and a timed 40-minute exam; Task 2 structure checks (every part of the question answered, a clear and consistent position, a hint on undeveloped paragraphs) | built (2.1–2.10, 2.11b). No band is shown yet: the band model is not calibrated on examiner-banded essays |
| 6 | **Pronunciation** | Read authored sentences aloud (`/phat-am`): a recording-quality check, then the target sounds Vietnamese speakers often miss are scored; sounds to focus on | built, owner only. Raw scores and "chưa chắc" only: nothing is marked wrong until false alarms are measured on Gold labels |
| 7 | **Reading** | Practice by question type with the deciding sentence highlighted (`/doc/{slug}`); timed 20-minute tests (`/doc/{slug}/thi`); a test taken elsewhere, pasted, marked from its official key with each wrong answer explained, a summary by question type and pacing, and the passage's words kept as cards (`/doc/bai-cua-ban`) | built. Bank: 30 OpenStax texts; questions are generated, checked blind and reviewed; only Silver questions are served (2 approved so far). Pasted tests: owner only, explanations "chưa kiểm chứng", private to the learner |
| 8 | **Listening** | Dictation and gap-fill from bank sentences (`/nghe/{slug}`); a whole passage by ear, then its questions (`/nghe/bai/{slug}`); shadowing of bank sentences or a YouTube video (`/noi-duoi`) | built; needs the server voice (compose profile `speech`). Machine voice, not exam audio |
| 9 | **Speaking (Part 1–3)** | Guided practice and a strict mock: transcript, fluency measures, grammar and vocabulary from the Writing pipeline, read-aloud pronunciation drills, and an owner-only trial for replaying uncertain passages from a finished mock | partly built: the examiner test (`/noi/thi`, step 5.4a: a voice examiner reads authored Part 1–3 questions with the real timing, answers recorded and replayed, owner only, no score) and its transcripts (step 5.1: Whisper small.en on our own machine, labelled "Máy chép lại, có thể sai") with fluency numbers under each (step 5.2: speech rate, pauses between and inside clauses, fillers, the longest run; counts only, no verdict); and grammar hints, endings apart and vocabulary numbers, from tools on our own machines (step 5.3a: hints only, never mastery); the model's written feedback on an answer's transcript (step 5.3b: a button after a notice, a few points each with words quoted from the transcript, owner only, labelled "gợi ý từ AI", never a score or evidence; the notice wording is a draft the owner must set). Guided practice (`/noi/luyen`, step 5.4b): idea building for Part 2 and 3 before speaking (a shape, three opening questions, topic words; never a script), then the same question again up to three times with 100%, 75% and 50% of the time, the numbers of each try side by side; only the first try counts as evidence of fluency. The result of a finished test also shows the four IELTS criteria as plain numbers in their own units with examples and a button to practise the weakest answer, the last tests side by side and the rater's own criterion bands (step 5.8: no band, no bars). It shows each answer as your own sentence with the hints in place (step 5.7: struck and replaced, an ending underlined only, a repeat muted), a strip of where you spoke and paused, and a button to practise that question again. A kept test can be sent to a chosen rater through the reviewer portal (step 5.10: the rater hears the answers, marks the four criteria as whole bands and comments on passages; the owner reads their own marks and may enter them in the progress study; NodeTrail computes nothing from them). Every hint, AI point and transcript has a "báo lỗi" button (step 5.9). A trial range for three criteria from an LLM, owner only (step 5.11, changed 28 Nov); no Speaking band otherwise from a model's opinion; a CEFR level with its IELTS range only after research track SPK-001 passes its bar |
| 10 | **Explanations of wrong answers** | Why the key is right and what trap each wrong option set, after answering | built for pasted tests (`step-4.3d.md`) and for eligible bank explanations after answering (`step-4.3f.md`, `step-4.3g.md`); per-type summaries and the Hôm nay link remain in CP4b step 3 |
| 11 | **Reviewer portal** | Teachers and raters label content through a private link, blind (`/kiem-duyet`); the owner's review queue for Reading (`/duyet-doc`) | built (V1–V3, V5) |
| 12 | **Progress study** | An independent test every 4 weeks, recorded by CLI, compared with NodeTrail's own estimates | built (V4); waits on the owner's baseline test |

Owner-only today: draft grammar items and lessons, model feedback on writing, recording, the review pages. There is no login:
the learner id is in the browser, and "owner" means the ids in `DRAFT_ITEM_LEARNERS`.

## Engine (deterministic, tested)
- **Mastery:** Bayesian Knowledge Tracing per learner × node (grammar nodes, pronunciation sound groups, IELTS competencies,
  vocabulary bands). Parameters are book defaults until fitted (`engine/bkt_fit.py`, KT-001).
- **Spaced repetition:** FSRS for vocabulary and saved phrases.
- **Placement and remediation:** rules over the milestone graph (pass → nodes assumed known; fail → open nodes, test 1–2 items
  each, remediate the weakest prerequisite).
- **Recommendation ("Hôm nay"):** due reviews first (capped at about a third), a diagnostic for an unmeasured competency, the
  largest gap traced to its weakest foundation, balance rules. A simulation gate in CI.
- **Graders:** answer keys; typed answers exact after normalisation; LanguageTool and ERRANT; a pinned band model shown only
  as a calibrated range; phone recognition and GOP. Elo item difficulty is parked until there is enough answer data.

### Decision audit trail
Every engine decision returns a `DecisionTrace` next to its result, stored per learner and shown in Vietnamese as "Vì sao?":
- `kind`: `bkt_update` | `placement_step` | `root_cause` | `next_item` | `review` (and the recommendation engine's own);
- `concept_slug`, `at`; `prior` P(L_{t-1}); `evidence` (item, correct or wrong, misconception, slip and guess used);
  `posterior` P(L_t) after the evidence and the learning transition;
- `rule`: which rule fired and which branch was chosen; `alternatives`: the other candidates and why they lost.
Traces are pure data (no database inside the engine). `bkt.update` and `srs.review` stay as they are; traced wrappers add
the trace.

## Contract: rules the code enforces
**Architecture**
- **The LLM is not the decision maker.** The engine decides what to learn next and the graders score; models only explain
  and generate, always citing their source text. A model's opinion is never a grade, with one labelled exception: the trial
  Speaking range of step 5.11 (below), which is never evidence.
- **Every model call goes through `apps/api/app/llm/gateway.py`** with `routing.yaml` (task × tier → ordered models); no
  feature calls a model SDK or API directly.
- **No long work inside a request:** the Postgres `topic_jobs` queue and a separate worker.
- **The Socratic tutor never hands over the answer;** hints come first. Sena praises real mastery only, never speed or streaks.
- Engine decisions are pure functions in `apps/api/app/engine/`, unit-tested, each returning a `DecisionTrace`.

**Content and verification**
- **Verification gate.** A generator writes each item citing its source text; a model of a **different family** answers it
  blind from that text only (no key, no other context); a mismatch or "cannot tell" sends it to review. Routing today:
  DeepSeek generates; a free Ernie model checks Reading questions and lesson checkpoints (dots as backup); Gemini verifies
  other generated content. The gateway refuses a checker of the generator's family.
- **A Reading question is served only when** it is approved, its `item_ok` labels are Silver or Gold and "right", its passage
  is unchanged (NFC SHA-256), and its code checks pass. Options and headings are shown in a fixed shuffled order on every
  surface; answers are stored in the original order.
- **Listening keys are right by construction:** dictation and gap-fill come from the text's own sentences that the voice reads
  exactly; whole-passage questions are the passage's served Reading questions (headings left out). The text of a sentence or
  passage never reaches the browser before the learner answers.
- **Draft content** (not yet reviewed) is shown only to the owner and labelled "Bản nháp". The owner's review decisions are
  Bronze and never overwritten by an import.

**Evidence and mastery**
- One BKT observation per answer; a blank, or a pasted Reading answer the learner marks "không kịp" (ran out of time), gives
  no evidence; a Reading question moves one competency, whatever its skill tags; aided answers (after a hint) count less than unaided ones;
  delayed re-checks and said-word scores never change mastery.
- Writing evidence moves a node only through the error map (`data/writing/error-map.yaml`); unmapped errors are shown but
  move nothing. AI corrections are labelled "gợi ý từ AI" and are never evidence.
- Pronunciation evidence has three outcomes: wrong (below the mark threshold, a competitor heard), right (above the accept
  threshold), inconclusive (moves nothing, shown "chưa chắc"). Marks per sound group exist only after thresholds are applied
  from Gold labels on at least 50 recordings.

**Scores shown to learners**
- A band is always a range, only from a model calibrated on examiner-banded essays, never from an LLM. No band for Task 1,
  and none for a Task 2 essay that is more than 15% repeated or memorised text. Feedback quotes must be exact substrings of
  the learner's text.
- Speaking (owner's decisions, 27 and 28 Nov 2026): no overall band, no Pronunciation band, no single-point band, and no
  Speaking band as evidence or in the progress study, from any model. **Trial range (28 Nov, owner's decision, step 5.11):** for
  a finished full test the owner may ask an LLM for a range of 0.5 to 1 band for Fluency and Coherence, Lexical Resource and
  Grammatical Range and Accuracy, read from the transcript, the official band descriptors and the software's counts, with
  quotes checked by code; labelled "thử nghiệm", owner only, shown with the rater's marks and the measured comparison when a
  rater has marked the test, and with a warning once it has missed the rater on 2 of the first 3 rated tests. Opening it to
  anyone else needs the owner's decision after that comparison. A full mock test may also show a CEFR level with the IELTS
  range IELTS publishes for it, labelled "ước tính", only from a model trained on human-rated speech (Speak & Improve Corpus
  2025, research track SPK-001) that reaches QWK ≥ 0.75 on the corpus's evaluation split (the corpus has no speaker ids, so
  overlap with the training speakers is stated in the report, not excluded), and only while it agrees with the owner's rated mocks,
  which are the only truly held-out check (`specs/speaking/spec.md`, "The band"). Until then, no level.
- Speaking pronunciation replay trial (owner approved 2 Dec 2026, step 5.12): after a finished mock, the owner can replay
  passages where the local recogniser was uncertain about a transcribed word. The tab describes recogniser uncertainty
  and possible recording noise. The trial produces no phone marks, band or mastery evidence and uses the existing audio retention.
- Speaking original-audio pronunciation trial (owner explicitly approved 4 Dec 2026, step 5.14): after a finished mock,
  the owner can confirm each answer's transcript and request an experimental average of raw sound closeness across its
  aligned audio. Show recording, word and phone coverage. Unconfirmed or unalignable audio stays unscored. This exception
  gives no IELTS pronunciation band, accent grade, per-sound verdict, or mastery evidence. Audio stays local and follows
  existing retention and deletion.
- Progress is measured by independent tests (`progress_tests`, touched only by `app/progress/`), never by NodeTrail's own
  estimates.

**Limits and cost**
- Daily limits per plan (`apps/api/app/plans.yaml`: free 3 essays and 6 model calls, pro 15 and 40, owner 100 and 300) and a
  service-wide daily cost cap (`LLM_DAILY_COST_CAP_USD`), checked before every model call; every call logged in `llm_calls`.
- Offline batches (question generation, blind checks, imports) run with an explicit cost cap per run.
- Speaking testers: 3 mock tests and 20 practice tries a Vietnam day (`app/speaking/limits.yaml`, assumptions); the owner is
  unlimited.

**Privacy**
- A voice is personal data. Consent (`voice-v1`) before recording; owner only until a privacy review; recordings deleted
  after 24 hours unless kept; said words keep per-sound scores only, one attempt per recording. Only the owner's kept
  recordings may be played to a reviewer the owner chose, through the portal, after an explicit command. Invited Speaking
  testers (step 5.5: a one-time invite link, a 30-day session) cannot record until the owner sets `TESTERS_MAY_RECORD`
  after that review; their report holds their own numbers only if they accepted the optional research notice.
- Writing sent to a model provider needs the consent notice; so does a Speaking transcript (step 5.3b: sent only when the learner presses the button after the notice, with the question, never audio or a name). Private evaluation data (copyrighted essays, recordings,
  labels) stays in git-ignored `data/private/`; only metrics are committed.

### Who decides what is true
**The developer is not the ground truth** (`specs/validation/spec.md`). Gold (an expert or an expert-labelled dataset) for
gates; Silver (two independent checks agree) for learner-facing content; Bronze (one source) for development only. The owner
is learner, developer and tester, not the judge of correct English. Every label records its tier in `labels`.

**Sources:** the licence of every source is read from its own page and recorded; never NoDerivatives; NonCommercial and
ShareAlike flagged; no real exam passages or past papers.

## Interfaces
- **Web** (`apps/web`, Next.js, Vietnamese UI): `/`, `/ban-do`, `/kiem-tra`, `/lo-trinh`, `/on-tap/{kind}/{slug}`, `/hoc/{slug}`,
  `/tu-vung`, `/tu-dien`, `/viet`, `/viet/{prompt}`, `/bai-viet/{id}`, `/phat-am`, `/doc`, `/doc/{slug}`, `/doc/{slug}/thi`, `/nghe`,
  `/nghe/{slug}`, `/nghe/bai/{slug}`, `/noi-duoi`, `/noi/thi`, `/noi/thi/{id}`, `/noi/luyen`, `/noi/luyen/{id}`, `/vao/{token}` (a tester's invite), `/duyet-doc` (owner), `/kiem-duyet` (reviewers), `/gioi-thieu`; the contest's
  topic research at `/kham-pha`. The browser calls the API only through the server proxy `app/api/backend/[...path]`, which
  adds the API key and forwards an allow-listed set of query parameters.
- **API** (`apps/api`, FastAPI, every route except `/health` behind `X-API-Key`), by group: `/today`, `/today/week`, `/maps`; `/level-tests`, `/roadmap`,
  `/milestones`, `/nodes`, `/grammar-runs`, `/rechecks`; `/vocab/*` (session, answers, say, search), `/phrases`; `/lessons`;
  `/writing/prompts` (and `/check`), `/writing/tests`, `/essays` (corrections, rewrites, patterns); `/recordings`, `/pronunciation/prompts`; `/reading/*`
  (texts, items, tests, review); `/listening/*` (texts, items, passages); `/shadowing/texts`; `/speaking/*` (the examiner test and guided practice: tests, practice, answers, audio, microphone check); `/speech`; `/speaking/answers/{id}/feedback`; `/testers/*` (redeem an invite, who am I, the research notice); `/review/*` (reviewer
  token in `X-Reviewer-Token`); `/learners` creates a learner id. Contest-era groups (`/topics`, `/graph`, `/tutor`,
  `/placement`, `/next-item`, `/reviews/due`, `/exam-plan`, `/ask`, `/uploads`, `/code`) remain for other subjects; 103 paths in
  all on 29 Nov 2026.
- **Services** (`docker-compose.yml`): db, migrate, api, worker, sandbox, runner, web; opt-in profiles `writing`
  (LanguageTool), `scoring` (band model), `speech` (Piper voice), `pronunciation` (phone recogniser), `asr` (speech recognition for Speaking), `tei` (embeddings).

## Non-functional
- Vietnamese-first UI and explanations; the English being learned is shown and heard in English. UTF-8, NFC.
- Every explanation traceable to a source chunk; every source's licence recorded; no NoDerivatives sources.
- Runs on the owner's laptop (8 GB, a 4 GB Docker VM): heavy services are opt-in profiles, one at a time; heavy batch work
  (embedding, fine-tuning) runs on free GPU notebooks.
- Learner data private by default.

## Other subjects: frozen
NodeTrail began as a tutor for any subject: Deep Research on open textbooks, courses for Python and statistics, uploads. That
engine is still in the code and still passes CI, but it is **frozen** (owner's decision, 21 Nov 2026): no feature, fix beyond
keeping CI green, or plan touches it before the owner's exam. The exact frozen paths are in `AGENTS.md` ("English only"). Its
contest routes (listed under Interfaces) are not part of the English product. Uploads sent to model providers were allowed for the 2026 contest demo only and are not
offered to real learners without a privacy review. History: `docs/archive/contest-2026/`.

## Non-goals (for now)
- Gamified streaks or speed rewards. A calendar of this week's days with study is not a streak (owner's request, 27 Nov
  2026): it never counts days in a row, nothing is lost by missing a day, and Sena never praises it.
- Content without a trusted, licence-checked source.
- A band from a model alone shown as a fact, as a point, as an overall band or as evidence (the labelled trial range of step 5.11 is the only exception).
- Real exam passages or past papers (copyrighted).
- A native-like or accent score and free-speech pronunciation marks outside the owner-only raw-average trial.
- A mobile app (the web app works on a phone), payment, login (until testers need it).
