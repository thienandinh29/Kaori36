"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import { Problem } from "@/components/english/problem";
import { useLearner } from "@/components/english/use-learner";
import { englishClient } from "@/lib/english/client";
import {
  CONSENT,
  type Answered,
  type Language,
  type Measures,
  type Part,
  type Result,
  type Summary,
} from "@/lib/speaking/exam";
import { vi } from "@/messages/vi";
import type { Trend } from "@/lib/speaking/criteria";
import { buildMarks } from "@/lib/speaking/inline";
import { FeedbackBlock } from "./answer-feedback";
import { CriteriaPanel } from "./criteria-panel";
import { PronunciationTrialPanel } from "./pronunciation-trial-panel";
import { makeExaminer } from "./examiner";
import { InlineText } from "./inline-text";
import { PauseStrip } from "./pause-strip";
import { ReportButton, ReportProvider } from "./report-button";
import { EstimatePanel } from "./estimate-panel";
import { RaterReviews } from "./rater-reviews";
import { TrendTable } from "./trend-table";

const t = vi.english.speakingTest;

/** The numbers of one answer, said plainly: counts only, no verdict (step 5.2). */
function MeasuresLine({ m }: { m: Measures }) {
  if (m.words === 0) return null;
  const parts = [
    m.speech_rate === null ? null : t.measuresRate(m.speech_rate),
    t.measuresPauses(
      m.pauses.count,
      m.pauses.between_clauses,
      m.pauses.inside_clause,
      m.pauses.long,
    ),
    t.measuresFillers(m.fillers),
    t.measuresRun(m.longest_run.words, m.longest_run.seconds),
    m.share_of_time === null ? null : t.measuresShare(m.share_of_time),
  ].filter((x): x is string => x !== null);
  return (
    <p className="en-muted small" data-testid="exam-measures">
      {parts.join(" · ")}
      {m.short && <> · {t.measuresShort}</>}
    </p>
  );
}

/** What the checks found in one answer, said as hints: never errors, never a score (step 5.3a). */
function LanguageBlock({
  language,
  onPlay,
}: {
  language: Language;
  /** Plays the answer's recording between two moments; absent when the audio is gone. */
  onPlay?: (from: number, to: number) => void;
}) {
  if (language.state === "short")
    return <p className="en-muted small">{t.languageShort}</p>;
  if (language.state === "failed")
    return <p className="en-muted small">{t.languageFailed}</p>;
  const { guard, vocabulary: v, hints } = language;
  const warnings = [
    guard.templates.length > 0
      ? t.guardTemplates(guard.templates.join("; "))
      : null,
    guard.repeated_words > 0 ? t.guardRepeated(guard.repeated_words) : null,
    guard.off_topic ? t.guardOffTopic : null,
  ].filter((x): x is string => x !== null);
  const vocab = [
    v.mtld === null ? t.vocabTooShort : t.vocabDiversity(v.mtld),
    v.beyond_b1_share === null ? null : t.vocabBeyond(v.beyond_b1_share),
    v.unknown_share === null || v.unknown_share === 0
      ? null
      : t.vocabUnknown(v.unknown_share),
    v.repeated.length > 0
      ? t.vocabRepeated(
          v.repeated.map((r) => `${r.word} (${r.count})`).join(", "),
        )
      : null,
  ].filter((x): x is string => x !== null);
  return (
    <div className="nt-exam-language" data-testid="exam-language">
      {warnings.length > 0 && (
        <div data-testid="exam-guard">
          <p className="en-muted small">
            <strong>{t.languageGuard}</strong>
          </p>
          {warnings.map((w) => (
            <p key={w} className="en-muted small">
              {w}
            </p>
          ))}
        </div>
      )}
      <p className="en-muted small">
        <strong>{t.hintsTitle}</strong>
      </p>
      {hints === null ? (
        <p className="en-muted small">{t.hintsNotChecked}</p>
      ) : hints.length === 0 ? (
        <p className="en-muted small">{t.hintsNone}</p>
      ) : (
        <ul className="nt-exam-hints" data-testid="exam-hints">
          {hints.map((h, i) => (
            <li key={`${h.text}-${i}`}>
              <span lang="en">
                {h.suggestion
                  ? t.hintSuggest(h.text, h.suggestion)
                  : `“${h.text}”`}
              </span>{" "}
              <span className="en-muted small">
                {h.kind === "ending" ? t.hintEnding : h.message_en}
              </span>{" "}
              {h.start_s !== null && h.end_s !== null && onPlay && (
                <button
                  type="button"
                  className="en-button ghost small"
                  onClick={() => onPlay(h.start_s!, h.end_s!)}
                >
                  {t.hintPlay}
                </button>
              )}{" "}
              <ReportButton
                target="hint"
                what={{
                  text: h.text,
                  suggestion: h.suggestion,
                  start_s: h.start_s,
                  end_s: h.end_s,
                }}
              />
            </li>
          ))}
        </ul>
      )}
      {hints !== null && <p className="en-muted small">{t.hintsNote}</p>}
      {language.repeats.length > 0 && (
        <p className="en-muted small" data-testid="exam-repeats">
          <strong>{t.repeatsTitle}:</strong>{" "}
          {t.repeatsCount(language.repeats.length)} ·{" "}
          <span lang="en">
            {language.repeats.map((r) => `“${r.text}”`).join(", ")}
          </span>{" "}
          · {t.repeatsNote}
        </p>
      )}
      <p className="en-muted small" data-testid="exam-vocab">
        <strong>{t.vocabTitle}:</strong> {vocab.join(" · ")}
      </p>
    </div>
  );
}

