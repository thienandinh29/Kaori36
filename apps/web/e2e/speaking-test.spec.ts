import { expect, test, type Page } from "@playwright/test";

// The Speaking examiner test (specs/speaking/step-5.4a.md) with Chromium's fake microphone, the timing
// shortened by the test-only speed setting (nodetrail_exam_speed), so a full test takes about half a minute.
const LEARNER =
  process.env.E2E_LEARNER_ID ?? "00000000-0000-4000-8000-0000000e2e01";

async function asLearner(page: Page, id: string | null) {
  await page.addInitScript((value) => {
    if (value) localStorage.setItem("nodetrail_english_learner", value);
    else localStorage.removeItem("nodetrail_english_learner");
    localStorage.setItem("nodetrail_exam_speed", "0.02");
  }, id);
}

test.use({
  launchOptions: {
    args: [
      "--use-fake-ui-for-media-stream",
      "--use-fake-device-for-media-stream",
    ],
  },
  permissions: ["microphone"],
});

test("the owner sits a whole test, replays the answers, then deletes it", async ({
  page,
}) => {
  test.setTimeout(150_000);
  await asLearner(page, LEARNER); // only the owner may record until a privacy review
  await page.goto("/noi/thi");
  const home = page.getByTestId("speaking-test");
  await expect(
    home.getByRole("heading", { name: "Các bài đã thi" }),
  ).toBeVisible();
  const agree = home.getByLabel("Tôi đã đọc và đồng ý");
  if (await agree.count()) await agree.click();

  await home.getByRole("button", { name: "Thử micro (3 giây)" }).click();
  await expect(
    home.getByTestId("mic-check").getByRole("status"),
  ).not.toHaveText("", { timeout: 15_000 });

  await home.getByRole("button", { name: "Bắt đầu thi" }).first().click();
  const exam = page.getByTestId("exam");
  await expect(exam.getByText("Phần 1")).toBeVisible();
  // Nothing is judged while speaking: no score, no hint, only the timer.
  await expect(exam.getByText("Đang ghi", { exact: false })).toBeVisible({
    timeout: 15_000,
  });
  await expect(exam.getByText("điểm", { exact: false })).toHaveCount(0);
  // Part 2 shows the cue card while preparing and speaking.
  await expect(exam.getByTestId("cue-card")).toBeVisible({ timeout: 60_000 });
  await expect(exam.getByText("Phần 3")).toBeVisible({ timeout: 60_000 });

  await page.waitForURL(/\/noi\/thi\/[0-9a-f-]{36}$/, { timeout: 90_000 });
  const result = page.getByTestId("exam-result");
  await expect(
    result.getByRole("heading", { name: "Nghe lại bài thi" }),
  ).toBeVisible();
  const answers = result.getByTestId("exam-answer");
  await expect(answers).toHaveCount(18);
  await expect(result.locator("audio")).toHaveCount(18); // every answer kept for a day
  await expect(
    result.getByText("Bản ghi tự xóa lúc", { exact: false }),
  ).toBeVisible();
  const audio = await page.request.get(
    (await result.locator("audio").first().getAttribute("src"))!,
  );
  expect(audio.headers()["content-type"]).toBe("audio/wav");

  page.once("dialog", (d) => void d.accept());
  await result.getByRole("button", { name: "Xóa bài thi này" }).click();
  await page.waitForURL(/\/noi\/thi$/);
});

test("other learners cannot sit the test yet", async ({ page }) => {
  await asLearner(page, null);
  await page.goto("/noi/thi");
  await expect(
    page.getByText("Ghi âm hiện chỉ mở cho chủ dự án", { exact: false }),
  ).toBeVisible();
  await expect(page.getByRole("button", { name: "Bắt đầu thi" })).toHaveCount(
    0,
  );
});

