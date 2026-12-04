"use client";
import Link from "next/link";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { encodeWav, RATE } from "@/lib/pronunciation/wav";
import type { Criteria, CriteriaExample } from "@/lib/speaking/criteria";
import type { PronunciationReplay } from "@/lib/speaking/exam";
import { vi } from "@/messages/vi";

const t = vi.english.speakingTest;
type Tab = "fluency" | "vocabulary" | "grammar" | "pronunciation";
const TABS: Tab[] = ["fluency", "vocabulary", "grammar", "pronunciation"];

function value(v: number | null, show: (n: number) => string): string {
  return v === null ? t.notMeasured : show(v);
}

function ReplayClip({ clip, url }: { clip: PronunciationReplay; url: string }) {
  const player = useRef<HTMLAudioElement>(null);
  const recording = useRef<string | null>(null);
  const request = useRef<AbortController | null>(null);
  const [failed, setFailed] = useState(false);
  const [word, setWord] = useState(
    clip.word.replace(/^[^a-z]+|[^a-z]+$/gi, ""),
  );
  const practiceWord = /^[a-z][a-z'-]{0,39}$/i.test(word.trim())
    ? word.trim()
    : "";
  const time = t.pronunciationReplayTime(clip.start, clip.end);
  const label = `${t.partQuestion(clip.part)} · ${time}`;

  useEffect(() => {
    const audio = player.current;
    return () => {
      request.current?.abort();
      audio?.pause();
      if (recording.current) URL.revokeObjectURL(recording.current);
    };
  }, []);

  async function play() {
    const audio = player.current;
    if (!audio || request.current) return;
    const controller = new AbortController();
    request.current = controller;
    setFailed(false);
    try {
      if (!recording.current) {
        const response = await fetch(url, { signal: controller.signal });
        if (!response.ok) throw new Error("Audio unavailable");
        const decoder = new OfflineAudioContext(1, 1, RATE);
        const decoded = await decoder.decodeAudioData(
          await response.arrayBuffer(),
        );
        const samples = decoded
          .getChannelData(0)
          .subarray(
            Math.round(clip.start * decoded.sampleRate),
            Math.round(clip.end * decoded.sampleRate),
          );
        if (controller.signal.aborted) return;
        recording.current = URL.createObjectURL(
          new Blob([encodeWav(samples, decoded.sampleRate)], {
            type: "audio/wav",
          }),
        );
        audio.src = recording.current;
      }
      audio.currentTime = 0;
      await audio.play();
    } catch {
      if (!controller.signal.aborted) setFailed(true);
    } finally {
      request.current = null;
    }
  }

  return (
    <li>
      <p>
        {t.pronunciationReplayWord} <span lang="en">“{clip.word}”</span>
      </p>
      <button
        type="button"
        className="en-button ghost small"
        onClick={() => void play()}
      >
        {t.pronunciationReplayAudio(label)}
      </button>
      <audio ref={player} preload="none" />
      <p>
        <label>
          {t.pronunciationTrial.word}{" "}
          <input
            value={word}
            onChange={(e) => setWord(e.target.value)}
            maxLength={40}
          />
        </label>{" "}
        {practiceWord && (
          <Link href={{ pathname: "/tu-dien", query: { word: practiceWord } }}>
            {t.pronunciationTrial.practise}
          </Link>
        )}
      </p>
      {failed && (
        <p role="status" className="en-muted small">
          {t.pronunciationReplayFailed}
        </p>
      )}
    </li>
  );
}

/** The four IELTS criteria of a finished test as plain numbers, each with examples and a button to
 *  practise the weakest answer (specs/speaking/step-5.8.md). Never a band; no colour judges a number. */
export function CriteriaPanel({
  criteria,
  onGo,
  onPractice,
  busy,
  pronunciationReplay,
  audioUrl,
  pronunciationSummary,
}: {
  criteria: Criteria;
  /** Scrolls to an answer on the page. */
  onGo: (answerId: string) => void;
  /** Starts guided practice on a question. */
  onPractice: (questionId: string) => void;
  busy: boolean;
  pronunciationReplay: PronunciationReplay[] | null;
  audioUrl: (answerId: string) => string;
  pronunciationSummary?: ReactNode;
}) {
  const [tab, setTab] = useState<Tab>(
    criteria.answers > 0 ? "fluency" : "pronunciation",
  );
  const tabs = criteria.answers > 0 ? TABS : (["pronunciation"] as const);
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
        {tabs.map((k) => (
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
        <div data-testid="criteria-pronunciation">
          {pronunciationSummary}
          {pronunciationReplay === null ? (
            <p>{t.pronunciationText}</p>
          ) : (
            <>
              <p>{t.pronunciationReplayIntro}</p>
              {pronunciationReplay.length === 0 ? (
                <p className="en-muted small">{t.pronunciationReplayEmpty}</p>
              ) : (
                <ul>
                  {pronunciationReplay.map((clip) => (
                    <ReplayClip
                      key={clip.answerId}
                      clip={clip}
                      url={audioUrl(clip.answerId)}
                    />
                  ))}
                </ul>
              )}
            </>
          )}
          <p>
            <Link href="/phat-am">{t.pronunciationLink}</Link>
          </p>
        </div>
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