/** One answer: its recording, transcript, numbers and checks, with the audio the hints can play. */
export function AnswerView({
  answer,
  url,
  onImprove,
  improving,
}: {
  answer: Answered;
  url: string;
  /** Starts guided practice on this very question (a finished test only). */
  onImprove?: () => void;
  improving?: boolean;
}) {
  const audio = useRef<HTMLAudioElement | null>(null);
  // the AI points, once they exist, also go into the sentence (step 5.7)
  const [feedback, setFeedback] = useState(answer.feedback);
  const marks = useMemo(
    () => buildMarks(answer.words, answer.language, feedback),
    [answer.words, answer.language, feedback],
  );
  // the word being spoken lights up in the sentence while the recording plays (step 5.9)
  const [now, setNow] = useState<number | null>(null);
  useEffect(() => {
    const el = audio.current;
    if (!el) return;
    let frame = 0;
    const tick = () => {
      setNow(el.currentTime);
      frame = window.requestAnimationFrame(tick);
    };
    const start = () => {
      window.cancelAnimationFrame(frame);
      frame = window.requestAnimationFrame(tick);
    };
    const stop = () => {
      window.cancelAnimationFrame(frame);
      setNow(el.currentTime > 0 && !el.ended ? el.currentTime : null);
    };
    const seek = () => setNow(el.currentTime);
    el.addEventListener("play", start);
    el.addEventListener("pause", stop);
    el.addEventListener("ended", stop);
    el.addEventListener("seeked", seek);
    return () => {
      window.cancelAnimationFrame(frame);
      el.removeEventListener("play", start);
      el.removeEventListener("pause", stop);
      el.removeEventListener("ended", stop);
      el.removeEventListener("seeked", seek);
    };
  }, [answer.audio]);
  const play = (from: number, to: number) => {
    const el = audio.current;
    if (!el) return;
    el.currentTime = Math.max(0, from - 0.3);
    void el.play();
    window.setTimeout(
      () => el.pause(),
      Math.max(800, (to - from + 0.6) * 1000),
    );
  };
  return (
    <ReportProvider answerId={answer.id} initial={answer.reports}>
      {answer.audio ? (
        <audio ref={audio} controls preload="none" src={url} />
      ) : (
        <p className="en-muted">{t.gone}</p>
      )}
      {answer.transcript === "done" && (
        <div className="nt-exam-transcript">
          <p className="en-muted small">{t.transcript}</p>
          {answer.words.length > 0 ? (
            <InlineText
              words={answer.words}
              marks={marks}
              now={now}
              onPlay={answer.audio ? play : undefined}
            />
          ) : (
            <p lang="en">{answer.text}</p>
          )}
          <p>
            <ReportButton target="transcript" what={{}} />
          </p>
        </div>
      )}
      {answer.measures && (
        <PauseStrip
          measures={answer.measures}
          onPlay={answer.audio ? play : undefined}
        />
      )}
      {answer.measures && <MeasuresLine m={answer.measures} />}
      {answer.language && (
        <LanguageBlock
          language={answer.language}
          onPlay={answer.audio ? play : undefined}
        />
      )}
      {answer.feedback &&
        (answer.feedback.status !== "none" || answer.feedback.can_ask) && (
          <FeedbackBlock
            answerId={answer.id}
            initial={answer.feedback}
            onChange={setFeedback}
          />
        )}
      {answer.transcript === "waiting" && (
        <p className="en-muted small">{t.transcribing}</p>
      )}
      {answer.transcript === "failed" && (
        <p className="en-muted small">{t.transcriptFailed}</p>
      )}
      {onImprove && (
        <p>
          <button
            type="button"
            className="en-button small secondary"
            disabled={improving}
            data-testid="improve-answer"
            onClick={onImprove}
          >
            {improving ? t.improving : t.improve}
          </button>
        </p>
      )}
      <p className="en-muted small">
        {t.seconds(answer.seconds)}
        {answer.problems
          .map((p) => t.problems[p])
          .filter(Boolean)
          .map((p) => ` · ${p}`)
          .join("")}
      </p>
    </ReportProvider>
  );
}