test("the result page shows the numbers of each answer and of the whole test, never a score (step 5.2)", async ({
  page,
}) => {
  const id = "11111111-1111-4111-8111-111111111111";
  const measures = {
    words: 24,
    speaking_seconds: 10.4,
    short: true,
    speech_rate: 139,
    articulation_rate: 167.1,
    pauses: {
      count: 3,
      per_minute: 17.3,
      between_clauses: 2,
      inside_clause: 1,
      long: 1,
      total_seconds: 4.1,
      longest_seconds: 2.2,
      unplaced: 0,
    },
    fillers: { count: 2 },
    longest_run: { words: 15, seconds: 4.6 },
    asked_seconds: 40,
    share_of_time: 0.26,
  };
  await asLearner(page, LEARNER);
  await page.route(`**/api/backend/speaking/tests/${id}?*`, (route) =>
    route.fulfill({
      json: {
        id,
        test_id: "t01",
        title: "Home, music and a journey",
        keep: false,
        started_at: "2026-11-28T09:00:00+00:00",
        finished_at: "2026-11-28T09:14:00+00:00",
        cue_card: {
          task: "Describe a journey.",
          points: ["a", "b", "c"],
          explain: "and why.",
        },
        part3_theme: "travel",
        questions: [
          {
            id: "p1-1-1",
            part: 1,
            text: "Do you live in a house or an apartment?",
            answer: {
              id: "22222222-2222-4222-8222-222222222222",
              seconds: 12.2,
              problems: [],
              audio: false,
              delete_after: null,
              transcript: "done",
              text: "Um, I live in a flat.",
              words: [],
              measures,
            },
          },
        ],
        summary: {
          answers: 1,
          words: 24,
          speaking_seconds: 10.4,
          speech_rate: 139,
          pauses_per_minute: 17.3,
          between_clauses: 2,
          inside_clause: 1,
          long: 1,
          fillers: 2,
          longest_run_words: 15,
        },
      },
    }),
  );
  await page.goto(`/noi/thi/${id}`);
  const line = page.getByTestId("exam-measures");
  await expect(line).toContainText("139 từ/phút");
  await expect(line).toContainText(
    "3 lần ngắt (2 giữa mệnh đề, 1 trong mệnh đề, 1 dài từ 2 giây)",
  );
  await expect(line).toContainText("2 từ đệm");
  await expect(line).toContainText("đoạn liền dài nhất 15 từ");
  await expect(line).toContainText("Dưới 15 giây nói");
  const summary = page.getByTestId("exam-summary");
  await expect(summary).toContainText("17.3 lần ngắt mỗi phút");
  await expect(summary).toContainText("Máy không biết vì sao bạn ngừng");
  await expect(
    page.getByTestId("exam-result").getByText(/điểm số|band|Band/),
  ).toHaveCount(0);
});

test("the result page shows the memorised-phrase check, the grammar hints with an ending apart, and the vocabulary numbers (step 5.3a)", async ({
  page,
}) => {
  const id = "33333333-3333-4333-8333-333333333333";
  const language = {
    skipped: null,
    guard: {
      templates: ["in this day and age"],
      template_words: 5,
      repeated_words: 0,
      repeated_sentences: [],
      prompt_overlap: 0.4,
      off_topic: false,
    },
    vocabulary: {
      words: 60,
      mtld: 48.2,
      beyond_b1_share: 0.1,
      unknown_share: 0.02,
      repeated: [{ word: "people", count: 4 }],
    },
    repeats: [{ text: "for much", start_s: 3.1, end_s: 4.2 }],
    hints: [
      {
        kind: "ending",
        text: "cat",
        suggestion: "cats",
        message_en: "m",
        start_s: 2.2,
        end_s: 2.8,
      },
      {
        kind: "grammar",
        text: "have",
        suggestion: "has",
        message_en: "Use has.",
        start_s: 1.7,
        end_s: 2.0,
      },
    ],
  };
  await asLearner(page, LEARNER);
  await page.route(`**/api/backend/speaking/tests/${id}?*`, (route) =>
    route.fulfill({
      json: {
        id,
        test_id: "t01",
        title: "Home, music and a journey",
        keep: false,
        started_at: "2026-11-28T09:00:00+00:00",
        finished_at: "2026-11-28T09:14:00+00:00",
        cue_card: {
          task: "Describe a journey.",
          points: ["a", "b", "c"],
          explain: "and why.",
        },
        part3_theme: "travel",
        questions: [
          {
            id: "p1-1-1",
            part: 1,
            text: "Do you live in a house or an apartment?",
            answer: {
              id: "44444444-4444-4444-8444-444444444444",
              seconds: 20,
              problems: [],
              audio: true,
              delete_after: null,
              transcript: "done",
              text: "Um, my sister have two cat.",
              words: [],
              measures: null,
              language,
            },
          },
          {
            id: "p1-1-2",
            part: 1,
            text: "What do you like most about the place where you live?",
            answer: {
              id: "55555555-5555-4555-8555-555555555555",
              seconds: 6,
              problems: [],
              audio: true,
              delete_after: null,
              transcript: "done",
              text: "It is quiet.",
              words: [],
              measures: null,
              language: { skipped: "short" },
            },
          },
        ],
        summary: null,
      },
    }),
  );
  await page.goto(`/noi/thi/${id}`);
  const guard = page.getByTestId("exam-guard");
  await expect(guard).toContainText("in this day and age");
  const hints = page.getByTestId("exam-hints");
  await expect(hints).toContainText("“have” → “has”");
  await expect(hints).toContainText("có thể thiếu đuôi -s/-ed");
  await expect(
    hints.getByRole("button", { name: "Nghe đoạn này" }),
  ).toHaveCount(2);
  await expect(page.getByText("Gợi ý ngữ pháp (có thể sai)")).toBeVisible();
  await expect(
    page.getByText("Không có gợi ý nào ảnh hưởng đến mức thành thạo"),
  ).toBeVisible();
  // a repeated phrase is counted apart: hesitation, never a grammar hint
  const repeats = page.getByTestId("exam-repeats");
  await expect(repeats).toContainText("1 lần");
  await expect(repeats).toContainText("“for much”");
  await expect(hints).not.toContainText("for much");
  const vocab = page.getByTestId("exam-vocab");
  await expect(vocab).toContainText("đa dạng từ (MTLD) 48");
  await expect(vocab).toContainText("10% từ trên B1");
  await expect(vocab).toContainText("people (4)");
  await expect(page.getByText("Câu trả lời dưới 15 giây nói")).toBeVisible();
  await expect(
    page.getByTestId("exam-result").getByText(/điểm số|band|Band/),
  ).toHaveCount(0);
});

