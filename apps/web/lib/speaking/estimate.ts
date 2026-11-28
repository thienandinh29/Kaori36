// The trial band range (specs/speaking/step-5.11.md): strict decoders. A range of 0.5 to 1 band for
// three criteria, never a point, never an overall band, never Pronunciation.
import { DataError, record, string } from "@/lib/decode";

export const ESTIMATE_CRITERIA = ["fc", "lr", "gra"] as const;
export type EstimateCriterion = (typeof ESTIMATE_CRITERIA)[number];
export type EstimateStatus = "none" | "queued" | "working" | "done" | "failed";
const STATES: readonly EstimateStatus[] = [
  "none",
  "queued",
  "working",
  "done",
  "failed",
];

export interface EstimateRange {
  low: number;
  high: number;
  reason: string;
  quotes: { quote: string; question_id: string }[];
}
export interface EstimateComparison {
  tests: number;
  missedOfFirst: number;
  warning: boolean;
  criteria: Record<
    EstimateCriterion,
    {
      n: number;
      inside: number;
      low: number | null;
      high: number | null;
      bias: number | null;
    }
  >;
}
export interface EstimateState {
  status: EstimateStatus;
  failed: string | null;
  canAsk: boolean;
  whyNot: string | null;
  consent: string;
  runsLeft: number;
  latest: {
    runNo: number;
    criteria: Record<EstimateCriterion, EstimateRange | null>;
  } | null;
  earlier: {
    runNo: number;
    ranges: Partial<Record<EstimateCriterion, [number, number]>>;
  }[];
  /** The rater's own bands for this test, when a rater has marked it. */
  rater: { rater: string; bands: Record<string, number> } | null;
  comparison: EstimateComparison | null;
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
function signed(value: unknown): number | null {
  if (value === null || value === undefined) return null;
  if (typeof value !== "number" || !Number.isFinite(value))
    throw new DataError("contract");
  return value;
}
function maybe(value: unknown): string | null {
  return value === null || value === undefined ? null : string(value);
}
function flag(value: unknown): boolean {
  if (typeof value !== "boolean") throw new DataError("contract");
  return value;
}

function range(value: unknown): EstimateRange | null {
  if (value === null || value === undefined) return null;
  const r = record(value);
  const low = num(r.low);
  const high = num(r.high);
  // A point, or an upside-down range, is never shown.
  if (!(high > low)) throw new DataError("contract");
  return {
    low,
    high,
    reason: string(r.reason),
    quotes: list(r.quotes).map((q) => {
      const o = record(q);
      return { quote: string(o.quote), question_id: string(o.question_id) };
    }),
  };
}

function criteriaOf<T>(
  value: unknown,
  read: (v: unknown) => T,
): Record<EstimateCriterion, T> {
  const r = record(value);
  return {
    fc: read(r.fc),
    lr: read(r.lr),
    gra: read(r.gra),
  };
}

export function parseEstimate(value: unknown): EstimateState | null {
  if (value === null || value === undefined) return null;
  const e = record(value);
  const status = string(e.status) as EstimateStatus;
  if (!STATES.includes(status)) throw new DataError("contract");
  let latest: EstimateState["latest"] = null;
  if (e.latest !== null && e.latest !== undefined) {
    const l = record(e.latest);
    latest = { runNo: num(l.run_no), criteria: criteriaOf(l.criteria, range) };
  }
  let rater: EstimateState["rater"] = null;
  if (e.rater !== null && e.rater !== undefined) {
    const r = record(e.rater);
    rater = {
      rater: string(r.rater),
      bands: Object.fromEntries(
        Object.entries(record(r.bands)).map(([k, v]) => [k, num(v)]),
      ),
    };
  }
  let comparison: EstimateComparison | null = null;
  if (e.comparison !== null && e.comparison !== undefined) {
    const c = record(e.comparison);
    comparison = {
      tests: num(c.tests),
      missedOfFirst: num(c.missed_of_first),
      warning: flag(c.warning),
      criteria: criteriaOf(c.criteria, (v) => {
        const o = record(v);
        return {
          n: num(o.n),
          inside: num(o.inside),
          low: maybeNum(o.low),
          high: maybeNum(o.high),
          bias: signed(o.bias),
        };
      }),
    };
  }
  return {
    status,
    failed: maybe(e.failed),
    canAsk: flag(e.can_ask),
    whyNot: maybe(e.why_not),
    consent: string(e.consent),
    runsLeft: num(e.runs_left),
    latest,
    earlier: list(e.earlier).map((x) => {
      const o = record(x);
      const ranges: Partial<Record<EstimateCriterion, [number, number]>> = {};
      for (const [k, v] of Object.entries(record(o.ranges))) {
        const pair = list(v);
        if (pair.length !== 2 || !(k === "fc" || k === "lr" || k === "gra"))
          throw new DataError("contract");
        ranges[k] = [num(pair[0]), num(pair[1])];
      }
      return { runNo: num(o.run_no), ranges };
    }),
    rater,
    comparison,
  };
}

/** "6.0–7.0": the range as the page prints it. */
export function rangeText(low: number, high: number): string {
  return `${low.toFixed(1)}–${high.toFixed(1)}`;
}

/** Whether the rater's whole band lies in the range ("trong khoảng"), or null with no band. */
export function insideRange(
  r: EstimateRange | null,
  band: number | undefined,
): boolean | null {
  if (r === null || band === undefined) return null;
  return r.low <= band && band <= r.high;
}
