import type { Feedback, Language, TimedWord } from "./exam";

/** The transcript as a sentence with the hints in it (specs/speaking/step-5.7.md): pure, no score.
 *  A mark covers words [from, to] (inclusive). Everything here is a suggestion, never a verdict. */
export type MarkKind = "change" | "ending" | "repeat" | "filler";
export interface Mark {
  from: number;
  to: number;
  kind: MarkKind;
  /** the words suggested in place of the marked ones; null for a mark with nothing to put there */
  replacement: string | null;
  /** the explanation shown on hover */
  note: string;
  source: "tool" | "ai" | "repeat" | "filler";
}
export type Piece =
  | { type: "word"; text: string; index: number }
  | { type: "mark"; text: string; mark: Mark };

const TOLERANCE_S = 0.06;
const PRIORITY: Record<Mark["source"], number> = {
  tool: 0,
  ai: 1,
  repeat: 2,
  filler: 3,
};
/** The fillers the recogniser keeps (the same list as the word error rate tool). */
const FILLERS = new Set(["um", "umm", "uh", "uhm", "er", "erm", "hmm", "mm"]);

function norm(word: string): string {
  return word.toLowerCase().replace(/[^\p{L}\p{N}']+/gu, "");
}

/** The words that lie inside a time span, as [first, last] indices; null if none (or no span). */
export function wordRange(
  words: readonly TimedWord[],
  start: number | null,
  end: number | null,
): [number, number] | null {
  if (start === null || end === null) return null;
  let from = -1;
  let to = -1;
  words.forEach((w, i) => {
    if (w.start >= start - TOLERANCE_S && w.end <= end + TOLERANCE_S) {
      if (from < 0) from = i;
      to = i;
    }
  });
  return from < 0 ? null : [from, to];
}

/** Where a quoted phrase sits in the words (case and punctuation ignored); null if it does not. */
export function quoteRange(
  words: readonly TimedWord[],
  quote: string,
): [number, number] | null {
  const wanted = quote.split(/\s+/).map(norm).filter(Boolean);
  if (wanted.length === 0) return null;
  const tokens = words.map((w) => norm(w.word));
  for (let i = 0; i + wanted.length <= tokens.length; i++) {
    if (wanted.every((t, k) => tokens[i + k] === t))
      return [i, i + wanted.length - 1];
  }
  return null;
}

/** Every mark for one answer, none overlapping: a tool's hint beats an AI point on the same words,
 *  and a repeat gives way to both (the AI's points still show in their own list). */
export function buildMarks(
  words: readonly TimedWord[],
  language: Language | null,
  feedback: Feedback | null,
): Mark[] {
  const found: Mark[] = [];
  if (language?.state === "checked") {
    for (const h of language.hints ?? []) {
      const r = wordRange(words, h.start_s, h.end_s);
      if (r === null) continue;
      found.push({
        from: r[0],
        to: r[1],
        kind: h.kind === "ending" ? "ending" : "change",
        replacement: h.suggestion,
        note: h.message_en,
        source: "tool",
      });
    }
    for (const rep of language.repeats) {
      const r = wordRange(words, rep.start_s, rep.end_s);
      if (r === null) continue;
      found.push({
        from: r[0],
        to: r[1],
        kind: "repeat",
        replacement: null,
        note: rep.text,
        source: "repeat",
      });
    }
  }
  if (feedback?.status === "done") {
    for (const p of feedback.points) {
      if (p.kind !== "issue" || p.better === null) continue;
      const r = quoteRange(words, p.quote);
      if (r === null) continue;
      found.push({
        from: r[0],
        to: r[1],
        kind: "change",
        replacement: p.better,
        note: p.point_vi,
        source: "ai",
      });
    }
  }
  // fillers are counted, never corrected: shown neutrally, and only where nothing else is marked
  words.forEach((w, i) => {
    if (FILLERS.has(norm(w.word)))
      found.push({
        from: i,
        to: i,
        kind: "filler",
        replacement: null,
        note: w.word,
        source: "filler",
      });
  });
  const taken: Mark[] = [];
  const ordered = [...found].sort(
    (a, b) => PRIORITY[a.source] - PRIORITY[b.source] || a.from - b.from,
  );
  for (const m of ordered) {
    if (taken.every((t) => m.to < t.from || m.from > t.to)) taken.push(m);
  }
  return taken.sort((a, b) => a.from - b.from);
}

/** The words in order, each mark standing for the words it covers. */
export function pieces(
  words: readonly TimedWord[],
  marks: readonly Mark[],
): Piece[] {
  const out: Piece[] = [];
  let i = 0;
  while (i < words.length) {
    const m = marks.find((x) => x.from === i);
    if (m) {
      out.push({
        type: "mark",
        text: words
          .slice(m.from, m.to + 1)
          .map((w) => w.word)
          .join(" "),
        mark: m,
      });
      i = m.to + 1;
    } else {
      out.push({ type: "word", text: words[i]!.word, index: i });
      i += 1;
    }
  }
  return out;
}

/** The word being spoken at a moment of the recording: the last word that has started, kept lit
 *  through a short gap and dark in a long pause; null before the first word or after the last. */
export function activeWord(
  words: readonly TimedWord[],
  now: number | null,
): number | null {
  if (now === null || words.length === 0 || now < words[0]!.start - 0.05)
    return null;
  let index = -1;
  for (let i = 0; i < words.length; i++) {
    if (words[i]!.start <= now) index = i;
    else break;
  }
  if (index < 0) return null;
  return now <= words[index]!.end + 0.5 ? index : null;
}
