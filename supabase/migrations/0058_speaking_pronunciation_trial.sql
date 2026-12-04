alter table speaking_answers
    add column pronunciation_trial_status text
        check (pronunciation_trial_status in ('queued', 'working', 'done', 'unscored', 'failed')),
    add column pronunciation_trial_claim uuid,
    add column pronunciation_trial_result jsonb;

create index speaking_answers_pronunciation_trial_queue_idx
    on speaking_answers (recorded_at) where pronunciation_trial_status = 'queued';