function SummaryBlock({ s }: { s: Summary }) {
  const parts = [
    s.speech_rate === null ? null : t.measuresRate(s.speech_rate),
    s.pauses_per_minute === null
      ? null
      : t.summaryPerMinute(s.pauses_per_minute),
    t.measuresPauses(
      s.between_clauses + s.inside_clause,
      s.between_clauses,
      s.inside_clause,
      s.long,
    ),
    t.measuresFillers(s.fillers),
    t.summaryLine(s.answers, s.words),
  ].filter((x): x is string => x !== null);
  return (
    <div className="nt-exam-transcript" data-testid="exam-summary">
      <p>
        <strong>{t.summaryTitle}</strong>
      </p>
      <p className="en-muted small">{parts.join(" · ")}</p>
      <p className="en-muted small">{t.measuresNote}</p>
    </div>
  );
}

function playOne(url: string, signal: AbortSignal): Promise<void> {
  return new Promise((resolve) => {
    const audio = new Audio(url);
    const done = () => {
      audio.pause();
      signal.removeEventListener("abort", done);
      resolve();
    };
    audio.addEventListener("ended", done, { once: true });
    audio.addEventListener("error", done, { once: true });
    signal.addEventListener("abort", done, { once: true });
    audio.play().catch(done);
  });
}

