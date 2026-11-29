-- Explanations, traps and skill tags for the bank's own Reading questions (specs/listening-reading/step-4.3f.md,
-- plan CP4b). Additive. Made offline by one DeepSeek call per question, checked by code, then read by a model of
-- another family that marks each claim supported or not by the passage alone and picks the skill tags. Nothing here
-- is shown to a learner by this step; a later step shows an explanation only for a question that is itself served.
-- `explanation` is {key: {why_vi, quotes}, wrong: [{index, option, trap, why_vi, quotes}]} with `index` into the
-- question's stored options (or headings). `tags` is the generator's and the checker's agreement (Bronze).
create table reading_explanations (
    item_id         text primary key references reading_items (id) on delete cascade,
    passage_sha256  text not null,   -- an edited passage invalidates the explanation
    item_sha256     text not null,   -- so does an edited question
    status          text not null check (status in ('generated', 'dropped', 'verified', 'unsupported')),
    explanation     jsonb,
    tags_proposed   jsonb not null default '[]'::jsonb,
    tags_picked     jsonb,           -- null until the checker has answered
    tags            jsonb not null default '[]'::jsonb,
    problems        jsonb not null default '[]'::jsonb,   -- code checks that failed (status dropped)
    claims          jsonb,           -- the checker's mark on each claim
    model           text,
    checker_model   text,
    generated_at    timestamptz not null default now(),
    checked_at      timestamptz
);
create index reading_explanations_pending_idx on reading_explanations (generated_at) where status = 'generated';
