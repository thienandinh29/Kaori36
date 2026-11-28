-- A trial band range from a model for a finished Speaking test (specs/speaking/step-5.11.md). Additive.
-- One row per run (up to three per test, to see how much the number moves). Only the transcripts, the questions and
-- the software's counts are sent to a model provider, and only after the owner presses the button having ticked the
-- notice `consent` (a draft wording). `result` holds {criteria: {fc|lr|gra: {low, high, reason, quotes} | null},
-- dropped, model} (every quote checked to be an exact substring of a transcript) or {failed: reason}. Never evidence,
-- never in the progress study, never mastery.
create table speaking_estimates (
    id            uuid primary key default gen_random_uuid(),
    sitting_id    uuid not null references speaking_tests (id) on delete cascade,
    learner_id    uuid not null references learners (id) on delete cascade,
    run_no        smallint not null check (run_no between 1 and 3),
    status        text not null check (status in ('queued', 'working', 'done', 'failed')),
    consent       text not null,
    requested_at  timestamptz not null default now(),
    finished_at   timestamptz,
    result        jsonb,
    unique (sitting_id, run_no)
);
create index speaking_estimates_queue_idx on speaking_estimates (requested_at) where status = 'queued';
