import { describe, expect, it } from "vitest";
import { parsePronunciationTrial } from "./pronunciation-trial";

const fixture = {
  available: true,
  consent: "speaking-pronunciation-trial-v1",
  average: 0,
  recorded: 3,
  scored: 1,
  words: 4,
  transcribed_words: 12,
  phones: 10,
  answers: [{ id: "a", eligible: false, status: "done" }],
};

describe("parsePronunciationTrial", () => {
  it("keeps zero distinct from an unmeasured answer and shows coverage", () => {
    expect(parsePronunciationTrial(fixture)).toMatchObject({
      average: 0,
      recorded: 3,
      scored: 1,
      transcribedWords: 12,
    });
    expect(
      parsePronunciationTrial({ ...fixture, average: null }).average,
    ).toBeNull();
  });

  it("rejects out-of-range measurements and unknown status values", () => {
    expect(() =>
      parsePronunciationTrial({ ...fixture, average: 101 }),
    ).toThrow();
    expect(() =>
      parsePronunciationTrial({
        ...fixture,
        answers: [{ id: "a", eligible: true, status: "other" }],
      }),
    ).toThrow();
  });
});
