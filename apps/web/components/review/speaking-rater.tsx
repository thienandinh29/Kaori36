"use client";
import { useEffect, useRef, useState } from "react";
import {
  CRITERIA,
  reviewClient,
  type Criterion,
  type PortalLabel,
  type RaterAnswer,
  type Segment,
  type SpeakingTestView,
} from "@/lib/review/portal";
import { vi } from "@/messages/vi";

const t = vi.english.reviewPortal.speakingTest;
const MAX_SEGMENTS = 20;
const OVERALL = Array.from({ length: 19 }, (_, i) => i / 2);

/** One answer's recording, fetched with the token header and played from memory. */
function AnswerAudio({
  token,
  batch,
  sitting,
  answer,
}: {
  token: string;
  batch: string;
  sitting: string;
  answer: string;
}) {
  const [src, setSrc] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let url: string | null = null;
    let live = true;
    reviewClient(token)
      .answerAudio(batch, sitting, answer)
      .then((blob) => {
        if (!live) return;
        url = URL.createObjectURL(blob);
        setSrc(url);
      })
      .catch(() => live && setFailed(true));
    return () => {
      live = false;
      if (url) URL.revokeObjectURL(url);
    };
  }, [token, batch, sitting, answer]);
  if (failed)
    return (
      <p className="en-feedback is-wrong">
        {vi.english.reviewPortal.audioFailed}
      </p>
    );
  if (!src) return <p className="en-muted">{vi.english.loading}</p>;
  return <audio src={src} controls preload="none" />;
}

/**
 * A rater marks a kept Speaking test (specs/speaking/step-5.10.md): the four criteria as whole
 * bands, an optional overall band, a short comment and comments on passages selected in the
 * machine transcript. The page shows no measure, hint or AI point.
 */
export function SpeakingRater({
  token,
  batch,
  item,
  busy,
  onSave,
}: {
  token: string;
  batch: string;
  item: SpeakingTestView;
  busy: boolean;
  onSave: (body: PortalLabel) => void;
}) {
  const [bands, setBands] = useState<Partial<Record<Criterion, number>>>({});
  const [overall, setOverall] = useState<string>("");
  const [note, setNote] = useState("");
  const [segments, setSegments] = useState<Segment[]>([]);
  const [warn, setWarn] = useState<string | null>(null);
  const spots = useRef<Record<string, HTMLElement | null>>({});

  const complete = CRITERIA.every((c) => bands[c] !== undefined);
  const commented = segments.every((s) => s.comment.trim() !== "");

  function addSegment(a: RaterAnswer) {
    const box = spots.current[a.id];
    const selection = window.getSelection();
    const quote = selection?.toString().trim() ?? "";
    const inside =
      box !== null &&
      box !== undefined &&
      selection?.anchorNode !== null &&
      selection?.anchorNode !== undefined &&
      box.contains(selection.anchorNode);
    if (
      !inside ||
      quote === "" ||
      !a.transcript?.includes(quote) ||
      quote.length > 300
    ) {
      setWarn(t.noSelection);
      return;
    }
    if (segments.length >= MAX_SEGMENTS) return;
    setWarn(null);
    setSegments([...segments, { answer_id: a.id, quote, comment: "" }]);
    selection?.removeAllRanges();
  }

  function save() {
    if (!complete) {
      setWarn(t.needBands);
      return;
    }
    const body: PortalLabel = {
      bands: bands as Record<Criterion, number>,
      ...(overall === "" ? {} : { overall: Number(overall) }),
      ...(segments.length
        ? {
            segments: segments.map((s) => ({
              ...s,
              comment: s.comment.trim(),
            })),
          }
        : {}),
      ...(note.trim() ? { note: note.trim() } : {}),
    };
    onSave(body);
  }

  return (
    <article data-testid="review-speaking">
      <p className="en-muted">{t.intro}</p>
      {item.answers.map((a) => (
        <section key={a.id} className="nt-rater-answer">
          <h3>
            {t.part} {a.part} · {a.seconds} {t.seconds}
          </h3>
          <p lang="en">
            <strong>{a.question}</strong>
          </p>
          <AnswerAudio
            token={token}
            batch={batch}
            sitting={item.contentId}
            answer={a.id}
          />
          {a.transcript ? (
            <>
              <p
                lang="en"
                className="nt-rater-transcript"
                ref={(el) => {
                  spots.current[a.id] = el;
                }}
              >
                {a.transcript}
              </p>
              <p className="en-muted small">{t.transcriptNote}</p>
              <button
                type="button"
                className="en-button ghost small"
                onClick={() => addSegment(a)}
                disabled={segments.length >= MAX_SEGMENTS}
              >
                {t.addSegment}
              </button>
              <ul className="nt-rater-segments">
                {segments.map((s, i) =>
                  s.answer_id === a.id ? (
                    <li key={i}>
                      <q lang="en">{s.quote}</q>
                      <label>
                        {t.segmentComment}
                        <input
                          type="text"
                          maxLength={300}
                          value={s.comment}
                          onChange={(e) =>
                            setSegments(
                              segments.map((x, j) =>
                                j === i ? { ...x, comment: e.target.value } : x,
                              ),
                            )
                          }
                        />
                      </label>
                      <button
                        type="button"
                        className="en-button ghost small"
                        onClick={() =>
                          setSegments(segments.filter((_, j) => j !== i))
                        }
                      >
                        {t.remove}
                      </button>
                    </li>
                  ) : null,
                )}
              </ul>
            </>
          ) : (
            <p className="en-muted">{t.noTranscript}</p>
          )}
        </section>
      ))}
      <p className="en-muted small">{t.selectHint}</p>
      {warn && (
        <p className="en-feedback is-wrong" role="alert">
          {warn}
        </p>
      )}
      <fieldset className="nt-rater-bands">
        <legend>{t.bandsTitle}</legend>
        {CRITERIA.map((c) => (
          <label key={c}>
            {t.criteria[c]}
            <select
              value={bands[c] ?? ""}
              onChange={(e) =>
                setBands({
                  ...bands,
                  [c]:
                    e.target.value === "" ? undefined : Number(e.target.value),
                })
              }
            >
              <option value="">–</option>
              {Array.from({ length: 10 }, (_, n) => (
                <option key={n} value={n}>
                  {n}
                </option>
              ))}
            </select>
          </label>
        ))}
        <label>
          {t.overall}
          <select value={overall} onChange={(e) => setOverall(e.target.value)}>
            <option value="">{t.overallNone}</option>
            {OVERALL.map((n) => (
              <option key={n} value={n}>
                {n}
              </option>
            ))}
          </select>
        </label>
      </fieldset>
      <label className="nt-review-note">
        {t.comment}
        <input
          type="text"
          maxLength={500}
          value={note}
          onChange={(e) => setNote(e.target.value)}
        />
      </label>
      <div className="nt-actions">
        <button
          type="button"
          className="en-button"
          onClick={save}
          disabled={busy || !commented}
        >
          {t.save}
        </button>
      </div>
    </article>
  );
}
