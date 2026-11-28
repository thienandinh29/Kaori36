-- "Báo lỗi": the learner reports that a hint, an AI point or a transcript is wrong (specs/speaking/step-5.9.md). Additive.
-- Learner feedback (Bronze): it says where to look, it never decides a gate. `ref` identifies the hint or the point
-- ({text, suggestion, start_s, end_s} or {quote}); `ref_key` is its canonical hash, so a second report on the same
-- thing replaces the first. For a transcript, `said` may hold what the learner really said, word for word.
create table speaking_reports (
    id          uuid primary key default gen_random_uuid(),
    answer_id   uuid not null references speaking_answers (id) on delete cascade,
    learner_id  uuid not null references learners (id) on delete cascade,
    target      text not null check (target in ('hint', 'ai_point', 'transcript')),
    kind        text not null check (kind in ('not_an_error', 'misheard', 'wrong_suggestion', 'invented', 'other')),
    ref         jsonb not null default '{}',
    ref_key     text not null,
    said        text check (said is null or length(said) <= 4000),
    note        text check (note is null or length(note) <= 300),
    created_at  timestamptz not null default now(),
    unique (answer_id, target, ref_key)
);
create index speaking_reports_learner_idx on speaking_reports (learner_id, created_at);
