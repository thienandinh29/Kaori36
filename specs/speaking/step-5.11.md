# Step 5.11: a trial band range from an LLM, measured against the rater (owner is the tester)

Spec: `spec.md` ("The band"); steps 5.3b, 5.8, 5.10. Built 28 Nov 2026 (see the end). Owner's decision: 28 Nov 2026 ("ok đổi quy tắc, tôi muốn ước lượng thử, tôi là người test"), after the agent recommended a
report with no number first and a range only after a comparison with a rater. The owner chose the range now, as the tester. The rule is changed in `SPEC.md` ("Scores shown to learners").

## What the owner does
1. On a **finished full test** (`/noi/thi/{id}`) presses "Ước lượng band (thử nghiệm)" and ticks a **notice** (a draft wording, like 5.3b's): the transcripts, the questions and the
   software's counts are sent to a model provider, never the audio or a name.
2. The worker asks the model **once per run** (up to 3 runs per test, to see how much the number moves) and shows, for **Fluency and Coherence, Lexical Resource and Grammatical Range
   and Accuracy**, a **range of 0.5 to 1 band** (for example 6.0-7.0), a short reason in Vietnamese, and the quotes it rests on.
3. **Never shown:** an overall band, a Pronunciation band ("AI không nghe được"), a single point, a score in the progress study, evidence for mastery.
4. Once a rater has marked the test (step 5.10), the panel shows the **rater's four bands beside the ranges** and, over all rated tests, how many times the rater's band
   fell inside the range. After 3 rated tests, if it missed on 2 or more, a **warning** says so next to the range.

## Why (what it measures)
Reading descriptors makes the model's reasons better; it does not make the number right. This step measures that: **run-to-run spread** (the ranges of repeated runs on one test) and
**agreement with the rater** (share of rated criterion-bands that fall in the range, with an exact 95% interval; mean midpoint minus rater band, with its sign: a positive number means the AI
is more generous). Both go to `data/private/speaking-estimates.json` by `python -m app.speaking.estimate compare --learner ID`. **Not claimed:** that a range is right; that it predicts the
exam; that one rater is a calibrated examiner (the owner is the only test subject, N-of-1).

## How it is built
- **Descriptors:** the official IELTS Speaking band descriptors (public PDF, `https://ielts.org/cdn/ielts-guides/ielts-speaking-band-descriptors.pdf`, read 28 Nov 2026, SHA-256
  `8f8f556a64da18eefdcd68bb6addcc261f0299d72e0461bcf9a2c1d2a5b9c56b`), bands 4 to 9 for the three criteria and the two notes ("must fully fit the positive features";
  "rated on average performance across all parts"), in `data/speaking/estimate/descriptors.yaml` with the address and hash. The PDF itself is not committed (copyright: same as Writing 2.12).
- **Prompt:** the descriptors, the questions with the transcripts by part, and the software's counts (speech rate, pauses inside and between clauses, fillers, repeats, vocabulary and grammar
  numbers). It must be strict (choose the lower range when torn), may not mention Pronunciation, and must quote words copied exactly.
- **Checks by code:** each range in half bands from 4 to 9 and 0.5 to 1.0 wide (a point or a wider range is refused); at least one quote per criterion, each at least three words and an exact
  substring of the test's transcripts (a criterion without one is dropped); anything about an overall band or Pronunciation is dropped. Failure leaves the reason on the page.
- **Table `speaking_estimates` (migration 0055),** a gateway task `speaking_estimate`, a worker step, `POST /speaking/tests/{id}/estimate` (consent version `speaking-estimate-v1`, owner only, 409
  unless the test is finished and has all three parts with a transcript and at least 120 s of speech: an assumption) and `estimate` on the test's result.
- **Web:** a panel in `components/speaking/estimate-panel.tsx`, beside the rater panel; texts in Vietnamese.

## What is measured
Unit tests: the range and quote checks, the descriptors file, the prompt's content, the comparison (coverage with its interval, bias, the warning rule). API tests on a real database: the request's
rules, one run at a time, three runs, the result's shape, the worker step with a scripted model, owner only. A browser test (mocked). Run for real with a real model call and a cost cap on a synthetic
sitting; a real test of the owner's is the owner's.

## Tasks
- [x] T1 `descriptors.yaml`; the pure checks and the prompt (`app/speaking/estimate.py`); tests
- [x] T2 Migration 0055, the worker step, the gateway task, the service and route; tests
- [x] T3 The comparison tool and the warning rule; tests
- [x] T4 The panel (request, notice, poll, ranges, rater beside); Vitest; Playwright
- [x] T5 Run for real (a real model call, cost cap); docs

## Built (28 Nov 2026)
- `data/speaking/estimate/descriptors.yaml` (bands 4-9 of FC, LR, GRA and the two notes, with the PDF's address and hash); `app/speaking/estimate.py` (prompt, range and quote checks,
  comparison, spread, `python -m app.speaking.estimate compare`); `estimate_job.py` (the worker step, task `speaking_estimate` in `routing.yaml`); migration `0055_speaking_estimates.sql`;
  `GET` and `POST /speaking/tests/{id}/estimate` and `estimate` on the result; web `lib/speaking/estimate.ts`, `components/speaking/estimate-panel.tsx`, the proxy path.
- **Choices made in building:** a test is "missed" for the warning when the rater's band is outside the range on at least two of the shown criteria; the warning counts the first three rated
  tests; the comparison uses each test's latest run and the rater's latest marks; a failed run still counts towards the three (a cost guard); a range that is a point, wider than one band, off the
  half-band steps or outside 4-9 drops that criterion (it is not "repaired"); a reason that mentions Pronunciation, an accent or an overall band drops it; an overall band or a Pronunciation entry from the model
  is ignored, never stored; the model sees the software's counts (as measured, labelled), the questions and the transcripts, no audio and no name; the minimum of 120 s of speech is an assumption.
- **Run for real** (DeepSeek through the gateway, cap US$0.05, a synthetic three-part test of invented answers, about 125 s of speech): three runs gave fc 6.0-7.0, 5.5-6.5, 6.0-7.0 and
  lr and gra 5.0-6.0 each time (run spread 0.5, 0, 0 bands); every quote was an exact substring; the fourth run was refused (409); total cost US$0.0125 (about 2,100 tokens in, 500 out per run).
  **That the ranges are stable on one invented test says nothing about whether they are right:** that needs the rater (`dolater.md`). Not run: a real test of the owner's; a rater-marked test.
- **Not claimed:** accuracy, calibration, any link to the exam. The panel says so on the page.
