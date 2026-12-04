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
