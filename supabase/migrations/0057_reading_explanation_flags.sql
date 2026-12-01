-- Step 4.3g (plan CP4b, step 2): learner-facing explanation flags and recorded wrong-answer traps.
-- Additive only. `trap` records the closed trap code for a wrong Reading or Listening answer (from
-- code rules or a blind-checked explanation) so step 3 ("Theo dạng câu hỏi") can summarise traps
-- over time. `reading_explanation_flags` records Bronze learner feedback ("Giải thích này sai?")
-- and hides that explanation for the learner who flagged it; a flag never promotes an explanation.

alter table reading_answers add column if not exists trap text;
alter table listening_answers add column if not exists trap text;

create table reading_explanation_flags (
    id          bigint generated always as identity primary key,
    learner_id  uuid not null references learners (id) on delete cascade,
    item_id     text not null references reading_items (id) on delete cascade,
    reason      text check (reason is null or length(reason) <= 300),
    flagged_at  timestamptz not null default now(),
    unique (learner_id, item_id)
);
create index reading_explanation_flags_item_idx on reading_explanation_flags (item_id);
