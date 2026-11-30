// Writing helpers (specs/writing/step-2.1.md), pure and unit-tested.
import type { KeyValueStore } from "./learner";
import type { EssayStatus } from "./types";

/** The notice version the learner accepts; the API refuses any other (app/services/writing.py). */
export const CONSENT = "writing-v1";
export const CONSENT_KEY = "nodetrail_writing_consent";
export const MAX_CHARS = 12000;
export const TASK_MIN_WORDS = { 1: 150, 2: 250 } as const;

// The same rules as the API (`app/writing/analysis.py`), so live counts and rewrite indexes match.
const WORD = /[A-Za-z0-9][A-Za-z0-9'’-]*/g;
const HAS_WORD = /[A-Za-z0-9]/;
const BLANK_LINE = /\r?\n(?:[ \t]*\r?\n)+/;
const LINE_BREAK = /\r?\n/g;
const SENTENCE_CLOSE = /[.!?]["\u201d\u2019')\]]*$/;

export function countWords(text: string): number {
  return text.normalize("NFC").match(WORD)?.length ?? 0;
}

/** Paragraphs as the API splits them: blank lines first, else single newlines after sentence end. */
export function paragraphsOf(text: string): string[] {
  const trimmed = text.trim();
  if (!HAS_WORD.test(trimmed)) return [];
  if (BLANK_LINE.test(trimmed)) {
    return trimmed
      .split(BLANK_LINE)
      .map((p) => p.trim())
      .filter((p) => HAS_WORD.test(p));
  }
  if (!trimmed.includes("\n") && !trimmed.includes("\r")) return [trimmed];
  const spans: [number, number][] = [];
  let pos = 0;
  for (const m of trimmed.matchAll(LINE_BREAK)) {
    const start = m.index ?? 0;
    spans.push([pos, start]);
    pos = start + m[0].length;
  }
  spans.push([pos, trimmed.length]);
  const groups: [number, number][] = [];
  for (const [start, end] of spans) {
    const line = trimmed.slice(start, end).trim();
    if (!HAS_WORD.test(line)) continue;
    if (groups.length === 0) {
      groups.push([start, end]);
      continue;
    }
    const prev = groups[groups.length - 1]!;
    if (SENTENCE_CLOSE.test(trimmed.slice(prev[0], prev[1]).trimEnd())) {
      groups.push([start, end]);
    } else {
      prev[1] = end;
    }
  }
  return groups.map(([s, e]) => trimmed.slice(s, e).trim());
}

export function consentGiven(store: KeyValueStore | null): boolean {
  try {
    return store?.getItem(CONSENT_KEY) === CONSENT;
  } catch {
    return false;
  }
}

export function rememberConsent(store: KeyValueStore | null): void {
  try {
    store?.setItem(CONSENT_KEY, CONSENT);
  } catch {
    // asked again next time
  }
}

/** Whether the essay page should keep asking the API for a result. */
export function stillWorking(status: EssayStatus): boolean {
  return status === "queued" || status === "analysing";
}

export function canSubmit(text: string, consent: boolean): boolean {
  const trimmed = text.normalize("NFC").trim();
  return consent && trimmed.length > 0 && trimmed.length <= MAX_CHARS;
}
