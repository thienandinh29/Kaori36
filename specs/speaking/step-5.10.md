# Step 5.10: a rater marks a kept test (the owner's real band, from a person)

Spec: `spec.md`; the validation system (`specs/validation/`), step 5.8 and the progress study's criteria (`step-v4.md`, T6). Owner's go-ahead: 28 Nov 2026
("do 1 and 2 and 3"), after the owner showed another app's teacher-marking view. No model call, no score from the app.

## What happens
1. **The owner chooses** a finished, kept test and a rater, by an explicit command (`python -m app.validation.cli make-batch --content speaking_test
   --learner ID [--sitting ID]`, then `issue-token` for the rater). Nothing is sent otherwise: privacy's rule ("only the owner's kept recordings may be played to a
   reviewer the owner chose, through the portal, after an explicit command") is kept as it stands.
2. **The rater opens the private link** (`/kiem-duyet`) and sees the test blind: each question, the recording to play, and the machine transcript labelled
   "Máy chép lại, có thể sai" as a reading aid. **Not shown:** the fluency numbers, the hints, the AI's points, the owner's reports, anyone else's marks.
3. **The rater marks** the four IELTS criteria (fluency and coherence, lexical resource, grammatical range and accuracy, pronunciation) as **whole bands 0 to 9**,
   may give the **overall band** (whole or half), may write **a short overall comment**, and may **comment on a passage**: select words in a transcript and write
   what is good or wrong about them (the quote is kept exactly, up to 20 comments).
4. **The owner reads it** on the test's result page: the rater's own four bands and overall band in a small table labelled with the rater's name, the overall
   comment, and each passage comment under its answer with the quote. Nothing is averaged, rounded or turned into a NodeTrail number.
5. **The owner enters it into the progress study** with `python -m app.progress.cli from-rater --learner ID --sitting ID`: it writes the rater's bands as one
   Speaking test (marked by a trained rater, timed, with the four criteria) and refuses a label with no overall band, or one already entered.

## Why (what it measures)
The owner's real Speaking band can only come from a person (`SPEC.md`: no band from a model; Gold is an expert's label). This page is that person's tool, and it makes
the rater's labels Gold for the first time on Speaking: the criteria numbers of 5.8 can be set beside them, and SPK-001's later bar (agreement with the owner's rated
mocks) has labels to use. **Not claimed:** that one rater is a calibrated examiner (two raters would be needed to say how much they agree); that the machine transcript
is right (the rater has the audio and is told to trust it over the text).

## How it is built
- A new content type `speaking_test` (queue `criteria`, default role `ielts_rater`); a batch's items are sitting ids. A sitting is offered only if it is the owner's, a
  finished examiner test, kept, with at least one recording still stored.
- The label: aspect `criteria`; value `fc/lr/gra/p` (e.g. `7/7/6/7`) so two raters agree only when all four agree; `detail` holds `bands`, `overall` and `segments`
  (`answer_id`, `quote`, `comment`); `note` is the overall comment. Written by `add_label` with the rater's own role, so it is Gold; a later label from the same
  rater replaces the earlier one.
- Code checks: all four criteria present, whole 0 to 9; overall 0 to 9 in steps of 0.5; every segment's `answer_id` belongs to the sitting and its quote is an exact
  substring of that answer's transcript.
- The portal serves an answer's audio only for a batch of this type, an answer of that sitting, while the sitting is still kept and the audio is stored.
- No migration: `labels.detail` and `review_batches` already exist.
- Web: `components/review/speaking-rater.tsx` in the portal page; the owner's panel in the result page (`rater-reviews.tsx`).

## What is measured
Unit and API tests on a real database: only a kept, finished, owner sitting is batched; the view hides every number; the audio route is closed to other batches, other
raters' roles and unkept sittings; label checks (missing criterion, band 10, overall 6.3, a quote that is not in the transcript, an answer of another sitting); the
label is Gold; the owner's result shows the review; `from-rater` writes the progress test once and refuses the rest. A browser test through the real proxy: the rater
marks a sitting, the owner sees it. **Not measured:** the rater's usefulness, which needs a real rater.

## Tasks
- [x] T1 The content type, the batch command, the portal's view, audio and label (API and tests)
- [x] T2 The owner's result carries the reviews; `from-rater` in the progress CLI (tests)
- [x] T3 The rater's page and the owner's panel; the proxy paths; Vitest and Playwright
- [x] T4 Run for real; docs

## Built (28 Nov 2026)
- `app/services/speaking_rating.py` (which sittings may be sent, what the rater sees, the label's checks, what the owner reads back); the content type
  `speaking_test` in `review_portal.py` (queue, view, `PortalLabel.bands/overall/segments`, `answer_audio`), `tiers.py` and `make-batch --content speaking_test
  --learner ID [--sitting ID]`; `GET /review/batches/{b}/items/{sitting}/answers/{answer}/audio`; `rater_reviews` on `GET /speaking/tests/{id}`;
  `python -m app.progress.cli from-rater`; web `components/review/speaking-rater.tsx`, `components/speaking/rater-reviews.tsx`, the proxy path. No migration.
- **Choices made in building:** the criteria are `StrictInt` (a JSON `true` is not a band); the overall band is optional for the rater but required to enter
  a result in the progress study; a rater who marks again replaces their earlier label; two raters on one test are both shown, and `from-rater` needs
  `--reviewer` to choose; a sitting no longer kept is no longer served and a label on it is refused (404); the paper name of the progress entry is
  `NodeTrail <test id> <first 8 of the sitting id>`, which is also how a second entry is refused; the transcript is shown labelled "Máy chép lại, có thể sai"
  and the rater may leave it out of their reading (they hear the audio).
- **Run for real** (the API, the web proxy, the development database; synthetic speech and a made-up rater): the batch by command, the rater's view with no
  numbers, the audio (200, `RIFF`, 70 KB), a quote that is not in the transcript refused (422), the label saved, the owner's result carrying it, `from-rater`
  entering one Speaking result (band 6.5, the four criteria) and refusing a second. The rows were deleted afterwards. Not run: a real rater, a real browser
  session on the real stack (the Playwright specs mock the portal calls).
- **Owner's to do:** find a trained rater (`dolater.md`); then `add-reviewer --role ielts_rater --consented`, `make-batch --content speaking_test --learner ID`, `issue-token`.
