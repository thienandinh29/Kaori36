// Learner-facing explanations and trap codes for bank Reading/Listening answers (step 4.3g, CP4b).
import { DataError, record, string } from "@/lib/decode";

export interface KeyExplanation {
  whyVi: string;
  quotes: string[];
}

export interface WrongPartExplanation {
  option: string;
  trap: string | null;
  whyVi: string;
  quotes: string[];
}

export interface ItemExplanation {
  key: KeyExplanation;
  chosen: WrongPartExplanation | null;
  others: WrongPartExplanation[];
}

export interface ExplanationFlagResult {
  itemId: string;
  flagged: boolean;
}

function list(v: unknown): unknown[] {
  if (!Array.isArray(v)) throw new DataError("contract");
  return v;
}

export function parseOptionalTrap(v: unknown): string | null {
  if (v === null || v === undefined) return null;
  return string(v);
}

function parseWrongPart(value: unknown): WrongPartExplanation {
  const r = record(value);
  return {
    option: string(r.option),
    trap: parseOptionalTrap(r.trap),
    whyVi: string(r.why_vi),
    quotes: list(r.quotes).map(string),
  };
}

export function parseItemExplanation(value: unknown): ItemExplanation | null {
  if (value === null || value === undefined) return null;
  const r = record(value);
  const k = record(r.key);
  return {
    key: {
      whyVi: string(k.why_vi),
      quotes: list(k.quotes).map(string),
    },
    chosen:
      r.chosen === null || r.chosen === undefined
        ? null
        : parseWrongPart(r.chosen),
    others: list(r.others).map(parseWrongPart),
  };
}

export function parseFlagResult(value: unknown): ExplanationFlagResult {
  const r = record(value);
  if (typeof r.flagged !== "boolean") throw new DataError("contract");
  return { itemId: string(r.item_id), flagged: r.flagged };
}

/** A closed trap code (or T/F/NG pair like `false_for_not_given`) in the learner's language. */
export function formatTrap(
  code: string | null,
  traps: Record<string, string>,
  answers: Record<string, string>,
): string | null {
  if (!code) return null;
  if (code.includes("_for_")) {
    const [chosen, key] = code.split("_for_");
    const c = chosen ? answers[chosen] : undefined;
    const k = key ? answers[key] : undefined;
    if (c && k && traps.pair)
      return traps.pair.replace("{chosen}", c).replace("{key}", k);
    return null;
  }
  return traps[code] ?? null;
}
