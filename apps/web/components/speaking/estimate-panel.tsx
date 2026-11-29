"use client";
import { useEffect, useState } from "react";
import { problemText } from "@/components/english/problem";
import { useLearner } from "@/components/english/use-learner";
import { englishClient } from "@/lib/english/client";
import {
  ESTIMATE_CRITERIA,
  insideRange,
  rangeText,
  type EstimateState,
} from "@/lib/speaking/estimate";
import { vi } from "@/messages/vi";

const t = vi.english.speakingEstimate;
const POLL_MS = 3000;
const POLL_LIMIT = 60; // three minutes

/**
 * The trial band range (specs/speaking/step-5.11.md), owner only: a range for three criteria with
 * the words it rests on, beside the rater's own bands when there are any, and how often the AI has
 * been right so far. Labelled an experiment; never an overall band, never Pronunciation.
 */
export function EstimatePanel({
  sittingId,
  initial,
}: {
  sittingId: string;
  initial: EstimateState;
}) {
  const { learner } = useLearner();
  const [state, setState] = useState<EstimateState>(initial);
  const [open, setOpen] = useState(false);
  const [agreed, setAgreed] = useState(false);
  const [sending, setSending] = useState(false);
  const [late, setLate] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const pending = state.status === "queued" || state.status === "working";
  useEffect(() => {
    if (!pending || !learner) return;
    let live = true;
    let n = 0;
    const timer = window.setInterval(() => {
      n += 1;
      if (n > POLL_LIMIT) {
        window.clearInterval(timer);
        if (live) setLate(true);
        return;
      }
      englishClient()
        .speakingEstimate(learner, sittingId)
        .then((e) => live && setState(e))
        .catch(() => undefined);
    }, POLL_MS);
    return () => {
      live = false;
      window.clearInterval(timer);
    };
  }, [pending, learner, sittingId]);

  async function send() {
    if (!learner) return;
    setSending(true);
    setError(null);
    try {
      const client = englishClient();
      await client.requestSpeakingEstimate(learner, sittingId, state.consent);
      setState(await client.speakingEstimate(learner, sittingId));
      setOpen(false);
      setAgreed(false);
    } catch (e) {
      setError(problemText(e));
    } finally {
      setSending(false);
    }
  }

  const latest = state.latest;
  const raterBands = state.rater?.bands;
  const cmp = state.comparison;
  return (
    <section className="nt-criteria" data-testid="estimate-panel">
      <h2>
        {t.title} <span className="en-badge draft">{t.badge}</span>
      </h2>
      <p className="en-muted small">{t.caveat}</p>

      {cmp?.warning && (
        <p
          className="en-feedback is-wrong"
          role="alert"
          data-testid="estimate-warning"
        >
          {t.warning}
        </p>
      )}

      {latest && (
        <ul className="nt-exam-hints" data-testid="estimate-ranges">
          {ESTIMATE_CRITERIA.map((k) => {
            const r = latest.criteria[k];
            const band = raterBands?.[k];
            const inside = insideRange(r, band);
            return (
              <li key={k}>
                <strong>{t.criteria[k]}</strong>:{" "}
                {r ? (
                  <>
                    <span className="en-badge">
                      {t.rangeLabel} {rangeText(r.low, r.high)}
                    </span>
                    {state.rater && band !== undefined && (
                      <>
                        {" "}
                        · {t.raterBeside(state.rater.rater)}{" "}
                        <strong>{band}</strong> ({inside ? t.inside : t.outside}
                        )
                      </>
                    )}
                    <br />
                    {r.reason}
                    {r.quotes.map((q, i) => (
                      <span key={i} lang="en" className="nt-quote">
                        <br />“{q.quote}”
                      </span>
                    ))}
                  </>
                ) : (
                  <span className="en-muted">{t.notShown}</span>
                )}
              </li>
            );
          })}
        </ul>
      )}

      {state.earlier.length > 0 && (
        <p className="en-muted small" data-testid="estimate-earlier">
          <strong>{t.earlier}</strong>:{" "}
          {state.earlier
            .map(
              (e) =>
                `#${e.runNo} ` +
                ESTIMATE_CRITERIA.filter((k) => e.ranges[k])
                  .map(
                    (k) =>
                      `${k.toUpperCase()} ${rangeText(e.ranges[k]![0], e.ranges[k]![1])}`,
                  )
                  .join(", "),
            )
            .join(" · ")}
          <br />
          {t.earlierNote}
        </p>
      )}

      {cmp && cmp.tests > 0 && (
        <div className="en-muted small" data-testid="estimate-comparison">
          <p>
            <strong>{t.comparisonTitle}</strong>. {t.comparison(cmp.tests)}
          </p>
          <ul>
            {ESTIMATE_CRITERIA.map((k) => {
              const c = cmp.criteria[k];
              return c.n > 0 ? (
                <li key={k}>
                  {t.comparisonLine(
                    t.criteria[k],
                    c.inside,
                    c.n,
                    c.low,
                    c.high,
                    c.bias,
                  )}
                </li>
              ) : null;
            })}
          </ul>
        </div>
      )}

      {pending && (
        <p className="en-muted small" data-testid="estimate-waiting">
          {late ? t.tooLong : t.waiting}
        </p>
      )}
      {state.status === "failed" && state.failed && (
        <p className="en-muted small" data-testid="estimate-failed">
          {state.failed}
        </p>
      )}
      {!pending && !state.canAsk && !latest && state.whyNot && (
        <p className="en-muted small">{state.whyNot}</p>
      )}

      {state.canAsk && !open && (
        <div className="nt-actions">
          <button
            type="button"
            className="en-button small secondary"
            onClick={() => setOpen(true)}
          >
            {latest ? t.again : t.button}
          </button>
          <span className="en-muted small">{t.runsLeft(state.runsLeft)}</span>
        </div>
      )}
      {state.canAsk && open && (
        <div className="nt-pron-consent">
          <p>
            <strong>{t.noticeTitle}</strong>
          </p>
          <p className="en-badge draft">{t.noticeDraft}</p>
          <p>{t.noticeText}</p>
          <label>
            <input
              type="checkbox"
              checked={agreed}
              onChange={(e) => setAgreed(e.target.checked)}
            />{" "}
            {t.noticeAgree}
          </label>
          <div className="nt-actions">
            <button
              type="button"
              className="en-button small"
              disabled={!agreed || sending}
              onClick={() => void send()}
            >
              {t.send}
            </button>
          </div>
          {error && <p className="en-feedback is-wrong">{error}</p>}
        </div>
      )}
    </section>
  );
}
