# Step 5.14: original-audio pronunciation average and word practice

The owner explicitly authorised an owner-only experimental raw average on original Speaking mock recordings on 4 Dec 2026.
After a finished Part 1–3 mock, the owner can listen to an answer, read its machine transcript, and explicitly confirm the
words. Queue only the confirmed, available recordings. Leave answers with an incorrect transcript unscored. A word on a
replay clip can separately be corrected and opened in the existing dictionary for a fresh read-aloud attempt.

The worker uses the local phonemiser and read-aloud phone recogniser. It divides timed words into groups of at most 12
words and six seconds, validates
their WAV bounds, and skips unusable words or groups. Convert each aligned raw GOP value through the existing closeness
function. The one result is the mean of all scored phones across the mock. Show how many of all recorded answers contributed,
how many transcript words were aligned, and the number of phones in the mean. Exclude unscored groups from the denominator.
The web explicitly labels the result experimental. Confirmations are scoped to the authenticated owner's finished mock.
No extra audio copy, name, cloud call or audio-retention change is needed. The raw mean is no substitute for an IELTS band
or a trained rater and produces no individual sound verdict or mastery evidence.

Verify selection, aggregation, expiry and access with fixtures and PostgreSQL. Run the local phonemiser and phone service
on synthetic WAV and check the phone-size flow, including corrected dictionary search. A real rater comparison is still
required to judge how useful the mean is on spontaneous speech.

The first PostgreSQL check caught a type ambiguity when the score was absent on an expired recording. With the JSONB cast
in place, all nine focused API tests passed, including successful, unconfirmed, duplicate, expired and partial-timeout paths.
The web's 327 unit tests and the API's Ruff and mypy checks passed. The production web build and phone-size fixture passed
after rebuilding from the canonical workspace path and allowing additional time for audio playback. The dictionary returned
the prefilled word on a real web request.

The local phonemiser and recogniser completed a smoke run on four selected synthetic answers from an 18-recording mock,
including at least one answer from each part. The raw mean was 86.5 across 337 aligned phones and 106 words, with
4/18 recording coverage and 609 words in the full machine transcript. An earlier run timed out on the longer Part 2
answer during build activity. The retry used six-second groups. These figures are deterministic coverage and model
outputs on one synthetic fixture. See `evals/baselines/speaking-pronunciation-trial-1.json`.

## Local latency measurement

The earlier isolated mock stored transcripts for 18 answers with 191.16 seconds of synthetic audio. The time from saving
each answer to storing its transcript totalled 353.26 seconds, with a median of 16.01 seconds per answer and an observed
range of 6.454–44.645 seconds. The worker was invoked immediately after saving each answer in that run.

In the fresh service probe (4 Dec), the 3.52-second Part 1 answer took 32.146 seconds to transcribe and 147.514 seconds
to analyse for pronunciation. The 16.99-second Part 2 closing answer took 33.548 and 247.000 seconds respectively.
The probe stopped after two complete timings and one additional completed transcription. Available host memory sampled
during the run was 0.12–0.16 GiB. The two transient browser-test servers from the previous task were closed after the
initial memory sample. Browser upload, background job backlog, review and confirmation times, and the full mock's
pronunciation runtime were outside the measurement. See `evals/baselines/speaking-pronunciation-timing-1.json`.

With the saved synthetic Flite fixtures copied to the worker, this command reproduces the two complete service timings.
The script checks the synthetic reference before running the live phone analysis:

```powershell
docker cp apps/api/app/speaking/pronunciation_trial.py projectq-worker-1:/tmp/nodetrail-pronunciation-timing.py
Get-Content scripts/speaking-pronunciation-timing.py -Raw | docker exec -i projectq-worker-1 python - /tmp/speaking-flite-audio --pronunciation-file /tmp/nodetrail-pronunciation-timing.py --answer p1-1-3 --answer p2-closing
```

## Full synthetic regression rerun

Rerun all 18 authored questions using the same Flite audio and the newer feedback filter. Keep the four planted language
errors, two acoustic fluency events and three clean control answers fixed. Count app and AI detections against the planted
targets, and record false language corrections on both planted and clean answers. Measure word error rate and split
transcription, feedback and pronunciation timings. A missed issue due to a changed transcript remains an end-to-end miss.

For the original-audio trial, score only full answer transcripts that match their known synthetic input after spelling
normalisation. Report coverage over all 18 answers. Separately compare each of three synthetic clean-word/substitution
pairs against the same expected word. Count a pair as ordered correctly only when the clean take receives a strictly
higher raw mean. Missing pairs and ties stay visible. This is sensitivity to planted substitutions, not a learner band
or a test of whether the score agrees with a trained examiner.

The 4 Dec rerun transcribed all 18 answers in 504.17 seconds of Whisper calls (21.80 seconds median, 8.06–76.03 seconds
observed range). Word error rate was 2.4% (95% answer bootstrap interval 1.3–3.3%, 613 reference words). The built-in
checks caught three of six planted issues, including both fluency events and one of four language errors. The LLM caught
three of four language errors and made one false correction, for 75% recall and precision. Both left all three clean
controls alone. Whisper changed `traffics` to `traffic` before either language check could assess it.

All 12 transcript-confirmed recordings scored in 293.25 seconds, with a median of 11.17 seconds per recording and an
observed range of 5.03–94.67 seconds. The raw average was 86.1 across 732 aligned sounds and 222 scored words, from 12 of
18 recordings and 609 recognised words in the whole test. Two of the three planted sound pairs received the expected
ordering. `Sheep` and `ship` both scored 100 against `sheep`. The pairs tested the raw score with the expected word
supplied, while the mock scored original audio after checking the transcript. The timings cover individual worker
stages. Upload, learner review and the user-visible wait were outside the measurement.

The first estimate failed validation twice. The retry gave experimental ranges of 6.0–6.5 for fluency/coherence and
vocabulary, and 5.5–6.5 for grammar. It blamed the speaker for ASR substitutions and deletions. Numeric agreement with
a trained rater remains unmeasured. Gateway telemetry recorded six feedback and four estimate calls, including internal
retries, with a combined estimated cost of US$0.034680. See `evals/baselines/speaking-full-regression-1.json` for the
per-answer timings, detection counts, intervals and examples.

To reproduce, use `scripts/speaking-feedback-simulation.py` from `e7e4e0f` and `apps/api/app/speaking/feedback.py` from
`1ccd2c8`. Render the mock and paired WAVs in an API environment with FFmpeg/Flite using the fixture's `--render` and
the validation script's `--render`, respectively. Copy the WAV directories, both Python files from those commits, the
validation script, `pronunciation_trial.py` and migration 0058 into the worker. With the ASR, phone, phonemiser,
LanguageTool and model services configured, use the following commands. The first command prints an isolated database
name and uses the fixture's US$0.05 daily cap. The second command uses that database and checks words before scoring.

```powershell
$run = docker exec projectq-worker-1 python /tmp/validation.py --fixture-script /tmp/fixture.py --audio-dir /tmp/mock-wavs --repeat-with-feedback /tmp/feedback.py
$simulationDatabase = ($run | Where-Object { $_ -match '"simulation_database"' } | Select-Object -First 1 | ConvertFrom-Json).simulation_database
docker exec projectq-worker-1 python /tmp/validation.py --fixture-script /tmp/fixture.py --database $simulationDatabase --migration /tmp/0058.sql --pronunciation-file /tmp/pronunciation_trial.py
docker exec projectq-worker-1 python /tmp/validation.py --fixture-script /tmp/fixture.py --audio-dir /tmp/pair-wavs --pronunciation-file /tmp/pronunciation_trial.py
```
