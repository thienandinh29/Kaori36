import { expect, test, type Page } from "@playwright/test";

// A rater marks a kept Speaking test (specs/speaking/step-5.10.md). The portal calls are mocked in
// the browser; the real API and the proxy are checked by the API tests and a run against the stack.
const TOKEN = "R".repeat(43);
const BATCH = "0b9d2f4e-1c2a-4d3b-8e5f-6a7b8c9d0e1f";
const SITTING = "1b9d2f4e-1c2a-4d3b-8e5f-6a7b8c9d0e1f";
const ANSWER = "2b9d2f4e-1c2a-4d3b-8e5f-6a7b8c9d0e1f";
const TEXT = "I live in a small town near the sea and I like it very much.";

async function mockRater(page: Page, posted: unknown[], audio: string[]) {
  let done = 0;
  await page.route("**/api/backend/review/**", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    const json = (body: unknown) =>
      route.fulfill({
        contentType: "application/json",
        body: JSON.stringify(body),
      });
    if (url.pathname.endsWith("/audio")) {
      audio.push(url.pathname);
      return route.fulfill({ contentType: "audio/wav", body: "RIFF" });
    }
    if (url.pathname.endsWith("/review/me"))
      return json({
        name: "Cô Lan",
        role: "ielts_rater",
        batches: [
          {
            id: BATCH,
            name: "Nói, bài 1",
            content_type: "speaking_test",
            total: 1,
            done,
          },
        ],
      });
    if (url.pathname.endsWith("/next"))
      return json({
        total: 1,
        done,
        unavailable: 0,
        item:
          done > 0
            ? null
            : {
                content_type: "speaking_test",
                content_id: SITTING,
                answers: [
                  {
                    id: ANSWER,
                    question_id: "p1-1-1",
                    part: 1,
                    question: "Where do you live?",
                    seconds: 20,
                    transcript: TEXT,
                  },
                ],
              },
      });
    posted.push(request.postDataJSON());
    done = 1;
    return json({ content_id: SITTING, value: "7/6/6/7" });
  });
}

test("a rater marks a kept test: four bands, a comment on a passage, nothing machine-made", async ({
  page,
}) => {
  const posted: unknown[] = [];
  const audio: string[] = [];
  await mockRater(page, posted, audio);
  await page.goto(`/kiem-duyet#${TOKEN}`);
  await page
    .getByTestId("review-portal")
    .getByRole("button", { name: "Bắt đầu" })
    .click();
  const item = page.getByTestId("review-speaking");
  await expect(item.getByText("Where do you live?")).toBeVisible();
  await expect(item.getByText(TEXT)).toBeVisible();
  await expect(item.getByText("Máy chép lại, có thể sai")).toBeVisible();
  await expect.poll(() => audio.length).toBeGreaterThan(0);
  expect(audio[0]).toContain(`/items/${SITTING}/answers/${ANSWER}/audio`);
  // Nothing the app measured is shown to the rater.
  await expect(
    item.getByText(/từ\/phút|lần ngắt|gợi ý từ AI|MTLD|từ đệm/),
  ).toHaveCount(0);

  // Saving needs all four criteria.
  await item.getByRole("button", { name: "Lưu bài chấm" }).click();
  await expect(item.getByRole("alert")).toContainText("bốn tiêu chí");

  // A comment on words selected in the transcript.
  await page.evaluate((words) => {
    const p = document.querySelector(".nt-rater-transcript");
    const node = p?.firstChild;
    if (!p || !node || !node.textContent) throw new Error("no transcript");
    const start = node.textContent.indexOf(words);
    const range = document.createRange();
    range.setStart(node, start);
    range.setEnd(node, start + words.length);
    const selection = window.getSelection();
    selection?.removeAllRanges();
    selection?.addRange(range);
  }, "small town");
  await item.getByRole("button", { name: "Nhận xét đoạn này" }).click();
  await expect(item.locator("q")).toHaveText("small town");
  await expect(
    item.getByRole("button", { name: "Lưu bài chấm" }),
  ).toBeDisabled();
  await item
    .getByLabel("Nhận xét", { exact: true })
    .fill("collocation tự nhiên");

  await item.getByLabel("Trôi chảy và mạch lạc").selectOption("7");
  await item.getByLabel("Vốn từ").selectOption("6");
  await item.getByLabel("Ngữ pháp: đa dạng và chính xác").selectOption("6");
  await item.getByLabel("Phát âm").selectOption("7");
  await item
    .getByLabel("Band tổng (không bắt buộc; bước 0,5)")
    .selectOption("6.5");
  await item
    .getByLabel("Nhận xét chung (tối đa 500 ký tự)")
    .fill("Nói tự nhiên.");
  await item.getByRole("button", { name: "Lưu bài chấm" }).click();

  await expect.poll(() => posted.length).toBe(1);
  expect(posted[0]).toEqual({
    bands: { fc: 7, lr: 6, gra: 6, p: 7 },
    overall: 6.5,
    segments: [
      {
        answer_id: ANSWER,
        quote: "small town",
        comment: "collocation tự nhiên",
      },
    ],
    note: "Nói tự nhiên.",
  });
});

test("a selection outside the transcript is refused with a message, not stored", async ({
  page,
}) => {
  await mockRater(page, [], []);
  await page.goto(`/kiem-duyet#${TOKEN}`);
  await page
    .getByTestId("review-portal")
    .getByRole("button", { name: "Bắt đầu" })
    .click();
  const item = page.getByTestId("review-speaking");
  await item.getByRole("button", { name: "Nhận xét đoạn này" }).click();
  await expect(item.getByRole("alert")).toContainText("bôi đen");
  await expect(item.locator("q")).toHaveCount(0);
});

test("the owner reads the rater's own bands and comments on the result page", async ({
  page,
}) => {
  await page.addInitScript(() =>
    localStorage.setItem(
      "nodetrail_english_learner",
      "00000000-0000-4000-8000-0000000e2e01",
    ),
  );
  await page.route(`**/api/backend/speaking/tests/${SITTING}?*`, (route) =>
    route.fulfill({
      json: {
        id: SITTING,
        test_id: "t01",
        title: "Home, music and a journey",
        keep: true,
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
            text: "Where do you live?",
            answer: {
              id: ANSWER,
              seconds: 20,
              problems: [],
              audio: true,
              delete_after: null,
              transcript: "done",
              text: TEXT,
              words: [],
              measures: null,
            },
          },
        ],
        summary: null,
        rater_reviews: [
          {
            rater: "Cô Lan",
            bands: { fc: 7, lr: 6, gra: 6, p: 7 },
            overall: 6.5,
            comment: "Nói tự nhiên.",
            segments: [
              {
                answer_id: ANSWER,
                quote: "small town",
                comment: "collocation tự nhiên",
              },
            ],
            at: "2026-12-04T09:00:00+00:00",
          },
        ],
      },
    }),
  );
  await page.goto(`/noi/thi/${SITTING}`);
  const panel = page.getByTestId("rater-reviews");
  await expect(panel).toContainText("Cô Lan");
  await expect(panel).toContainText("Nói tự nhiên.");
  await expect(panel.getByText("small town")).toBeVisible();
  await expect(panel).toContainText("collocation tự nhiên");
  await expect(panel).toContainText("không tính hay làm tròn");
  await expect(panel.getByText("6.5")).toBeVisible();
});