test("an answer's AI feedback: the notice first, then checked points with their quotes, no score (step 5.3b)", async ({
  page,
}) => {
  const id = "77777777-7777-4777-8777-777777777771";
  const answer = "88888888-8888-4888-8888-888888888881";
  let asked = 0;
  let polls = 0;
  const base = {
    consent: "speaking-feedback-v1",
    failed: null,
  };
  await asLearner(page, LEARNER);
  await page.route(`**/api/backend/speaking/tests/${id}?*`, (route) =>
    route.fulfill({
      json: {
        id,
        test_id: "t01",
        title: "Home, music and a journey",
        keep: false,
        started_at: "2026-11-28T09:00:00+00:00",
        finished_at: "2026-11-28T09:14:00+00:00",
        cue_card: {
          task: "Describe a journey.",
          points: ["a", "b", "c"],
          explain: "and why.",
        },
        part3_theme: "travel",
        questions: [
          {
            id: "p1-1-1",
            part: 1,
            text: "Do you live in a city?",
            answer: {
              id: answer,
              seconds: 24,
              problems: [],
              audio: false,
              delete_after: null,
              transcript: "done",
              text: "I think the city is very crowded because it is cheap.",
              words: [],
              measures: null,
              language: null,
              feedback: { ...base, status: "none", points: [], can_ask: true },
            },
          },
        ],
        summary: null,
      },
    }),
  );
  await page.route(
    `**/api/backend/speaking/answers/${answer}/feedback?*`,
    async (route) => {
      if (route.request().method() === "POST") {
        asked += 1;
        expect(route.request().postDataJSON()).toEqual({
          consent: "speaking-feedback-v1",
        });
        return route.fulfill({ status: 202, json: { status: "queued" } });
      }
      polls += 1;
      // the first read after asking says queued, the next says done
      const done = polls > 1;
      return route.fulfill({
        json: {
          ...base,
          status: done ? "done" : "queued",
          can_ask: false,
          points: done
            ? [
                {
                  kind: "issue",
                  area: "vocabulary",
                  point_vi:
                    "Từ này hơi chung chung, có thể chọn từ cụ thể hơn.",
                  quote: "the city is very crowded",
                  better: "the city is packed",
                },
                {
                  kind: "strength",
                  area: "answer",
                  point_vi: "Bạn đã đưa ra một lý do rõ ràng.",
                  quote: "because it is cheap",
                  better: null,
                },
              ]
            : [],
        },
      });
    },
  );
  await page.goto(`/noi/thi/${id}`);
  await page.getByRole("button", { name: "Nhận xét bằng AI" }).click();
  await expect(page.getByText("Bản nháp", { exact: false })).toBeVisible();
  const send = page.getByRole("button", { name: "Gửi và nhận nhận xét" });
  await expect(send).toBeDisabled(); // nothing is sent before the notice is ticked
  expect(asked).toBe(0);
  await page.getByLabel("Tôi đã đọc và đồng ý gửi bản chép này").check();
  await send.click();
  const block = page.getByTestId("speaking-feedback");
  await expect(block).toBeVisible({ timeout: 15_000 });
  await expect(block).toContainText("“the city is very crowded”");
  await expect(block).toContainText("the city is packed");
  await expect(block).toContainText("Gợi ý từ AI");
  await expect(block).not.toContainText(/band|điểm số/i);
  expect(asked).toBe(1);
});

