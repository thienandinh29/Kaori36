import { describe, expect, it } from "vitest";
import { refKey } from "@/components/speaking/report-button";

describe("the key a report is found by", () => {
  it("is the same whatever the order of the keys, with numbers to two places and strings trimmed", () => {
    const a = refKey({
      text: "have",
      suggestion: "has",
      start_s: 1.004,
      end_s: 1.4,
    });
    const b = refKey({
      end_s: 1.4,
      start_s: 1,
      suggestion: "has ",
      text: " have",
    });
    expect(a).toBe(b);
  });

  it("leaves out missing values and anything that is not part of a reference", () => {
    expect(refKey({ text: "have", suggestion: null, junk: "x" })).toBe(
      '{"text":"have"}',
    );
    expect(refKey({})).toBe("{}");
    expect(refKey({ quote: "two cat" })).not.toBe(
      refKey({ quote: "two cats" }),
    );
  });
});
