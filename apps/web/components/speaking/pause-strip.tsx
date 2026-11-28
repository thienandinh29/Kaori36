"use client";
import type { Measures } from "@/lib/speaking/exam";
import { vi } from "@/messages/vi";

const t = vi.english.speakingTest;
const WIDTH = 1000;
const HEIGHT = 36;

/** Where you spoke and where you paused, drawn from the same pauses step 5.2 counts: no verdict
 *  (specs/speaking/step-5.7.md). Shown only for an answer measured with its timeline. */
export function PauseStrip({
  measures,
  onPlay,
}: {
  measures: Measures;
  onPlay?: (from: number, to: number) => void;
}) {
  const runs = measures.timeline;
  if (runs.length === 0) return null;
  const last = runs[runs.length - 1]![1];
  const total = Math.max(measures.recording_seconds ?? 0, last, 0.1);
  const x = (s: number) => (s / total) * WIDTH;
  return (
    <div className="nt-pause" data-testid="pause-strip">
      <p className="en-muted small">
        <strong>{t.pauseTitle}</strong>
      </p>
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        preserveAspectRatio="none"
        role="img"
        aria-label={t.pauseAria(measures.pause_marks.length, total)}
        className={onPlay ? "nt-pause-svg is-playable" : "nt-pause-svg"}
        onClick={(e) => {
          if (!onPlay) return;
          const box = e.currentTarget.getBoundingClientRect();
          if (box.width <= 0) return;
          const at = ((e.clientX - box.left) / box.width) * total;
          onPlay(Math.max(0, at), Math.min(total, at + 4));
        }}
      >
        <rect x={0} y={16} width={WIDTH} height={4} className="nt-pause-base" />
        {runs.map(([a, b], i) => (
          <rect
            key={`s${i}`}
            x={x(a)}
            y={6}
            width={Math.max(2, x(b) - x(a))}
            height={24}
            rx={3}
            className="nt-pause-speech"
          />
        ))}
        {measures.pause_marks.map((m, i) => (
          <rect
            key={`p${i}`}
            x={x(m.start)}
            y={4}
            width={Math.max(3, x(m.end) - x(m.start))}
            height={28}
            rx={3}
            className={`nt-pause-mark nt-pause-${m.long ? "long" : m.kind}`}
            data-testid="pause-mark"
          >
            <title>
              {`${
                m.kind === "inside"
                  ? t.pauseInside(m.end - m.start)
                  : t.pauseBetween(m.end - m.start)
              }${m.long ? `, ${t.pauseLongTag}` : ""}`}
            </title>
          </rect>
        ))}
      </svg>
      <p className="en-muted small">{t.pauseLegend}</p>
    </div>
  );
}
