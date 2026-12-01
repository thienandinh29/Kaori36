import { describe, expect, it } from "vitest";
import { DataError } from "@/lib/decode";
import {
  formatTrap,
  parseFlagResult,
  parseItemExplanation,
  parseOptionalTrap,
} from "@/lib/reading/explanation";
import { parseAnswer } from "@/lib/reading/practice";
import { parseTestResult } from "@/lib/reading/test";
import { parsePassageResult } from "@/lib/listening/passages";
import { vi } from "@/messages/vi";

const t = vi.english.readingPractice;

describe("reading explanation decoder and trap formatting (step 4.3g)", () => {
  it("formats T/F/NG pairs, MCQ traps, heading traps, and completion traps in Vietnamese", () => {
    expect(formatTrap("false_for_not_given", t.traps, t.answerNames)).toBe(
      "Nhầm SAI với KHÔNG CÓ THÔNG TIN",
    );
    expect(formatTrap("true_for_false", t.traps, t.answerNames)).toBe(
      "Nhầm ĐÚNG với SAI",
    );
    expect(formatTrap("wrong_part", t.traps, t.answerNames)).toBe(
      "Đúng ở chỗ khác trong bài, không trả lời câu này",
    );
    expect(formatTrap("detail_not_main", t.traps, t.answerNames)).toBe(
      "Chỉ là một chi tiết, không phải ý chính",
    );
    expect(formatTrap("too_many_words", t.traps, t.answerNames)).toBe(
      "Quá số từ cho phép",
    );
    expect(formatTrap("spelling", t.traps, t.answerNames)).toBe("Sai chính tả");
    expect(formatTrap("unknown_trap", t.traps, t.answerNames)).toBeNull();
    expect(formatTrap(null, t.traps, t.answerNames)).toBeNull();
  });

  it("decodes item explanations strictly and allows null/omitted", () => {
    expect(parseItemExplanation(null)).toBeNull();
    expect(parseItemExplanation(undefined)).toBeNull();
    expect(parseOptionalTrap(undefined)).toBeNull();
    expect(parseOptionalTrap("opposite")).toBe("opposite");

    const parsed = parseItemExplanation({
      key: {
        why_vi: "Bài đọc nêu rằng ong ăn mật dự trữ vào mùa đông.",
        quotes: ["In winter they eat stored honey to keep warm."],
      },
      chosen: {
        option: "B. Nectar from flowers",
        trap: "wrong_part",
        why_vi: "Mật hoa là thứ ong thu thập, không phải thức ăn mùa đông.",
        quotes: ["Worker bees collect nectar from flowers."],
      },
      others: [
        {
          option: "C. Pollen",
          trap: null,
          why_vi: "Bài đọc không nói ong ăn phấn hoa vào mùa đông.",
          quotes: [],
        },
      ],
    });
    expect(parsed).toEqual({
      key: {
        whyVi: "Bài đọc nêu rằng ong ăn mật dự trữ vào mùa đông.",
        quotes: ["In winter they eat stored honey to keep warm."],
      },
      chosen: {
        option: "B. Nectar from flowers",
        trap: "wrong_part",
        whyVi: "Mật hoa là thứ ong thu thập, không phải thức ăn mùa đông.",
        quotes: ["Worker bees collect nectar from flowers."],
      },
      others: [
        {
          option: "C. Pollen",
          trap: null,
          whyVi: "Bài đọc không nói ong ăn phấn hoa vào mùa đông.",
          quotes: [],
        },
      ],
    });

    expect(() => parseItemExplanation({ key: "bad", others: [] })).toThrow(
      DataError,
    );
    expect(parseFlagResult({ item_id: "bees-mcq-1", flagged: true })).toEqual({
      itemId: "bees-mcq-1",
      flagged: true,
    });
    expect(() =>
      parseFlagResult({ item_id: "bees-mcq-1", flagged: "yes" }),
    ).toThrow(DataError);
  });

  it("decodes trap and explanation on Reading practice, timed test, and Listening passage results", () => {
    const trace = {
      kind: "bkt_update",
      concept_slug: "reading-detail",
      at: "2026-12-01T09:00:00Z",
      prior: 0.2,
      posterior: 0.1,
      evidence: {},
      rule: "reading.answer",
      rule_vi: "sai",
      alternatives: [],
    };
    const explanation = {
      key: { why_vi: "Đáp án đúng theo bài đọc.", quotes: ["quote one"] },
      chosen: null,
      others: [],
    };
    const ans = parseAnswer({
      correct: false,
      score: 0,
      key: "FALSE",
      evidence: ["quote one"],
      competency: "reading-detail",
      trace,
      trap: "true_for_false",
      explanation,
    });
    expect(ans.trap).toBe("true_for_false");
    expect(ans.explanation?.key.whyVi).toBe("Đáp án đúng theo bài đọc.");

    const testRes = parseTestResult({
      correct: 0,
      total: 1,
      answered: 1,
      over_time: false,
      seconds: 40,
      items: [
        {
          id: "bees-tfng-1",
          answer: "TRUE",
          correct: false,
          key: "FALSE",
          evidence: ["quote one"],
          at_seconds: 15,
          trap: "true_for_false",
          explanation,
        },
      ],
    });
    expect(testRes.items[0]?.trap).toBe("true_for_false");
    expect(testRes.items[0]?.explanation?.key.quotes).toEqual(["quote one"]);

    const passRes = parsePassageResult({
      correct: 0,
      total: 1,
      answered: 1,
      items: [
        {
          id: "bees-tfng-1",
          answer: "TRUE",
          correct: false,
          key: "FALSE",
          evidence: ["quote one"],
          trap: "true_for_false",
          explanation,
        },
      ],
      transcript: "Passage text.",
    });
    expect(passRes.items[0]?.trap).toBe("true_for_false");
    expect(passRes.items[0]?.explanation?.key.whyVi).toBe(
      "Đáp án đúng theo bài đọc.",
    );
  });
});
