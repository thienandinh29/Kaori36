import { DataError, record } from "@/lib/decode";

const STATUSES = ["queued", "working", "done", "unscored", "failed"] as const;
type Status = (typeof STATUSES)[number];

export interface PronunciationTrial {
  available: boolean;
  consent: string;
  average: number | null;
  recorded: number;
  scored: number;
  words: number;
  transcribedWords: number;
  phones: number;
  answers: { id: string; eligible: boolean; status: Status | null }[];
}

function count(value: unknown): number {
  if (typeof value !== "number" || !Number.isSafeInteger(value) || value < 0)
    throw new DataError("contract");
  return value;
}

export function parsePronunciationTrial(value: unknown): PronunciationTrial {
  const row = record(value);
  const average = row.average;
  if (
    typeof row.consent !== "string" ||
    typeof row.available !== "boolean" ||
    !Array.isArray(row.answers) ||
    (average !== null &&
      (typeof average !== "number" ||
        !Number.isFinite(average) ||
        average < 0 ||
        average > 100))
  )
    throw new DataError("contract");
  return {
    available: row.available,
    consent: row.consent,
    average,
    recorded: count(row.recorded),
    scored: count(row.scored),
    words: count(row.words),
    transcribedWords: count(row.transcribed_words),
    phones: count(row.phones),
    answers: row.answers.map((value: unknown) => {
      const answer = record(value);
      const status = answer.status;
      if (
        typeof answer.id !== "string" ||
        typeof answer.eligible !== "boolean" ||
        (status !== null && !STATUSES.some((s) => s === status))
      )
        throw new DataError("contract");
      return {
        id: answer.id,
        eligible: answer.eligible,
        status: status as Status | null,
      };
    }),
  };
}
