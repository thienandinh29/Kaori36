# Step 5.12 — Pronunciation replay in the Speaking mock

The owner approved the proposed scope on 2 Dec 2026. The existing Phát âm tab in a finished mock offers up to three clips
from the owner's own answers. Each shows the answer's part, the time and the recogniser's word for a listening check.
The text explains that recognition can be affected by noise or machine error. The read-aloud drill link is available.

Use the stored local recogniser's word probability and timestamps. Skip unavailable audio, unusable recordings and words
without valid timing or probability. For this trial, pick the lowest probability below 0.50 per answer, up to three across
the mock. The cutoff is an assumption for choosing what to replay. Add up to 0.5 seconds of context on each side within
the recording. Ties follow question order, then word order. The existing result and audio routes handle ownership and
retention. The browser slices the WAV in memory on the first click and releases the clip when the tab closes. No new
model calls, storage or schema changes.

Check ranking, timestamp bounds and absent audio with fixtures, owner-only access via the API and bounded replay in a
phone-size browser. A low recogniser probability does not establish what the learner intended or how intelligible the
speech was. This trial yields no score, phone mark or evidence. Real usefulness is unmeasured until the owner listens to
their own clips and a trained rater independently reviews examples.

The focused PostgreSQL tests passed for clip selection, access by the owner, exclusion of invited testers,
unfinished mocks and expired audio. The phone-size Chromium check passed on the production web build. It used a
synthetic WAV and stored-word fixture to verify the sliced audio and two complete replays. The 325 web unit tests
passed. The broader Windows API run had 2,725 passes, 26 skips, 14 recording-fixture setup errors and a failure in
`test_deep_http_worker_to_graph_and_learning`. Stack smoke passed API health, key rejection and the web home page,
then stopped when the learner creation response through the proxy could not be parsed as JSON.
The live Speaking Playwright suite stopped after its first two tests showed a server connection error on the
Speaking landing page. Full browser regression verification remains incomplete.