test("an answer shows your sentence with the hints in it, a pause strip, and a button to practise it again (step 5.7)", async ({
  page,
}) => {
  const id = "99999999-9999-4999-8999-999999999991";
  const answer = "99999999-9999-4999-8999-999999999992";
  const practice = "99999999-9999-4999-8999-999999999993";
  const text = "My sister have two cat and I talk to talk to God";
  const words = text.split(" ").map((word, i) => ({
    word,
    start: i * 0.5,
    end: i * 0.5 + 0.4,
  }));
  const language = {
    skipped: null,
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
    repeats: [{ text: "talk to", start_s: 3.5, end_s: 5.4 }],
    hints: [
      {
        kind: "grammar",
        text: "have",
        suggestion: "has",
        message_en: "Use has.",
        start_s: 1.0,
        end_s: 1.4,
      },
      {
        kind: "ending",
        text: "cat",
        suggestion: "cats",
        message_en: "m",
        start_s: 2.0,
        end_s: 2.4,
      },
    ],
  };
  await asLearner(page, LEARNER);
  await page.route(`**/api/backend/speaking/tests/${id}?*`, (route) =>
    route.fulfill({
      json: {
        id,
        test_id: "t01",
        title: "Home, music and a journey",
        keep: false,
        started_at: "2026-11-28T09:00:00+00:00",
        finished_at: "2026-11-28T09:14:00+00:00",
        cue_card: {
          task: "Describe a journey.",
          points: ["a", "b", "c"],
          explain: "and why.",
        },
        part3_theme: "travel",
        questions: [
          {
            id: "p1-1-1",
            part: 1,
            text: "Do you live in a house or an apartment?",
            answer: {
              id: answer,
              seconds: 7,
              problems: [],
              audio: false,
              delete_after: null,
              transcript: "done",
              text,
              words,
              measures: {
                words: 12,
                recording_seconds: 7,
                speaking_seconds: 6,
                short: true,
                speech_rate: 120,
                articulation_rate: 140,
                pauses: {
                  count: 2,
                  per_minute: 20,
                  between_clauses: 1,
                  inside_clause: 1,
                  long: 0,
                  longest_seconds: 0.9,
                },
                fillers: { count: 0 },
                longest_run: { words: 5, seconds: 2.4 },
                asked_seconds: 40,
                share_of_time: 0.15,
                timeline: [
                  [0.1, 2.6],
                  [3.4, 4.5],
                  [5.4, 6.4],
                ],
                pause_marks: [
                  { start: 2.6, end: 3.4, kind: "inside", long: false },
                  { start: 4.5, end: 5.4, kind: "between", long: false },
                ],
              },
              language,
              feedback: null,
            },
          },
        ],
        summary: null,
      },
    }),
  );
  let started: unknown = null;
  await page.route("**/api/backend/speaking/practice?*", async (route) => {
    started = route.request().postDataJSON();
    await route.fulfill({
      json: { id: practice, keep: false, try_no: 1, asked_seconds: 40 },
    });
  });
  await page.goto(`/noi/thi/${id}`);
  const inline = page.getByTestId("inline-text");
  // a grammar hint: the word struck, the suggestion beside it
  await expect(inline.locator("del", { hasText: "have" })).toBeVisible();
  await expect(inline.locator("ins", { hasText: "has" })).toBeVisible();
  // a missing ending is underlined, never struck
  await expect(inline.locator(".nt-mark-ending")).toContainText("cat → cats");
  await expect(inline.locator("del", { hasText: "cat" })).toHaveCount(0);
  // a repeat is muted, never struck
  await expect(inline.locator(".nt-mark-repeat")).toContainText(
    "talk to talk to",
  );
  await expect(inline.locator("del")).toHaveCount(1);
  await expect(page.getByTestId("inline-legend")).toContainText("có thể sai");
  // the pause strip draws the same two pauses the numbers count
  await expect(page.getByTestId("pause-strip")).toBeVisible();
  await expect(page.getByTestId("pause-mark")).toHaveCount(2);
  await expect(page.getByTestId("pause-strip")).not.toContainText(
    /điểm số|band/i,
  );
  // practise this answer again: starts guided practice on that very question
  await page.getByTestId("improve-answer").click();
  await expect(page).toHaveURL(new RegExp(`/noi/luyen/${practice}`));
  expect(started).toMatchObject({
    test_id: "t01",
    question_id: "p1-1-1",
    consent: "speaking-v1",
  });
});

