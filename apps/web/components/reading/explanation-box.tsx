"use client";
import { useState } from "react";
import { englishClient } from "@/lib/english/client";
import { formatTrap, type ItemExplanation } from "@/lib/reading/explanation";
import { vi } from "@/messages/vi";

const t = vi.english.readingPractice;

/**
 * Verified explanation, blind-checked / code-computed trap name, and learner flag
 * (specs/listening-reading/step-4.3g.md, plan CP4b step 2).
 *
 * Used across Reading practice, timed Reading tests, and whole-passage Listening results.
 */
export function ExplanationBox({
  learnerId,
  itemId,
  correct,
  trap,
  explanation,
}: {
  learnerId: string;
  itemId: string;
  correct: boolean;
  trap: string | null;
  explanation: ItemExplanation | null;
}) {
  const [flagged, setFlagged] = useState(false);
  const [flagging, setFlagging] = useState(false);
  const [flagError, setFlagError] = useState(false);

  const shownTrap = flagged && trap === explanation?.chosen?.trap ? null : trap;
  const trapText = !correct
    ? formatTrap(shownTrap, t.traps, t.answerNames)
    : null;
  if (!trapText && !explanation) return null;

  async function onFlag() {
    setFlagging(true);
    setFlagError(false);
    try {
      await englishClient().flagReadingExplanation(learnerId, itemId);
      setFlagged(true);
    } catch {
      setFlagError(true);
    } finally {
      setFlagging(false);
    }
  }

  return (
    <div className="en-explain-box" data-testid={`reading-explain-${itemId}`}>
      {trapText && (
        <p className="en-explain-trap" data-testid="reading-trap">
          {t.trapLabel}: <strong>{trapText}</strong>
        </p>
      )}
      {explanation && flagged && (
        <p
          className="en-muted"
          role="status"
          data-testid="reading-explain-flagged"
        >
          {t.flaggedDone}
        </p>
      )}
      {explanation && !flagged && (
        <div className="en-explain-body">
          <p className="en-muted en-explain-badge">{t.explainBadge}</p>
          {!correct && explanation.chosen && (
            <div className="en-explain-section">
              <p>
                <strong>{t.whyWrong}</strong>{" "}
                <span lang="en">({explanation.chosen.option})</span>
              </p>
              <p>{explanation.chosen.whyVi}</p>
              {explanation.chosen.quotes.map((quote) => (
                <blockquote key={quote} lang="en" className="en-explain-quote">
                  {quote}
                </blockquote>
              ))}
            </div>
          )}
          <div className="en-explain-section">
            <p>
              <strong>{t.whyKey}</strong>
            </p>
            <p>{explanation.key.whyVi}</p>
            {explanation.key.quotes.map((quote) => (
              <blockquote key={quote} lang="en" className="en-explain-quote">
                {quote}
              </blockquote>
            ))}
          </div>
          {explanation.others.length > 0 && (
            <details className="en-explain-others">
              <summary>{t.whyOthers}</summary>
              <ul>
                {explanation.others.map((other) => {
                  const otherTrap = formatTrap(
                    other.trap,
                    t.traps,
                    t.answerNames,
                  );
                  return (
                    <li key={other.option}>
                      <p>
                        <strong lang="en">{other.option}</strong>
                        {otherTrap && (
                          <>
                            {" · "}
                            <span>{otherTrap}</span>
                          </>
                        )}
                      </p>
                      <p>{other.whyVi}</p>
                      {other.quotes.map((quote) => (
                        <blockquote
                          key={quote}
                          lang="en"
                          className="en-explain-quote"
                        >
                          {quote}
                        </blockquote>
                      ))}
                    </li>
                  );
                })}
              </ul>
            </details>
          )}
          <div className="en-explain-actions">
            <button
              type="button"
              className="en-button ghost small"
              disabled={flagging}
              onClick={() => void onFlag()}
            >
              {flagging ? t.flagging : t.flagButton}
            </button>
            {flagError && (
              <span className="en-feedback is-wrong">{t.flagFailed}</span>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
