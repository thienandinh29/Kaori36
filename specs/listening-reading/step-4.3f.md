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
- **Gateway only:** tasks `reading_explain` (DeepSeek) and `reading_check` (the approved free-checker route, another family; a separate `reading_explain_check` task was tried and removed); every call in `llm_calls`; the run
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
- [x] Part 2 (29 Nov): the planted-test tooling, run for real; **the bar was not met** (see "Part 2: result")
- [x] Part 3 (29–30 Nov): blind trap pick + fresh planted set (seed 2); **bar met** (40/40 answered, see "Part 3: result")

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

## Part 2: the planted test (the gate before any learner page)
Owner's go-ahead: 29 Nov 2026 ("start part 2 with the 0.30 cap"). Model calls capped at US$0.30 in all (generation only; the checker is free).

**The question it answers:** does the checker (Ernie through `reading_check`) mark an explanation's claim *not supported* when it is wrong? Bar from `spec.md`:
**at least 18 of 20 planted faults caught, at most 2 of 20 false alarms**, with exact 95% intervals. Below the bar, nothing is shown and this comes back to the
owner with options (an English claim checked instead, or the dots model).

**The set** (`evals/verifier/planted-reading-explanations.yaml`, built by `python -m app.reading.explain_planted build --seed 1`): 40 cases from real explanations
that passed the code checks and have **not** been read by the checker (so a good case is not one it already approved). 20 are left as written ("good"); 20 others
get **one fault made by code**, in one known claim, so the truth is known by construction:
- `other_text`: the claim's Vietnamese text is replaced by another question's, from another passage (it no longer says anything true about this passage);
- `other_paragraph`: the key's quotes are replaced by a sentence from another paragraph of the same passage (the quote is real but about something else);
- `wrong_trap`: a wrong option's trap is swapped for one that contradicts it (`opposite` and `not_stated` for each other, `outside_knowledge` and
  `partly_true` to one of those), its text unchanged;
- `key_for_wrong` (multiple choice only): the key's claim names a wrong option as the right answer.
The kinds are spread as evenly as the questions allow. A good case is "good" only in that nothing was planted: an alarm on one may be a real fault of the
generator, so the false-alarm rate is an upper bound, and each alarm is listed for a look.

**Scoring** (`python -m app.reading.explain_planted run`): a planted fault is **caught** only when its own claim is marked not supported (an alarm on
another claim is not a catch); a good case is a **false alarm** when any claim is marked not supported; a reply that does not mark every claim is
**unusable** and the case is asked again on the next run (the free checker allows about 50 requests a day). The report
(`evals/baselines/reading-explain-planted.json`) holds the counts with exact intervals, catches by fault kind, the misses and alarms, the model and the date, and
whether the bar is met (only once all 40 have a usable reply).

**Not claimed:** that faults made by code are like the faults a model makes (they are easier to spot, so passing is necessary, not sufficient); anything about
whether an explanation is right beyond what the passage supports. The owner may skim the 20 planted faults (each has a one-line description) to see that each is a
fault: Bronze, a sanity check, not the truth (the construction is).

### Part 2: result (29 Nov 2026)
Built: `app/reading/explain_planted.py` (`build`, `run`; faults by code, scoring, resumable, a report), 8 tests in `tests/reading/test_explain_planted.py`, the committed set
`evals/verifier/planted-reading-explanations.yaml` (40 cases: 20 unplanted, 5 planted faults of each of the four kinds) and the report
`evals/baselines/reading-explain-planted.json`. To get 40 explanations 45 more were written (US$0.1347 of the US$0.30 cap; 6 of the 45 dropped by code checks, so 5 more were written;
the checker is free).

**The bar was not met:** the checker (Ernie through `reading_check`) caught **15 of 20** planted faults (75%, exact 95%: 51% to 91%; the bar is 18) with **1 of 20** false alarms
(5%, 0% to 25%; the bar is at most 2). It caught every fault of three kinds and **none of one**:

| Fault | Planted | Caught |
|---|---|---|
| other passage's text in a claim (`other_text`) | 5 | 5 |
| the key's quote taken from another paragraph (`other_paragraph`) | 5 | 5 |
| the key's claim names a wrong option (`key_for_wrong`) | 5 | 5 |
| a wrong option's trap swapped for one that contradicts it (`wrong_trap`) | 5 | **0** |

