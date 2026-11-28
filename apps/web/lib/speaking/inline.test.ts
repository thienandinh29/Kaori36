import { describe, expect, it } from "vitest";
import type { Feedback, Language, TimedWord } from "./exam";
import { buildMarks, pieces, quoteRange, wordRange } from "./inline";

/** "My sister have two cat and I talk to talk to God": one word every half second. */
const WORDS: TimedWord[] = "My sister have two cat and I talk to talk to God"
  .split(" ")
  .map((word, i) => ({ word, start: i * 0.5, end: i * 0.5 + 0.4 }));

function language(
  over: Partial<Extract<Language, { state: "checked" }>> = {},
): Language {
  return {
    state: "checked",
    guard: {
      templates: [],
      template_words: 0,
      repeated_words: 0,
      repeated_sentences: [],
      prompt_overlap: null,
      off_topic: false,
    },
    vocabulary: {
      words: 12,
      mtld: null,
      beyond_b1_share: null,
      unknown_share: null,
      repeated: [],
    },
    repeats: [],
    hints: [],
    ...over,
  };
}

const hint = (
  text: string,
  suggestion: string | null,
  s: number,
  e: number,
  kind = "grammar",
) => ({
  kind: kind as "grammar" | "word" | "ending",
  text,
  suggestion,
  message_en: `msg ${text}`,
  start_s: s,
  end_s: e,
});

function feedback(...points: Feedback["points"]): Feedback {
  return { status: "done", points, failed: null, can_ask: false, consent: "x" };
}

describe("where a hint, a repeat or a quote falls in the words", () => {
  it("finds the words inside a time span, with a small tolerance, and nothing for no span", () => {
    expect(wordRange(WORDS, 1.0, 1.4)).toEqual([2, 2]); // "have"
    expect(wordRange(WORDS, 3.5, 5.4)).toEqual([7, 10]);
    expect(wordRange(WORDS, 0.98, 1.43)).toEqual([2, 2]);
    expect(wordRange(WORDS, 99, 100)).toBeNull();
    expect(wordRange(WORDS, null, 2)).toBeNull();
    expect(wordRange(WORDS, 2, null)).toBeNull();
  });

  it("finds a quote by its words, ignoring case and punctuation", () => {
    expect(quoteRange(WORDS, "two CAT")).toEqual([3, 4]);
    expect(quoteRange(WORDS, "talk to, talk to")).toEqual([7, 10]);
    expect(quoteRange(WORDS, "the moon")).toBeNull();
    expect(quoteRange(WORDS, "   ")).toBeNull();
  });
});

describe("the marks of one answer", () => {
  it("makes a change for a grammar hint, an ending apart, and a muted repeat", () => {
    const marks = buildMarks(
      WORDS,
      language({
        hints: [
          hint("have", "has", 1.0, 1.4),
          hint("cat", "cats", 2.0, 2.4, "ending"),
        ],
        repeats: [{ text: "talk to", start_s: 3.5, end_s: 5.4 }],
      }),
      null,
    );
    expect(
      marks.map((m) => [m.from, m.to, m.kind, m.replacement, m.source]),
    ).toEqual([
      [2, 2, "change", "has", "tool"],
      [4, 4, "ending", "cats", "tool"],
      [7, 10, "repeat", null, "repeat"],
    ]);
  });

  it("puts an AI issue in place with its better way, and leaves strengths and issues without one", () => {
    const marks = buildMarks(
      WORDS,
      null,
      feedback(
        {
          kind: "issue",
          area: "vocabulary",
          point_vi: "x",
          quote: "I talk to",
          better: "I speak with",
        },
        {
          kind: "strength",
          area: "answer",
          point_vi: "y",
          quote: "My sister",
          better: null,
        },
        {
          kind: "issue",
          area: "linking",
          point_vi: "z",
          quote: "and I",
          better: null,
        },
        {
          kind: "issue",
          area: "grammar",
          point_vi: "w",
          quote: "not there",
          better: "q",
        },
      ),
    );
    expect(marks).toHaveLength(1);
    expect(marks[0]).toMatchObject({
      from: 6,
      to: 8,
      replacement: "I speak with",
      source: "ai",
    });
  });

  it("lets the tool's hint win over an AI point on the same words, and a repeat give way to both", () => {
    const marks = buildMarks(
      WORDS,
      language({
        hints: [hint("have", "has", 1.0, 1.4)],
        repeats: [{ text: "talk to", start_s: 3.5, end_s: 5.4 }],
      }),
      feedback(
        {
          kind: "issue",
          area: "grammar",
          point_vi: "a",
          quote: "sister have two",
          better: "sister has two",
        },
        {
          kind: "issue",
          area: "vocabulary",
          point_vi: "b",
          quote: "talk to talk to God",
          better: "talk to God",
        },
      ),
    );
    // the AI's "sister have two" overlaps the hint on "have": dropped; the AI's second point
    // covers the repeat: it takes the repeat's place
    expect(marks.map((m) => [m.from, m.to, m.source])).toEqual([
      [2, 2, "tool"],
      [7, 11, "ai"],
    ]);
  });

  it("makes no marks for an answer that was not checked, was short, or has no feedback", () => {
    expect(buildMarks(WORDS, null, null)).toEqual([]);
    expect(buildMarks(WORDS, { state: "short" }, null)).toEqual([]);
    expect(buildMarks(WORDS, language({ hints: null }), null)).toEqual([]);
    expect(
      buildMarks(WORDS, null, {
        status: "queued",
        points: [],
        failed: null,
        can_ask: false,
        consent: "x",
      }),
    ).toEqual([]);
  });

  it("skips a hint that has no time to place it by", () => {
    const h = hint("have", "has", 1.0, 1.4);
    expect(
      buildMarks(
        WORDS,
        language({ hints: [{ ...h, start_s: null, end_s: null }] }),
        null,
      ),
    ).toEqual([]);
  });
});

describe("the sentence with its marks", () => {
  it("lists every word, each mark standing for the words it covers", () => {
    const marks = buildMarks(
      WORDS,
      language({
        hints: [hint("have", "has", 1.0, 1.4)],
        repeats: [{ text: "talk to", start_s: 3.5, end_s: 5.4 }],
      }),
      null,
    );
    const out = pieces(WORDS, marks);
    expect(out.map((p) => p.text).join(" ")).toBe(
      WORDS.map((w) => w.word).join(" "),
    );
    expect(out.filter((p) => p.type === "mark").map((p) => p.text)).toEqual([
      "have",
      "talk to talk to",
    ]);
    expect(pieces(WORDS, [])).toHaveLength(WORDS.length);
    expect(pieces([], [])).toEqual([]);
  });
});