/** A sitting replayed: each question with the learner's answer; no score, no feedback yet. */
export function ExamResult({ sittingId }: { sittingId: string }) {
  const router = useRouter();
  const { learner, error: learnerError, retry } = useLearner();
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [playing, setPlaying] = useState(false);
  const [improving, setImproving] = useState<string | null>(null);
  const [trend, setTrend] = useState<Trend | null>(null);
  const [flash, setFlash] = useState<string | null>(null);
  const stop = useRef<AbortController | null>(null);

  useEffect(() => {
    if (!learner) return;
    let live = true;
    englishClient()
      .speakingResult(learner, sittingId)
      .then((r) => live && setResult(r))
      .catch((e: unknown) => live && setError(e));
    return () => {
      live = false;
      stop.current?.abort();
    };
  }, [learner, sittingId]);

  useEffect(() => {
    if (!learner) return;
    let live = true;
    englishClient()
      .speakingTrend(learner)
      .then((r) => live && setTrend(r))
      .catch(() => undefined); // the trend is extra: the result stands without it
    return () => {
      live = false;
    };
  }, [learner, sittingId]);

  if (learnerError) return <Problem error={learnerError} onRetry={retry} />;
  if (error) return <Problem error={error} />;
  if (!result || !learner)
    return <p className="en-muted">{vi.english.loading}</p>;
  const client = englishClient();

  async function playAll() {
    const controller = new AbortController();
    stop.current = controller;
    setPlaying(true);
    const examiner = await makeExaminer(1);
    for (const q of result!.questions) {
      if (controller.signal.aborted) break;
      if (!q.answer?.audio) continue;
      await examiner.say(q.text, controller.signal);
      await playOne(
        client.speakingAudioUrl(learner!, q.answer.id),
        controller.signal,
      );
    }
    setPlaying(false);
  }

  async function improve(questionId: string) {
    setImproving(questionId);
    try {
      const made = await client.startSpeakingPractice(learner!, {
        testId: result!.test_id,
        questionId,
        consent: CONSENT,
        keep: result!.keep,
        previousId: null,
      });
      router.push(`/noi/luyen/${made.id}`);
    } catch (e) {
      setError(e);
      setImproving(null);
    }
  }

  function goTo(answerId: string) {
    document
      .getElementById(`answer-${answerId}`)
      ?.scrollIntoView({ behavior: "smooth", block: "center" });
    setFlash(answerId);
    window.setTimeout(() => setFlash(null), 1800);
  }

  async function remove() {
    if (!window.confirm(t.confirmDelete)) return;
    try {
      await client.deleteSpeakingTest(learner!, sittingId);
      router.push("/noi/thi");
    } catch (e) {
      setError(e);
    }
  }

  const parts: Part[] = [1, 2, 3];
  const deleteAt = result.questions.find((q) => q.answer?.delete_after)?.answer
    ?.delete_after;
  return (
    <section className="en-card nt-exam" data-testid="exam-result">
      <h1>{t.resultTitle}</h1>
      <p>
        <strong lang="en">{result.title}</strong> ·{" "}
        {new Date(result.started_at).toLocaleString("vi-VN")}
        {result.finished_at === null && ` · ${t.unfinished}`}
      </p>
      <p className="en-muted">{t.resultIntro}</p>
      {result.summary && <SummaryBlock s={result.summary} />}
      {result.criteria &&
        (result.criteria.answers > 0 ||
          result.pronunciationReplay !== null) && (
          <CriteriaPanel
            criteria={result.criteria}
            onGo={goTo}
            onPractice={(id) => void improve(id)}
            busy={improving !== null}
            pronunciationReplay={result.pronunciationReplay}
            audioUrl={(id) => client.speakingAudioUrl(learner, id)}
            pronunciationSummary={
              result.pronunciationTrial && (
                <PronunciationTrialPanel
                  key={result.id}
                  initial={result.pronunciationTrial}
                  questions={result.questions}
                  learner={learner}
                  sitting={result.id}
                />
              )
            }
          />
        )}
      {result.estimate && result.finished_at !== null && (
        <EstimatePanel sittingId={result.id} initial={result.estimate} />
      )}
      {result.raterReviews.length > 0 && (
        <RaterReviews
          reviews={result.raterReviews}
          questions={result.questions}
        />
      )}
      {result.questions.some((q) => q.answer?.transcript === "done") && (
        <p className="en-muted small">{t.transcriptNote}</p>
      )}
      <p className="en-muted">
        {result.keep
          ? t.keptNote
          : deleteAt &&
            `${t.deleteAt} ${new Date(deleteAt).toLocaleString("vi-VN")}.`}
      </p>
      <div className="nt-actions">
        {playing ? (
          <button
            type="button"
            className="en-button"
            onClick={() => stop.current?.abort()}
          >
            {t.stopPlay}
          </button>
        ) : (
          <button
            type="button"
            className="en-button"
            disabled={!result.questions.some((q) => q.answer?.audio)}
            onClick={() => void playAll()}
          >
            {t.playAll}
          </button>
        )}
        <Link className="en-button secondary" href="/noi/thi">
          {t.again}
        </Link>
      </div>
      {parts.map((part) => (
        <div key={part} className="nt-exam-part">
          <h2>{t.part(part)}</h2>
          {part === 2 && (
            <p lang="en" className="en-muted">
              {result.cue_card.task} {result.cue_card.points.join("; ")};{" "}
              {result.cue_card.explain}
            </p>
          )}
          <ol>
            {result.questions
              .filter((q) => q.part === part)
              .map((q) => (
                <li
                  key={q.id}
                  id={q.answer ? `answer-${q.answer.id}` : undefined}
                  className={
                    q.answer && flash === q.answer.id ? "is-flash" : undefined
                  }
                  data-testid="exam-answer"
                >
                  <p lang="en">{q.text}</p>
                  {q.answer === null ? (
                    <p className="en-muted">{t.notAnswered}</p>
                  ) : (
                    <AnswerView
                      answer={q.answer}
                      url={client.speakingAudioUrl(learner, q.answer.id)}
                      onImprove={() => void improve(q.id)}
                      improving={improving === q.id}
                    />
                  )}
                </li>
              ))}
          </ol>
        </div>
      ))}
      {trend && <TrendTable trend={trend} currentId={result.id} />}
      <div className="nt-actions">
        <button
          type="button"
          className="en-button ghost"
          onClick={() => void remove()}
        >
          {t.delete}
        </button>
        <Link href="/noi/thi">{t.back}</Link>
      </div>
    </section>
  );
}
