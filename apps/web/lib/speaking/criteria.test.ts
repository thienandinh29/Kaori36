import { describe, expect, it } from "vitest";
import { DataError } from "@/lib/decode";
import { parseCriteria, parseTrend } from "./criteria";

const numbers = {
  answers: 3,
  checked_answers: 2,
  words: 150,
  speaking_seconds: 80,
  fluency: {
    speech_rate: 112.5,
    pauses_inside_per_minute: 4.5,
    pauses_between_per_minute: 1.5,
    long_pauses: 1,
    fillers_per_100_words: 3.3,
    repeats_per_100_words: null,
    longest_run_words: 14,
  },
  vocabulary: {
    mtld: 41.5,
    beyond_b1_share: 0.12,
    unknown_share: 0.02,
    words: 120,
  },
  grammar: {
    hints_per_100_words: 2.5,
    endings_per_100_words: null,
    words: 120,
  },
};
const example = {
  id: "a1",
  question_id: "p1-1-1",
  part: 1,
  text: "Do you work?",
  detail: "5 lần ngắt",
};
const criteria = {
  ...numbers,
  pronunciation: null,
  examples: { fluency: [example], vocabulary: [], grammar: [example] },
  weakest: {
    fluency: example,
    vocabulary: null,
    grammar: null,
    pronunciation: null,
  },
};

describe("the criteria of a sitting", () => {
  it("reads every number in its own unit, null as null (not zero), and the examples", () => {
    const c = parseCriteria(criteria);
    expect(c?.fluency.speech_rate).toBe(112.5);
    expect(c?.fluency.repeats_per_100_words).toBeNull();
    expect(c?.grammar.endings_per_100_words).toBeNull();
    expect(c?.vocabulary.mtld).toBe(41.5);
    expect(c?.examples.fluency[0]).toEqual(example);
    expect(c?.examples.vocabulary).toEqual([]);
    expect(c?.weakest.fluency?.question_id).toBe("p1-1-1");
    expect(c?.weakest.vocabulary).toBeNull();
    expect(Object.keys(c ?? {}).some((k) => /band|score|grade/i.test(k))).toBe(
      false,
    );
  });

  it("reads a result without criteria as none", () => {
    expect(parseCriteria(undefined)).toBeNull();
    expect(parseCriteria(null)).toBeNull();
  });

  it("refuses a part that is not 1 to 3 and a negative number", () => {
    const bad = {
      ...criteria,
      examples: { ...criteria.examples, fluency: [{ ...example, part: 4 }] },
    };
    expect(() => parseCriteria(bad)).toThrow(DataError);
    expect(() =>
      parseCriteria({
        ...criteria,
        fluency: { ...numbers.fluency, speech_rate: -1 },
      }),
    ).toThrow(DataError);
  });
});

describe("the trend", () => {
  it("reads the sittings' numbers and the rater's own criterion bands", () => {
    const t = parseTrend({
      sittings: [
        {
          ...numbers,
          id: "s1",
          title: "Home",
          started_at: "2026-12-01T09:00:00+00:00",
        },
      ],
      rated: [
        {
          taken_on: "2026-12-02",
          paper: "Mock 1",
          marked_by: "trained_rater",
          band: 6,
          criteria: { fc: 6, lr: 6, gra: 5, p: 6 },
        },
      ],
    });
    expect(t.sittings[0]?.fluency.pauses_inside_per_minute).toBe(4.5);
    expect(t.rated[0]).toMatchObject({
      band: 6,
      criteria: { fc: 6, lr: 6, gra: 5, p: 6 },
    });
    expect(parseTrend({ sittings: [], rated: [] })).toEqual({
      sittings: [],
      rated: [],
    });
    expect(() => parseTrend({ sittings: 1, rated: [] })).toThrow(DataError);
  });
});
