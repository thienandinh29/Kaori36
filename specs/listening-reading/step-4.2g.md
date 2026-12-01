# Step 4.2g: planted-error test of the Reading question checker (CP2b)

The owner approved building the runner and drafting the cases on 1 Dec 2026. The checkpoint and bars are in
`plan.md` (CP2). The evidence rules are in `SPEC.md` and `specs/validation/spec.md` (V3).

## What runs

- Draft 100 cases from distinct current public bank items. Include 50 unmodified controls and 50 cases covering a
  wrong key, an answer absent from the passage, and two defensible answers. Keep the original key or item and the
  edit visible in the case set so a teacher can check the design. The set is an evaluation fixture.
- Before a scored run, record an English teacher's confirmation of the controls, the original answers used to
  plant wrong keys, and the two-defensible-answer faults. The review record identifies the exact case set by SHA-256.
  An absent completion answer can be checked by construction.
- Use the production `blind.check` with the licensed bank passage and the same shuffled question view. Count
  `needs_review` as caught on a planted fault or as a false alarm on a control. Retry missing usable replies on
  another invocation. Check passage fingerprints before calling the gateway. Save each usable reply with its model
  and bind the report to the case set so a resumed run scores the same cases.

## What is measured

Report counts and exact 95% intervals for both rates, with caught counts by fault type. The fixed bar is at least
45/50 faults caught and at most 5/50 false alarms. A verdict requires 100 usable replies to the reviewed set.
Planted faults measure the checker on these mutations. Its real bank agreement still goes through CP3 and CP6.
The production checker returns a single answer, so an ambiguous item slips through whenever that answer matches
the stored key.

## Checks

Exercise the runner with scripted replies, including a missed ambiguous item, unavailable replies, resume, and
the exact gate boundaries. Validate the draft against a checkout of the current bank. Schedule the live run after
expert review using the existing free gateway route.

## Draft and commands

The draft in `evals/verifier/planted-reading-items-draft.yaml` uses 100 distinct questions from the current
OpenStax bank. The 50 controls span all four question types. The 50 edits are 20 key changes (10 T/F/NG,
5 multiple-choice and 5 headings), 15 completion answers taken from a different passage, and 15 manually
drafted multiple-choice alternatives. The draft samples the current verified and approved pool. Its controls
need independent confirmation because selection from that pool favors questions the checker already accepted.
Use the expert review of a separate bank sample in CP3 and CP6 for agreement on real items.

From `apps/api`, validate the draft and print its fingerprint:

```bash
uv run python -m app.reading.item_planted inspect
```

After the English teacher confirms the cases, use `inspect --set PATH` on the final set. Record the exact
printed `case_set_sha256` and the teacher's reviewer identifier in a private JSON file with fields
`case_set_sha256` and `expert_reviewer`. If the teacher rejects a case, correct or replace it and confirm the
final set before recording the fingerprint.

```bash
uv run python -m app.reading.item_planted run \
  --set ../../evals/verifier/planted-reading-items-draft.yaml \
  --review ../../data/private/cp2b-review.json \
  --report ../../data/private/cp2b-report.json \
  --max-checks 40 --delay 5
```

Use the same report path to resume. Use only the available free quota across both Reading checkers. Each usable
reply is saved. The report stays incomplete until every case has a reply.
