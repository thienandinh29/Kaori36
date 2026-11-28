"use client";
import type { TimedWord } from "@/lib/speaking/exam";
import { activeWord, pieces, type Mark } from "@/lib/speaking/inline";
import { vi } from "@/messages/vi";

const t = vi.english.speakingTest;

/** The transcript as a sentence with the hints in it (specs/speaking/step-5.7.md). A mark is a
 *  suggestion: the words struck and the suggestion beside them; an ending only underlined; a repeat
 *  dotted. Never a score. */
export function InlineText({
  words,
  marks,
  now,
  onPlay,
}: {
  words: readonly TimedWord[];
  marks: readonly Mark[];
  /** Where the recording is playing, in seconds: that word lights up. */
  now?: number | null;
  /** Plays the recording between two moments; absent when the audio is gone. */
  onPlay?: (from: number, to: number) => void;
}) {
  const out = pieces(words, marks);
  const lit = activeWord(words, now ?? null);
  return (
    <>
      <p lang="en" className="nt-inline" data-testid="inline-text">
        {out.map((p, i) => {
          const gap = i === 0 ? null : " ";
          if (p.type === "word")
            return (
              <span key={i}>
                {gap}
                <span className={lit === p.index ? "nt-now" : undefined}>
                  {p.text}
                </span>
              </span>
            );
          const m = p.mark;
          const play = onPlay
            ? () => onPlay(words[m.from]!.start, words[m.to]!.end)
            : undefined;
          const body =
            m.kind === "change" ? (
              <>
                <del>{p.text}</del>
                {m.replacement ? <ins> {m.replacement}</ins> : null}
              </>
            ) : m.kind === "ending" ? (
              <>
                {p.text}
                {m.replacement ? <small> → {m.replacement}</small> : null}
              </>
            ) : (
              p.text
            );
          const on = lit !== null && lit >= m.from && lit <= m.to;
          const cls = `nt-mark nt-mark-${m.kind}${on ? " nt-now" : ""}`;
          return (
            <span key={i}>
              {gap}
              {play ? (
                <button
                  type="button"
                  className={cls}
                  title={m.note}
                  onClick={play}
                >
                  {body}
                </button>
              ) : (
                <span className={cls} title={m.note}>
                  {body}
                </span>
              )}
            </span>
          );
        })}
      </p>
      {marks.length > 0 && (
        <p className="en-muted small" data-testid="inline-legend">
          {t.inlineLegend}
        </p>
      )}
    </>
  );
}