**Why:** the checker is asked whether the passage supports what a claim says. A trap name ("Ngược với bài" or "Bài không nói điều này") is a label on a claim whose text is unchanged, so
the claim is still supported and the checker has nothing to flag. It is a question the check never asked, not evidence that Ernie cannot read Vietnamese: the other 15 faults, all in
Vietnamese text, were caught, 15 of 15 (exact 95%: 78% to 100%). The one false alarm is on a completion question whose explanation says "the first sentence of paragraph 4"; that may be a
real fault of the generator, so the false-alarm rate is an upper bound.

**Under the spec this stops here and comes back to the owner.** Nothing is shown to a learner; step 2 does not start. Options (recommendation first):
1. **Ask the checker the trap question blind, and keep a trap only where both agree.** For each wrong option the checker picks, from the closed list and without being shown the generator's
   trap, which trap fits; a disagreement removes the trap name (the explanation's text stays if it is supported), the same agreement rule as the tags. Then measure again on a **fresh set**
   (another seed and explanations not used here: the set above has been seen, so tuning on it would flatter the result). Cost about US$0.15 to write explanations for the fresh set and
   one more day of the free quota.
2. **Do not show trap names for multiple choice and headings,** only the explanation text, which this run supports (15 of 15 caught, 1 false alarm in 20). Code still names the T/F/NG
   and completion traps at answer time. Cheapest, but it drops the "name the trap" part of CP4b for the types where it matters most.
3. **A second checker family (dots) for the trap only.** Two families must agree. More quota and more complexity; worth it only if option 1 fails.
Not an option: lowering the bar, or showing trap names that nobody has checked.

**Not claimed:** that faults made by code resemble a model's own faults (they are easier to spot, so this result is, if anything, optimistic for the 15 caught kinds); that Ernie would pass a
trap test under any other prompt.


## Part 3: the checker picks the trap blind (owner's decision 29 Nov 2026: "go with option 1")
The planted test showed the check never asked about the trap. Now it does, the way tags are checked: **the checker picks the trap blind and a trap name is kept only where both agree.**

**What changes**
- The claims the checker sees **no longer carry the trap name** (they carry the option, the reason and the quotes). For each wrong-option claim the checker also picks, from the closed list
  for that kind with an English one-line meaning each, which trap fits (`traps`: `[{n, trap}]`, `n` the claim's number, never told the generator's trap).
- **Outcome:** the explanation's text stays when the claim is supported, as before. Its trap is **kept** where the checker's pick equals the generator's; otherwise the trap is **removed**
  (`trap` null, the generator's guess kept as `trap_proposed` for audit). Each wrong part records `trap_checked` (true after this check). **A trap name is shown only when `trap` is set and
  `trap_checked` is true**: the 6 explanations of part 1, checked before this change, have their trap names unchecked and so are never shown with one until they are checked again.
- No migration (the marks, `trap_proposed` and `trap_checked` live in the existing JSON columns).

**Measured again on a fresh set** (another seed, explanations neither used in the first set nor read by the checker; the first set has been seen, so tuning on it would flatter the result;
`--exclude` in `build`). The definitions are fixed here, before the run:
- A planted fault is **caught** when its planted claim is marked not supported, **or, for a swapped trap, when the trap name was removed** (the checker's blind pick differs from the swapped trap).
- A **false alarm on support** is an unplanted case with any claim marked not supported (the explanation would be hidden): bar **at most 2 of 20**, with **at least 18 of 20 caught**, as before.
- The **trap keep rate** is reported apart, with its exact interval: of the unplanted wrong-option traps, the share the checker's blind pick agrees with. A disagreement on an unplanted case only removes a
  trap name, it hides nothing, so it is not a false alarm; but if fewer than **half** of the unplanted traps survive (an assumption), trap names are too rare to be worth showing and the owner is asked again.
- Planted trap swaps are caught or missed by chance too when the checker's pick happens to equal the swapped trap, so the catch of that kind is reported on its own.

**Cost:** about 40 new explanations for the fresh set (DeepSeek, cap US$0.15 of the US$0.30 total, US$0.1347 spent in part 2 and US$0.0205 in part 1) and 40 free checker requests (one more day of quota).
**Not claimed:** that the checker's pick is the true trap (two models agreeing is Bronze, like the tags); that a kept trap is right.

### Part 3: built, run half done (29 Nov 2026)
Built: the checker sees claims without trap names and picks a trap per wrong option; a trap is kept only where the pick equals the generator's (`trap_proposed`, `trap_checked`, `shown_trap`);
`explain generate --kinds`, `explain check --redo-traps` (re-checks the 6 explanations of part 1), and `explain_planted build --exclude`, with the planted test's `caught` counting a swapped trap as caught
when the blind pick differs and a trap keep rate with an exact interval (the bar now has three parts). New tests for the pick, the keep rule and the changed bar; no migration.

Fresh set (seed 2, 40 cases, none from the first set: 20 unplanted, 5 each of `other_text`, `other_paragraph`, `key_for_wrong`, `wrong_trap`): 42 new explanations made for it (US$0.152 of the part's US$0.15 estimate;
**US$0.287 of the US$0.30 total is spent, so no more explanations can be made inside the cap**). **The free checker's daily quota ran out after 12 of 40 cases** (98 calls, 86 failed, then 84 of 84 failed on a retry):
so far **caught 5 of 5 (95%: 48% to 100%), false alarms 0 of 7 (0% to 41%), trap keep 3 of 6 (12% to 88%)**. That is 12 cases, which cannot meet or miss a bar: **no verdict yet.** The run resumes where it stopped
(`python -m app.reading.explain_planted run --set evals/verifier/planted-reading-explanations-2.yaml --report evals/baselines/reading-explain-planted-2.json`) on a day with free quota (about 45 requests a day; 28 cases are left,
and a case whose reply is unusable is asked again).

### Part 3: result (30 Nov 2026)
Completed the remaining 28 cases on the fresh set (`evals/verifier/planted-reading-explanations-2.yaml`, committed report `evals/baselines/reading-explain-planted-2.json`; US$0.0000 spent on the free checker, no new explanations generated, total generation spend stays US$0.287 of US$0.30). Small CLI fixes made to run it locally: `settings.export_worker_environment()` in `explain.py` and `explain_planted.py`, POSIX path in `report()["set"]`, and `--delay` to pace requests around Baidu's upstream TPM rate limit.

**The planted-test bar was met (`meets_bar: true`):**
- **Planted faults caught:** **20 of 20 = 100%** (exact 95%: 83% to 100%; bar ≥ 18/20) — **5/5** `other_text`, **5/5** `other_paragraph`, **5/5** `wrong_trap`, **5/5** `key_for_wrong`.
- **False alarms on support:** **1 of 20 = 5%** (exact 95%: 0% to 25%; bar ≤ 2/20) — case `p35` (`os-introduction-sociolo-prejudice-discrimination-and-racism-mcq-1`, wrong-option claim 2 marked unsupported).
- **Trap keep rate (unplanted):** **7 of 12 = 58%** (exact 95%: 28% to 85%; bar ≥ 50%, assumption). Note the wide interval: only 4 unplanted MCQs (12 wrong-option traps) were in the set.

**Operational limits observed:**
- `baidu/ernie-5.5-flash-preview:free` frequently returned HTTP 429 (`tpm_rate_limit_exceeded` on OpenRouter's shared free pool) and occasionally hit the 4,096-token output cap on longer MCQ cases (`p35` succeeded on retry at 4,061 output tokens); pacing with `--delay 12..25` completed all 40 cases at US$0.
- The configured backup `dots-studio/dots-3-note-preview:free` now returns HTTP 404 ("no longer available on OpenRouter") and needs replacing in `routing.yaml` if free checking continues.

**Not claimed:** that code-planted faults match real model errors (passing is necessary, not sufficient); that the true trap keep rate exceeds 50% (95% interval starts at 28%); or that explanations/tags are right without a teacher's Gold sample. This unblocks step 2 (learner-facing explanation pages, owner's go).
