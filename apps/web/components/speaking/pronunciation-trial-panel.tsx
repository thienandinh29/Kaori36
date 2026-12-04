"use client";

import { useEffect, useRef, useState } from "react";
import { problemText } from "@/components/english/problem";
import { englishClient } from "@/lib/english/client";
import type { Result } from "@/lib/speaking/exam";
import type { PronunciationTrial } from "@/lib/speaking/pronunciation-trial";
import { vi } from "@/messages/vi";

const t = vi.english.speakingTest;
const p = t.pronunciationTrial;

export function PronunciationTrialPanel({
  initial,
  questions,
  learner,
  sitting,
}: {
  initial: PronunciationTrial;
  questions: Result["questions"];
  learner: string;
  sitting: string;
}) {
  const [trial, setTrial] = useState(initial);
  const [selected, setSelected] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const revision = useRef(0);
  const pending = trial.answers.some(
    (row) => row.status === "queued" || row.status === "working",
  );
  useEffect(() => {
    const controller = new AbortController();
    let loading = false;
    async function poll() {
      if (loading) return;
      loading = true;
      const seen = revision.current;
      try {
        const next = await englishClient().speakingPronunciationTrial(
          learner,
          sitting,
          controller.signal,
        );
        if (!controller.signal.aborted && revision.current === seen)
          setTrial(next);
      } catch {
        // Retry on the next poll, including after a transient stack restart.
      } finally {
        loading = false;
      }
    }
    void poll();
    const timer = pending
      ? window.setInterval(() => void poll(), 3000)
      : undefined;
    return () => {
      controller.abort();
      window.clearInterval(timer);
    };
  }, [learner, pending, sitting]);

  async function submit() {
    revision.current += 1;
    setBusy(true);
    setError(null);
    try {
      const next = await englishClient().requestSpeakingPronunciationTrial(
        learner,
        sitting,
        trial.consent,
        selected,
      );
      revision.current += 1;
      setTrial(next);
      setSelected([]);
    } catch (cause) {
      setError(problemText(cause));
    } finally {
      setBusy(false);
    }
  }

  const byId = new Map(trial.answers.map((row) => [row.id, row]));
  return (
    <section data-testid="pronunciation-trial">
      <h3>{p.title}</h3>
      <p className="en-muted small">{p.intro}</p>
      <p role="status">
        {trial.average === null ? p.noAverage : p.average(trial.average)}
        {" · "}
        {p.coverage(
          trial.scored,
          trial.recorded,
          trial.words,
          trial.transcribedWords,
          trial.phones,
        )}
      </p>
      {pending && <p className="en-muted small">{p.pending}</p>}
      {!trial.available ? (
        <p>{p.off}</p>
      ) : (
        <details>
          <summary>{p.review}</summary>
          <p className="en-muted small">{p.confirmHelp}</p>
          <ul>
            {questions.map((q) => {
              const answer = q.answer;
              if (!answer) return null;
              const row = byId.get(answer.id);
              if (!row) return null;
              const canConfirm =
                row.eligible &&
                (row.status === null || row.status === "failed");
              return (
                <li key={answer.id}>
                  <details>
                    <summary>
                      {t.partQuestion(q.part)} · <span lang="en">{q.text}</span>
                    </summary>
                    {answer.audio && (
                      <audio
                        controls
                        preload="none"
                        src={englishClient().speakingAudioUrl(
                          learner,
                          answer.id,
                        )}
                      />
                    )}
                    {answer.text && <p lang="en">{answer.text}</p>}
                    {row.status !== null && (
                      <p className="en-muted small">{p.status[row.status]}</p>
                    )}
                    {canConfirm ? (
                      <label>
                        <input
                          type="checkbox"
                          checked={selected.includes(answer.id)}
                          disabled={busy}
                          onChange={(e) => {
                            const checked = e.currentTarget.checked;
                            setSelected((current) =>
                              checked
                                ? [...current, answer.id]
                                : current.filter((id) => id !== answer.id),
                            );
                          }}
                        />{" "}
                        {p.confirm}
                      </label>
                    ) : (
                      row.status === null && (
                        <p className="en-muted small">{p.unavailable}</p>
                      )
                    )}
                  </details>
                </li>
              );
            })}
          </ul>
          <button
            type="button"
            className="en-button small"
            disabled={busy || !selected.length}
            onClick={() => void submit()}
          >
            {p.submit}
          </button>
          {error && <p role="alert">{error}</p>}
        </details>
      )}
    </section>
  );
}
