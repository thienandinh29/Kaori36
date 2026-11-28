import { DataError, record, string } from "@/lib/decode";

/** Step 5.8: the four IELTS criteria of a sitting as plain numbers in their own units. Never a band. */
export interface CriteriaExample {
  id: string;
  question_id: string;
  part: 1 | 2 | 3;
  text: string;
  detail: string;
}
export interface Criteria {
  answers: number;
  checked_answers: number;
  words: number;
  speaking_seconds: number;
  fluency: {
    speech_rate: number | null;
    pauses_inside_per_minute: number | null;
    pauses_between_per_minute: number | null;
    long_pauses: number;
    fillers_per_100_words: number | null;
    repeats_per_100_words: number | null;
    longest_run_words: number;
  };
  vocabulary: {
    mtld: number | null;
    beyond_b1_share: number | null;
    unknown_share: number | null;
    words: number;
  };
  grammar: {
    hints_per_100_words: number | null;
    endings_per_100_words: number | null;
    words: number;
  };
  examples: {
    fluency: CriteriaExample[];
    vocabulary: CriteriaExample[];
    grammar: CriteriaExample[];
  };
  weakest: {
    fluency: CriteriaExample | null;
    vocabulary: CriteriaExample | null;
    grammar: CriteriaExample | null;
  };
}
/** The numbers of one sitting in the trend (no examples, no weakest). */
export type TrendSitting = Omit<Criteria, "examples" | "weakest"> & {
  id: string;
  title: string;
  started_at: string;
};
/** A rater's own criterion bands (entered with the progress CLI): shown as theirs, never computed here. */
export interface Rated {
  taken_on: string;
  paper: string;
  marked_by: string;
  band: number | null;
  criteria: { fc: number; lr: number; gra: number; p: number };
}
export interface Trend {
  sittings: TrendSitting[];
  rated: Rated[];
}

function list(value: unknown): unknown[] {
  if (!Array.isArray(value)) throw new DataError("contract");
  return value;
}
function num(value: unknown): number {
  if (typeof value !== "number" || !Number.isFinite(value) || value < 0)
    throw new DataError("contract");
  return value;
}
function maybeNum(value: unknown): number | null {
  return value === null || value === undefined ? null : num(value);
}
function example(value: unknown): CriteriaExample {
  const e = record(value);
  const part = num(e.part);
  if (part !== 1 && part !== 2 && part !== 3) throw new DataError("contract");
  return {
    id: string(e.id),
    question_id: string(e.question_id),
    part,
    text: string(e.text),
    detail: string(e.detail),
  };
}
function maybeExample(value: unknown): CriteriaExample | null {
  return value === null || value === undefined ? null : example(value);
}

function numbers(c: Record<string, unknown>) {
  const f = record(c.fluency);
  const v = record(c.vocabulary);
  const g = record(c.grammar);
  return {
    answers: num(c.answers),
    checked_answers: num(c.checked_answers),
    words: num(c.words),
    speaking_seconds: num(c.speaking_seconds),
    fluency: {
      speech_rate: maybeNum(f.speech_rate),
      pauses_inside_per_minute: maybeNum(f.pauses_inside_per_minute),
      pauses_between_per_minute: maybeNum(f.pauses_between_per_minute),
      long_pauses: num(f.long_pauses),
      fillers_per_100_words: maybeNum(f.fillers_per_100_words),
      repeats_per_100_words: maybeNum(f.repeats_per_100_words),
      longest_run_words: num(f.longest_run_words),
    },
    vocabulary: {
      mtld: maybeNum(v.mtld),
      beyond_b1_share: maybeNum(v.beyond_b1_share),
      unknown_share: maybeNum(v.unknown_share),
      words: num(v.words),
    },
    grammar: {
      hints_per_100_words: maybeNum(g.hints_per_100_words),
      endings_per_100_words: maybeNum(g.endings_per_100_words),
      words: num(g.words),
    },
  };
}

export function parseCriteria(value: unknown): Criteria | null {
  if (value === null || value === undefined) return null;
  const c = record(value);
  const ex = record(c.examples);
  const w = record(c.weakest);
  return {
    ...numbers(c),
    examples: {
      fluency: list(ex.fluency).map(example),
      vocabulary: list(ex.vocabulary).map(example),
      grammar: list(ex.grammar).map(example),
    },
    weakest: {
      fluency: maybeExample(w.fluency),
      vocabulary: maybeExample(w.vocabulary),
      grammar: maybeExample(w.grammar),
    },
  };
}

export function parseTrend(value: unknown): Trend {
  const t = record(value);
  return {
    sittings: list(t.sittings).map((x) => {
      const s = record(x);
      return {
        ...numbers(s),
        id: string(s.id),
        title: string(s.title),
        started_at: string(s.started_at),
      };
    }),
    rated: list(t.rated).map((x) => {
      const r = record(x);
      const c = record(r.criteria);
      return {
        taken_on: string(r.taken_on),
        paper: string(r.paper),
        marked_by: string(r.marked_by),
        band: maybeNum(r.band),
        criteria: {
          fc: num(c.fc),
          lr: num(c.lr),
          gra: num(c.gra),
          p: num(c.p),
        },
      };
    }),
  };
}
