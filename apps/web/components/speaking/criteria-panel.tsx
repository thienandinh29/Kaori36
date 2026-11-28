"use client";
import Link from "next/link";
import { useState } from "react";
import type { Criteria, CriteriaExample } from "@/lib/speaking/criteria";
import { vi } from "@/messages/vi";

const t = vi.english.speakingTest;
type Tab = "fluency" | "vocabulary" | "grammar" | "pronunciation";
const TABS: Tab[] = ["fluency", "vocabulary", "grammar", "pronunciation"];

function value(v: number | null, show: (n: number) => string): string {
  return v === null ? t.notMeasured : show(v);
}

/** The four IELTS criteria of a finished test as plain numbers, each with examples and a button to
 *  practise the weakest answer (specs/speaking/step-5.8.md). Never a band; no colour judges a number. */
export function CriteriaPanel({
  criteria,
  onGo,
  onPractice,
  busy,
}: {
  criteria: Criteria;
  /** Scrolls to an answer on the page. */
  onGo: (answerId: string) => void;
  /** Starts guided practice on a question. */
  onPractice: (questionId: string) => void;
  busy: boolean;
}) {
  const [tab, setTab] = useState<Tab>("fluency");
  const f = criteria.fluency;
  const v = criteria.vocabulary;
  const g = criteria.grammar;
  const rows: [string, string][] =
    tab === "fluency"
      ? [
          [t.rowSpeechRate, value(f.speech_rate, t.unitWpm)],
          [
            t.rowPausesInside,
            value(f.pauses_inside_per_minute, t.unitPerMinute),
          ],
          [
            t.rowPausesBetween,
            value(f.pauses_between_per_minute, t.unitPerMinute),
          ],
          [t.rowPausesLong, t.unitTimes(f.long_pauses)],
          [t.rowFillers, value(f.fillers_per_100_words, t.unitPer100)],
          [t.rowRepeats, value(f.repeats_per_100_words, t.unitPer100)],
          [t.rowLongestRun, t.unitWords(f.longest_run_words)],
        ]
      : tab === "vocabulary"
        ? [
            [t.rowMtld, v.mtld === null ? t.mtldNeeds : t.unitMtld(v.mtld)],
            [t.rowBeyondB1, value(v.beyond_b1_share, t.unitPercent)],
            [t.rowUnknown, value(v.unknown_share, t.unitPercent)],
          ]
        : tab === "grammar"
          ? [
              [
                t.rowHints,
                g.hints_per_100_words === null
                  ? t.hintsNeed
                  : t.unitPer100(g.hints_per_100_words),
              ],
              [
                `${t.rowEndings} (${t.endingsHelp})`,
                value(g.endings_per_100_words, t.unitPer100),
              ],
            ]
          : [];
  const examples: CriteriaExample[] =
    tab === "pronunciation" ? [] : criteria.examples[tab];
  const weakest = tab === "pronunciation" ? null : criteria.weakest[tab];
  const language = tab === "vocabulary" || tab === "grammar";
  return (
    <section className="nt-criteria" data-testid="criteria-panel">
      <h2>{t.criteriaTitle}</h2>
      <p className="en-muted small">{t.criteriaNote}</p>
      <div className="nt-criteria-tabs" role="tablist">
        {TABS.map((k) => (
          <button
            key={k}
            type="button"
            role="tab"
            aria-selected={tab === k}
            onClick={() => setTab(k)}
          >
            {t.criteriaShort[k]} · {t.criteriaTabs[k]}
          </button>
        ))}
      </div>
      {tab === "pronunciation" ? (
        <p>
          {t.pronunciationText}{" "}
          <Link href="/phat-am">{t.pronunciationLink}</Link>
        </p>
      ) : (
        <dl data-testid={`criteria-${tab}`}>
          {rows.map(([label, shown]) => (
            <div key={label} style={{ display: "contents" }}>
              <dt>{label}</dt>
              <dd>{shown}</dd>
            </div>
          ))}
        </dl>
      )}
      {language && (
        <p className="en-muted small">
          {t.languageFrom(
            criteria.checked_answers,
            tab === "vocabulary" ? v.words : g.words,
          )}
        </p>
      )}
      {tab !== "pronunciation" && (
        <details data-testid="criteria-examples">
          <summary>{t.seeExamples}</summary>
          {examples.length === 0 ? (
            <p className="en-muted small">{t.noExamples}</p>
          ) : (
            <ul>
              {examples.map((e) => (
                <li key={e.id}>
                  <button
                    type="button"
                    className="en-button ghost small"
                    onClick={() => onGo(e.id)}
                  >
                    {t.partQuestion(e.part)}: <span lang="en">{e.text}</span>
                  </button>{" "}
                  <span className="en-muted small">{e.detail}</span>
                </li>
              ))}
            </ul>
          )}
        </details>
      )}
      {weakest && (
        <p>
          <button
            type="button"
            className="en-button small"
            disabled={busy}
            data-testid="practise-weakest"
            onClick={() => onPractice(weakest.question_id)}
          >
            {t.practiceWeakest(
              `${t.partQuestion(weakest.part)} · ${weakest.text}`,
            )}
          </button>{" "}
          <span className="en-muted small">{weakest.detail}</span>
        </p>
      )}
    </section>
  );
}
