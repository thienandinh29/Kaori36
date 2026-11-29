import { describe, expect, it } from "vitest";
import { DataError } from "@/lib/decode";
import { insideRange, parseEstimate, rangeText } from "./estimate";

const range = (low: number, high: number) => ({
  low,
  high,
  reason: "Bạn nói trôi chảy.",
  quotes: [{ quote: "small town near the sea", question_id: "p1-1-1" }],
});
const base = {
  status: "done",
  failed: null,
  can_ask: true,
  why_not: null,
  consent: "speaking-estimate-v1",
  runs_left: 2,
  latest: {
    run_no: 1,
    criteria: { fc: range(6, 7), lr: null, gra: range(5.5, 6.5) },
  },
  earlier: [],
  rater: null,
  comparison: null,
};

describe("the trial range decoders", () => {
  it("reads a result without an estimate as none (a visitor, an older server)", () => {
    expect(parseEstimate(undefined)).toBeNull();
    expect(parseEstimate(null)).toBeNull();
  });

  it("reads ranges, the criteria that were not shown and earlier runs", () => {
    const e = parseEstimate({
      ...base,
      earlier: [{ run_no: 1, ranges: { fc: [5, 6] } }],
    });
    expect(e?.latest?.criteria.fc).toMatchObject({ low: 6, high: 7 });
    expect(e?.latest?.criteria.lr).toBeNull();
    expect(e?.earlier[0]).toEqual({ runNo: 1, ranges: { fc: [5, 6] } });
    expect(e?.canAsk).toBe(true);
  });

  it("refuses a point, an upside-down range and an unknown status", () => {
    const withFc = (r: unknown) => ({
      ...base,
      latest: { run_no: 1, criteria: { fc: r, lr: null, gra: null } },
    });
    expect(() => parseEstimate(withFc(range(6.5, 6.5)))).toThrow(DataError);
    expect(() => parseEstimate(withFc(range(7, 6)))).toThrow(DataError);
    expect(() => parseEstimate({ ...base, status: "maybe" })).toThrow(
      DataError,
    );
    expect(() =>
      parseEstimate({
        ...base,
        earlier: [{ run_no: 1, ranges: { p: [5, 6] } }],
      }),
    ).toThrow(DataError);
  });

  it("reads the rater beside it and the comparison with its warning", () => {
    const crit = { n: 3, inside: 1, low: 0.01, high: 0.9, bias: -0.5 };
    const e = parseEstimate({
      ...base,
      rater: {
        rater: "Cô Lan",
        bands: { fc: 6, lr: 6, gra: 6, p: 6 },
        overall: 6,
      },
      comparison: {
        tests: 3,
        missed_of_first: 2,
        warning: true,
        criteria: { fc: crit, lr: crit, gra: crit },
      },
    });
    expect(e?.rater?.bands.fc).toBe(6);
    expect(e?.comparison).toMatchObject({ warning: true, missedOfFirst: 2 });
    expect(e?.comparison?.criteria.fc.bias).toBe(-0.5);
  });

  it("prints a range with one decimal and says whether the rater's band is inside", () => {
    expect(rangeText(6, 7)).toBe("6.0–7.0");
    const r = parseEstimate(base)?.latest?.criteria.fc ?? null;
    expect(insideRange(r, 7)).toBe(true);
    expect(insideRange(r, 5)).toBe(false);
    expect(insideRange(r, undefined)).toBeNull();
    expect(insideRange(null, 6)).toBeNull();
  });
});
