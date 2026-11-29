# Step 4.3f (plan CP4b, part 1 on the bank): explanations, traps and skill tags for the bank's own questions

Spec: `spec.md` ("Why the wrong answer tempted you"), `step-4.3e.md` (skill tags), `step-4.3d.md` (the same idea for a pasted test, built).
Built 29 Nov 2026 (see the end). Owner's go-ahead: 29 Nov 2026 ("start CP4b on the bank's own questions"). This is **PR 1 of the three** in `spec.md`, **cut in two** (proposal below).
No learner sees anything in this step: it only makes, checks and stores explanations offline.

## What it does
For each question of the bank, one DeepSeek call (offline, never in a request) writes:
- **the key's explanation:** `why_vi` (Vietnamese) and the passage quotes it rests on;
- **for each wrong option or paragraph** (multiple choice and headings): a `trap` from CP4b's closed list, `why_vi` and quotes;
- **1 to 3 skill tags** from the six of `step-4.3e.md`, in the same call (no extra call).
T/F/NG and completion get only the key's part: code names their trap later, when a learner answers (step 2).

Code checks every claim; **a model of another family** (free Ernie, `reading_check`'s route) then reads the passage and the explanations as numbered
claims, not told the key, marks each *supported* or *not supported* by the passage alone, and picks the tags it thinks apply from the same closed list
(not shown the proposed ones). A wrong option's unsupported claim drops that one explanation; the key's unsupported claim drops all of them for the
question. A tag is kept only where the generator and the checker both chose it (and only ever shown as "đề xuất": Bronze).

## Which questions (a choice made here, easy to undo)
`spec.md` says "per approved question". Only 2 questions are approved so far; 267 are `verified` (code checks and the blind checker agree) and wait for the
owner's optional review. Generating for `verified` and `approved` ones (`--statuses`, default both) costs under US$1 for the lot and means the
explanations exist **when** a question is approved. **Nothing is shown for a question that is not itself served**, so what learners see does not change.

## Rules
- **Closed lists, in code.** Traps: multiple choice `word_match, partly_true, wrong_part, opposite, not_stated, outside_knowledge, extreme` (the list 4.3d
  uses); headings `detail_not_main, word_match, wrong_part`. Tags: `scan_detail, paraphrase, inference, vocab_context, fng_logic, main_idea`; `fng_logic`
  only on T/F/NG. Anything else is refused.
- **Code checks:** every quote is in the passage (the question evidence's normalisation); the key's quotes overlap or equal the question's evidence (a
  NOT GIVEN key and headings have none: the closest sentence is quoted); wrong parts cover every wrong option or every unkeyed paragraph, each named by its
  exact text (so the shown order does not matter), none for the key; `why_vi` 20 to 400 characters and Vietnamese outside quotes; no mention of a band.
- **Fingerprints:** an explanation stores the passage's and the question's SHA-256; if either changes it is not used.
- **Gateway only:** tasks `reading_explain` (DeepSeek) and `reading_explain_check` (the lesson-check route, another family); every call in `llm_calls`; the run
  stops at `--max-cost`; the checker shares the free 50-a-day limit with the questions' own checks (`--max-checks`), so `check` is a daily batch.
- **Table `reading_explanations` (migration 0056):** one row per question: status `generated` (passed code checks), `dropped` (did not; problems kept),
  `verified` (the checker supports the key's claim; unsupported wrong-option claims removed), `unsupported` (the key's claim is not supported); the
  explanation, the proposed, picked and kept tags, models, times, fingerprints.

## What is measured
Unit tests for every code check (closed lists, quotes, evidence overlap, coverage by option text, length and language, tags), the claims the checker is
given (no key line, numbered), the agreement rule for tags and the outcome rules; tests on a real database for storing, fingerprint invalidation, the
cost cap and the statuses; a run for real with a cost cap on a few `verified` questions (a real DeepSeek call and a real checker call).
**Not measured here:** whether Ernie can judge Vietnamese explanations (the **planted test**, part 2 of this step, is the gate before step 2 shows
anything), whether the explanations are right (a teacher's sample later), whether the tags are right (a teacher's 50 labels, `step-4.3e.md`).

## Proposed cut (the owner decides)
Part 1 (this PR): migration, module, code checks, generation, the blind check, tags. **Part 2 (next PR, before any learner page): the planted-test tooling**
(20 explanations with a fault made by construction, 20 good, exact intervals, bar ≥ 18/20 caught and ≤ 2/20 false alarms) and the report. Then step 2 of
`spec.md` (learner pages and the flag) and step 3 ("Theo dạng câu hỏi", the Hôm nay link). The tag proposal for pasted tests (`step-4.3e.md` build step
1, code only) moves to the PR that shows tags.

## Not claimed
That any explanation is correct or that any tag is right. Free models and checkers drift (`PLAN.md`, Risks).

## Tasks
- [x] T1 Migration 0056, `app/reading/explain.py` (schemas, prompt, code checks, claims, tags), tests
- [x] T2 The generation and check batches (CLI), the gateway task, export and import, tests on a real database
- [x] T3 A real run with a cost cap; docs; all checks
- [ ] Part 2 (next PR, before any learner page): the planted-test tooling and its report

## Built (29 Nov 2026)
- Migration `0056_reading_explanations.sql`; `app/reading/explain.py` (`generate`, `check`, `status`, `export`, `import` commands); gateway task `reading_explain`
  in `routing.yaml`; 28 tests in `tests/reading/test_explain.py` (every code check, the claims the checker sees, the outcome rules, the batches and fingerprints on a real
  database, export and import, the routing); committed files `data/english/reading-explanations/<slug>.yaml` (6 explanations from the real run).
- **Choices made in building:** the checker uses the existing `reading_check` task (the gateway allows free models for `lesson_check` and `reading_check` only: an owner's
  rule, so a new checker task would have been refused), so its calls are not separate in `llm_calls`; wrong parts are named by the option's exact text (the shown order does not
  matter), headings explain the unused headings only (a swap of two used headings is code's `wrong_part` at answer time), and explanations travel as committed files like the
  questions (the sandbox database is thrown away). `--retry-dropped` asks again where code dropped an explanation (after a prompt change); `--limit` caps a run.
- **Run for real** (DeepSeek through the gateway and the free Ernie checker; cap US$0.05, US$0.0205 spent): 6 questions (one of each kind), 5 passed the code checks at the first
  call and 1 headings question was dropped (the model had also explained headings that are keys); the prompt was tightened and that one passed. Ernie marked every claim
  of all 6 supported. **That says nothing about its catch rate: that is the planted test (part 2).** Tags: generator and checker agreed on at least one for each, and the
  kept tags are the intersection (for example the checker added `fng_logic` to a multiple-choice question: not kept). Cost per question about US$0.003, so the whole
  bank (267 `verified`, 2 `approved`) is about US$0.8 to write and about six daily batches of 45 to check (the free limit is 50 a day, shared with the questions' own checks).
- **Seen, not fixed:** a headings explanation of the older prompt says "Bạn chọn tiêu đề…" (it presumes the learner's choice); the prompt now forbids it, the committed
  sample still has it. The explanations are drafts: nothing shows them to a learner.
- **Not run:** the whole bank (the owner's call: `python -m app.reading.explain generate` and a daily `check`).