test("a finished test shows the four criteria as plain numbers with examples, practice and the rater's own bands (step 5.8)", async ({
  page,
}) => {
  const id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa1";
  const a1 = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa2";
  const a2 = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa3";
  const practice = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa4";
  const answer = (ident: string, text: string) => ({
    id: ident,
    seconds: 20,
    problems: [],
    audio: false,
    delete_after: null,
    transcript: "done",
    text,
    words: [],
    measures: null,
    language: null,
    feedback: null,
  });
  const example = (
    ident: string,
    qid: string,
    text: string,
    detail: string,
  ) => ({
    id: ident,
    question_id: qid,
    part: 1,
    text,
    detail,
  });
  const numbers = {
    answers: 2,
    checked_answers: 1,
    words: 90,
    speaking_seconds: 50,
    fluency: {
      speech_rate: 108,
      pauses_inside_per_minute: 4.8,
      pauses_between_per_minute: 1.2,
      long_pauses: 1,
      fillers_per_100_words: 3.3,
      repeats_per_100_words: null,
      longest_run_words: 12,
    },
    vocabulary: {
      mtld: null,
      beyond_b1_share: 0.1,
      unknown_share: 0.02,
      words: 40,
    },
    grammar: { hints_per_100_words: 5, endings_per_100_words: 2.5, words: 40 },
  };
  const bytes = 2 * 16_000 * 2;
  const wav = Buffer.alloc(44 + bytes);
  wav.write("RIFF", 0);
  wav.writeUInt32LE(wav.length - 8, 4);
  wav.write("WAVEfmt ", 8);
  wav.writeUInt32LE(16, 16);
  wav.writeUInt16LE(1, 20);
  wav.writeUInt16LE(1, 22);
  wav.writeUInt32LE(16_000, 24);
  wav.writeUInt32LE(32_000, 28);
  wav.writeUInt16LE(2, 32);
  wav.writeUInt16LE(16, 34);
  wav.write("data", 36);
  wav.writeUInt32LE(bytes, 40);
  for (let frame = 8_000; frame < 17_600; frame += 1) {
    wav.writeInt16LE(2_000, 44 + frame * 2);
  }
  await asLearner(page, LEARNER);
  await page.route(`**/api/backend/speaking/answers/${a1}/audio?*`, (route) =>
    route.fulfill({ body: wav, contentType: "audio/wav" }),
  );
  const pronunciationTrial = {
    available: true,
    consent: "speaking-pronunciation-trial-v1",
    average: null,
    recorded: 2,
    scored: 0,
    words: 0,
    transcribed_words: 6,
    phones: 0,
    answers: [
      { id: a1, eligible: true, status: null },
      { id: a2, eligible: false, status: null },
    ],
  };
  let confirmation: unknown = null;
  await page.route(
    `**/api/backend/speaking/tests/${id}/pronunciation-trial?*`,
    async (route) => {
      if (route.request().method() === "POST") {
        confirmation = route.request().postDataJSON();
        await route.fulfill({
          json: {
            ...pronunciationTrial,
            answers: [
              { id: a1, eligible: true, status: "queued" },
              pronunciationTrial.answers[1],
            ],
          },
        });
      } else {
        await route.fulfill({
          json:
            confirmation === null
              ? pronunciationTrial
              : {
                  ...pronunciationTrial,
                  average: 80,
                  scored: 1,
                  words: 2,
                  phones: 7,
                  answers: [
                    { id: a1, eligible: true, status: "done" },
                    pronunciationTrial.answers[1],
                  ],
                },
        });
      }
    },
  );
  await page.route(`**/api/backend/speaking/tests/${id}?*`, (route) =>
    route.fulfill({
      json: {
        id,
        test_id: "t01",
        title: "Home, music and a journey",
        keep: false,
        started_at: "2026-12-03T09:00:00+00:00",
        finished_at: "2026-12-03T09:14:00+00:00",
        cue_card: {
          task: "Describe a journey.",
          points: ["a", "b", "c"],
          explain: "and why.",
        },
        part3_theme: "travel",
        questions: [
          {
            id: "p1-1-1",
            part: 1,
            text: "Do you work or study?",
            answer: { ...answer(a1, "I study."), audio: true },
          },
          {
            id: "p1-1-2",
            part: 1,
            text: "Why do you like it?",
            answer: answer(a2, "Because it is fun."),
          },
        ],
        summary: null,
        pronunciation_replay: [
          { answer_id: a1, part: 1, word: "study", start: 0.5, end: 1.1 },
        ],
        pronunciation_trial: pronunciationTrial,
        criteria: {
          ...numbers,
          pronunciation: null,
          examples: {
            fluency: [
              example(a2, "p1-1-2", "Why do you like it?", "7 lần ngắt"),
            ],
            vocabulary: [],
            grammar: [
              example(a1, "p1-1-1", "Do you work or study?", "2 gợi ý"),
            ],
          },
          weakest: {
            fluency: example(
              a2,
              "p1-1-2",
              "Why do you like it?",
              "9.0 lần ngắt trong mệnh đề mỗi phút",
            ),
            vocabulary: null,
            grammar: example(
              a1,
              "p1-1-1",
              "Do you work or study?",
              "5.0 gợi ý mỗi 100 từ",
            ),
            pronunciation: null,
          },
        },
      },
    }),
  );
  await page.route("**/api/backend/speaking/trend?*", (route) =>
    route.fulfill({
      json: {
        sittings: [
          {
            ...numbers,
            id,
            title: "Home",
            started_at: "2026-12-03T09:00:00+00:00",
          },
          {
            ...numbers,
            id: "older",
            title: "Home",
            started_at: "2026-11-20T09:00:00+00:00",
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
      },
    }),
  );
  let started: unknown = null;
  await page.route("**/api/backend/speaking/practice?*", async (route) => {
    started = route.request().postDataJSON();
    await route.fulfill({
      json: { id: practice, keep: false, try_no: 1, asked_seconds: 40 },
    });
  });
  await page.goto(`/noi/thi/${id}`);
  const panel = page.getByTestId("criteria-panel");
  await expect(panel).toBeVisible();
  // fluency first, every number in its own unit
  const fluency = page.getByTestId("criteria-fluency");
  await expect(fluency).toContainText("108 từ/phút");
  await expect(fluency).toContainText("4.8 lần/phút");
  await expect(fluency).toContainText("3.3 /100 từ");
  await expect(fluency).toContainText("chưa đo"); // repeats were not measured: never a 0
  // vocabulary: MTLD needs 50 words; the grammar endings are kept apart
  await panel.getByRole("tab", { name: /LR/ }).click();
  await expect(page.getByTestId("criteria-vocabulary")).toContainText(
    "chưa đo (cần ít nhất 50 từ)",
  );
  await panel.getByRole("tab", { name: /GRA/ }).click();
  await expect(page.getByTestId("criteria-grammar")).toContainText(
    "5.0 /100 từ",
  );
  await expect(page.getByTestId("criteria-grammar")).toContainText(
    "Đuôi -s/-ed có thể thiếu",
  );
  // The trial offers a bounded clip of the owner's answer, alongside the drills.
  await panel.getByRole("tab", { name: /P ·/ }).click();
  await expect(panel).toContainText("máy chép chưa chắc");
  await expect(panel).toContainText("“study”");
  await expect(
    panel.getByRole("link", { name: "Đi tới trang Phát âm" }),
  ).toHaveAttribute("href", "/phat-am");
  const player = panel.locator("audio:not([controls])");
  for (let replay = 0; replay < 2; replay += 1) {
    await player.evaluate((element: HTMLAudioElement) => {
      element.dataset.ended = "false";
      element.addEventListener(
        "ended",
        () => (element.dataset.ended = "true"),
        { once: true },
      );
    });
    await panel.getByRole("button", { name: /Nghe lại Part 1/ }).click();
    await expect(player).toHaveAttribute("data-ended", "true", {
      timeout: 20_000,
    });
  }
  const played = await player.evaluate(async (element: HTMLAudioElement) => {
    const wav = new DataView(await (await fetch(element.src)).arrayBuffer());
    return { duration: element.duration, firstSample: wav.getInt16(44, true) };
  });
  expect(played.duration).toBeCloseTo(0.6);
  expect(played.firstSample).toBeGreaterThan(1_900);
  await panel.getByLabel("Từ bạn đã nói").fill("studying");
  await expect(
    panel.getByRole("link", { name: "Luyện phát âm từ này" }),
  ).toHaveAttribute("href", "/tu-dien?word=studying");
  const trial = panel.getByTestId("pronunciation-trial");
  await trial.getByText("Nghe và xác nhận bản chép").click();
  await trial.getByText("Do you work or study?").click();
  await trial
    .getByRole("checkbox", { name: "Bản chép khớp với lời tôi nói" })
    .check();
  await trial
    .getByRole("button", { name: "Tính trung bình các bản ghi đã chọn" })
    .click();
  await expect(trial).toContainText("80/100");
  await expect(trial).toContainText("1/2 bản ghi");
  expect(confirmation).toEqual({
    consent: pronunciationTrial.consent,
    answer_ids: [a1],
  });
  // no band, score or bar anywhere in the panel
  await expect(panel).not.toContainText(/band\s*\d|\d\s*\/\s*9|điểm số/i);
  // an example scrolls to its answer and marks it
  await panel.getByRole("tab", { name: /FC/ }).click();
  await panel.getByText("Xem ví dụ").click();
  await panel
    .getByRole("button", { name: /Why do you like it/ })
    .first()
    .click();
  await expect(page.locator(`#answer-${a2}`)).toHaveClass(/is-flash/);
  // the weakest answer for grammar starts practice on that very question
  await panel.getByRole("tab", { name: /GRA/ }).click();
  await page.getByTestId("practise-weakest").click();
  await expect(page).toHaveURL(new RegExp(`/noi/luyen/${practice}`));
  expect(started).toMatchObject({ test_id: "t01", question_id: "p1-1-1" });
});

test("the trend shows past tests as numbers and the rater's own bands apart (step 5.8)", async ({
  page,
}) => {
  const id = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb1";
  const numbers = {
    answers: 1,
    checked_answers: 1,
    words: 60,
    speaking_seconds: 30,
    fluency: {
      speech_rate: 100,
      pauses_inside_per_minute: 6,
      pauses_between_per_minute: 1,
      long_pauses: 0,
      fillers_per_100_words: 2,
      repeats_per_100_words: 1,
      longest_run_words: 9,
    },
    vocabulary: {
      mtld: 50,
      beyond_b1_share: 0.2,
      unknown_share: 0.01,
      words: 60,
    },
    grammar: { hints_per_100_words: 3, endings_per_100_words: 1, words: 60 },
  };
  await asLearner(page, LEARNER);
  await page.route(`**/api/backend/speaking/tests/${id}?*`, (route) =>
    route.fulfill({
      json: {
        id,
        test_id: "t01",
        title: "Home",
        keep: false,
        started_at: "2026-12-03T09:00:00+00:00",
        finished_at: "2026-12-03T09:14:00+00:00",
        cue_card: {
          task: "Describe.",
          points: ["a", "b", "c"],
          explain: "why.",
        },
        part3_theme: "travel",
        questions: [],
        summary: null,
      },
    }),
  );
  const respond = (rated: unknown[]) =>
    page.route("**/api/backend/speaking/trend?*", (route) =>
      route.fulfill({
        json: {
          sittings: [
            {
              ...numbers,
              id,
              title: "Home",
              started_at: "2026-12-03T09:00:00+00:00",
            },
          ],
          rated,
        },
      }),
    );
  await respond([]);
  await page.goto(`/noi/thi/${id}`);
  const trend = page.getByTestId("trend");
  await expect(trend).toContainText("(bài này)");
  await expect(trend).toContainText("Chưa có bài thi nói nào được người chấm");
  await expect(page.getByTestId("rated")).toHaveCount(0);
  // a rated mock appears in its own table, labelled as the rater's
  await page.unroute("**/api/backend/speaking/trend?*");
  await respond([
    {
      taken_on: "2026-12-02",
      paper: "Mock 1",
      marked_by: "trained_rater",
      band: 6,
      criteria: { fc: 6, lr: 6, gra: 5, p: 6 },
    },
  ]);
  await page.reload();
  const rated = page.getByTestId("rated");
  await expect(rated).toContainText("người chấm");
  await expect(rated).toContainText("6.0");
  await expect(trend).toContainText("không tính ra");
});

test("report a hint and the transcript as wrong, see fillers marked, and the word that follows the audio (step 5.9)", async ({
  page,
}) => {
  const id = "cccccccc-cccc-4ccc-8ccc-ccccccccccc1";
  const answer = "cccccccc-cccc-4ccc-8ccc-ccccccccccc2";
  const text = "Um my sister have two cat and I live here";
  const words = text.split(" ").map((word, i) => ({
    word,
    start: i * 0.5,
    end: i * 0.5 + 0.4,
  }));
  // a short silent recording, so there is an audio element to play
  const wav = (() => {
    const rate = 16000;
    const data = Buffer.alloc(rate * 2);
    const h = Buffer.alloc(44);
    h.write("RIFF", 0);
    h.writeUInt32LE(36 + data.length, 4);
    h.write("WAVEfmt ", 8);
    h.writeUInt32LE(16, 16);
    h.writeUInt16LE(1, 20);
    h.writeUInt16LE(1, 22);
    h.writeUInt32LE(rate, 24);
    h.writeUInt32LE(rate * 2, 28);
    h.writeUInt16LE(2, 32);
    h.writeUInt16LE(16, 34);
    h.write("data", 36);
    h.writeUInt32LE(data.length, 40);
    return Buffer.concat([h, data]);
  })();
  const hint = {
    kind: "grammar",
    text: "have",
    suggestion: "has",
    message_en: "Use has.",
    start_s: 1.5,
    end_s: 1.9,
  };
  const language = {
    skipped: null,
    guard: {
      templates: [],
      template_words: 0,
      repeated_words: 0,
      repeated_sentences: [],
      prompt_overlap: null,
      off_topic: false,
    },
    vocabulary: {
      words: 9,
      mtld: null,
      beyond_b1_share: null,
      unknown_share: null,
      repeated: [],
    },
    repeats: [],
    hints: [hint],
  };
  await asLearner(page, LEARNER);
  await page.route(`**/api/backend/speaking/tests/${id}?*`, (route) =>
    route.fulfill({
      json: {
        id,
        test_id: "t01",
        title: "Home",
        keep: false,
        started_at: "2026-12-04T09:00:00+00:00",
        finished_at: "2026-12-04T09:14:00+00:00",
        cue_card: {
          task: "Describe.",
          points: ["a", "b", "c"],
          explain: "why.",
        },
        part3_theme: "travel",
        questions: [
          {
            id: "p1-1-1",
            part: 1,
            text: "Do you live in a house?",
            answer: {
              id: answer,
              seconds: 5,
              problems: [],
              audio: true,
              delete_after: "2026-12-05T09:00:00+00:00",
              transcript: "done",
              text,
              words,
              measures: null,
              language,
              feedback: null,
              reports: [],
            },
          },
        ],
        summary: null,
      },
    }),
  );
  await page.route(
    `**/api/backend/speaking/answers/${answer}/audio?*`,
    (route) => route.fulfill({ body: wav, contentType: "audio/wav" }),
  );
  const posted: unknown[] = [];
  let deleted = 0;
  await page.route(
    `**/api/backend/speaking/answers/${answer}/reports?*`,
    async (route) => {
      posted.push(route.request().postDataJSON());
      await route.fulfill({
        status: 201,
        json: { id: `rep-${posted.length}` },
      });
    },
  );
  await page.route("**/api/backend/speaking/reports/*", async (route) => {
    deleted += 1;
    await route.fulfill({ status: 204, body: "" });
  });
  await page.goto(`/noi/thi/${id}`);
  const inline = page.getByTestId("inline-text");
  // a filler is marked neutrally, never struck
  await expect(inline.locator(".nt-mark-filler")).toContainText("Um");
  await expect(inline.locator("del")).toHaveCount(1); // only the grammar hint is struck
  // the word that follows the audio: at 1.25 s the third word ("sister" started at 1.0? no: index 2)
  await page.evaluate(() => {
    const audio = document.querySelector("audio")!;
    Object.defineProperty(audio, "currentTime", {
      value: 1.05,
      configurable: true,
    });
    audio.dispatchEvent(new Event("seeked"));
  });
  await expect(inline.locator(".nt-now")).toHaveText("sister");
  await page.evaluate(() => {
    const audio = document.querySelector("audio")!;
    Object.defineProperty(audio, "currentTime", {
      value: 1.6,
      configurable: true,
    });
    audio.dispatchEvent(new Event("seeked"));
  });
  // 'have' is inside the struck hint: the whole mark lights up
  await expect(inline.locator(".nt-now").first()).toContainText("have");
  // report the hint as not an error
  await page.getByTestId("report-hint").click();
  await page.getByTestId("report-form").getByLabel("Không phải lỗi").check();
  await page
    .getByTestId("report-form")
    .getByPlaceholder("Ghi chú ngắn")
    .fill("fine in speech");
  await page
    .getByTestId("report-form")
    .getByRole("button", { name: "Gửi" })
    .click();
  await expect(page.getByTestId("reported")).toContainText(
    "Đã báo: Không phải lỗi",
  );
  expect(posted[0]).toMatchObject({
    target: "hint",
    kind: "not_an_error",
    ref: { text: "have", suggestion: "has", start_s: 1.5, end_s: 1.9 },
    note: "fine in speech",
  });
  // taking it back
  await page.getByRole("button", { name: "bỏ báo" }).click();
  await expect(page.getByTestId("reported")).toHaveCount(0);
  expect(deleted).toBe(1);
  // report the transcript with what was really said
  await page.getByTestId("report-transcript").click();
  await page
    .getByTestId("report-form")
    .locator("textarea")
    .fill("Um my sister has two cats and I live here");
  await page
    .getByTestId("report-form")
    .getByRole("button", { name: "Gửi" })
    .click();
  await expect(page.getByTestId("reported")).toBeVisible();
  expect(posted[1]).toMatchObject({
    target: "transcript",
    kind: "misheard",
    said: "Um my sister has two cats and I live here",
  });
});
