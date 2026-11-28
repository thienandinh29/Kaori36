import { expect, test, type Page } from "@playwright/test";

// The trial band range (specs/speaking/step-5.11.md). The API is mocked in the browser; the model, the
// checks and the database are covered by the API tests and a run against a real model.
const SITTING = "3b9d2f4e-1c2a-4d3b-8e5f-6a7b8c9d0e1f";
const LEARNER = "00000000-0000-4000-8000-0000000e2e01";

const range = (low: number, high: number) => ({
  low,
  high,
  reason: "Bạn nói khá trôi chảy nhưng còn ngập ngừng giữa mệnh đề.",
  quotes: [{ quote: "small town near the sea", question_id: "p1-1-1" }],
});

function result(estimate: unknown) {
  return {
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
    questions: [],
    summary: null,
    estimate,
  };
}

const idle = {
  status: "none",
  failed: null,
  can_ask: true,
  why_not: null,
  consent: "speaking-estimate-v1",
  runs_left: 3,
  latest: null,
  earlier: [],
  rater: null,
  comparison: null,
};

async function open(page: Page, estimate: unknown) {
  await page.addInitScript(
    (id) => localStorage.setItem("nodetrail_english_learner", id),
    LEARNER,
  );
  await page.route(`**/api/backend/speaking/tests/${SITTING}?*`, (route) =>
    route.fulfill({ json: result(estimate) }),
  );
  await page.goto(`/noi/thi/${SITTING}`);
}

test("the owner asks after the notice, waits, then sees ranges with quotes and no overall band", async ({
  page,
}) => {
  let posted: unknown = null;
  let polls = 0;
  await page.route(
    `**/api/backend/speaking/tests/${SITTING}/estimate?*`,
    async (route) => {
      if (route.request().method() === "POST") {
        posted = route.request().postDataJSON();
        return route.fulfill({ status: 202, json: { status: "queued" } });
      }
      polls += 1;
      return route.fulfill({
        json:
          polls < 2
            ? { ...idle, status: "queued", can_ask: false }
            : {
                ...idle,
                status: "done",
                runs_left: 2,
                latest: {
                  run_no: 1,
                  criteria: { fc: range(6, 7), lr: range(5.5, 6.5), gra: null },
                },
              },
      });
    },
  );
  await open(page, idle);
  const panel = page.getByTestId("estimate-panel");
  await expect(panel).toContainText("Thử nghiệm");
  await expect(panel).toContainText("AI không nghe được giọng bạn");
  await panel
    .getByRole("button", { name: "Ước lượng band (thử nghiệm)" })
    .click();
  const send = panel.getByRole("button", { name: "Gửi và nhận ước lượng" });
  await expect(send).toBeDisabled(); // not before the notice is ticked
  await panel.getByLabel("Tôi đã đọc và đồng ý gửi bài thi này").check();
  await send.click();
  expect(posted).toEqual({ consent: "speaking-estimate-v1" });
  await expect(panel.getByTestId("estimate-waiting")).toBeVisible();
  const ranges = panel.getByTestId("estimate-ranges");
  await expect(ranges).toContainText("6.0–7.0", { timeout: 15_000 });
  await expect(ranges).toContainText("5.5–6.5");
  await expect(ranges).toContainText("“small town near the sea”");
  await expect(ranges).toContainText("Không hiển thị"); // the criterion code dropped
  // Never an overall band, never Pronunciation.
  await expect(panel.getByText(/band tổng|overall/i).first()).toBeVisible(); // only inside the caveat
  await expect(ranges.getByText(/Phát âm|overall|tổng/i)).toHaveCount(0);
  await expect(panel.getByRole("button", { name: "Chạy lại" })).toBeVisible();
});

test("the rater's bands sit beside the ranges, the comparison shows, and the warning is loud", async ({
  page,
}) => {
  const crit = { n: 3, inside: 1, low: 0.008, high: 0.906, bias: 1.5 };
  await open(page, {
    ...idle,
    status: "done",
    can_ask: false,
    runs_left: 0,
    latest: {
      run_no: 3,
      criteria: { fc: range(6, 7), lr: range(6, 7), gra: range(6, 7) },
    },
    earlier: [
      { run_no: 1, ranges: { fc: [5, 6], lr: [6, 7] } },
      { run_no: 2, ranges: { fc: [6, 7] } },
    ],
    rater: {
      rater: "Cô Lan",
      bands: { fc: 5, lr: 6, gra: 8, p: 6 },
      overall: 6,
    },
    comparison: {
      tests: 3,
      missed_of_first: 2,
      warning: true,
      criteria: { fc: crit, lr: crit, gra: crit },
    },
  });
  const panel = page.getByTestId("estimate-panel");
  await expect(panel.getByTestId("estimate-warning")).toContainText(
    "lệch giám khảo",
  );
  const ranges = panel.getByTestId("estimate-ranges");
  await expect(ranges.getByText("Giám khảo Cô Lan chấm").first()).toBeVisible();
  await expect(ranges).toContainText("ngoài khoảng"); // fc 5 and gra 8
  await expect(ranges).toContainText("nằm trong khoảng"); // lr 6
  await expect(panel.getByTestId("estimate-earlier")).toContainText(
    "#1 FC 5.0–6.0",
  );
  await expect(panel.getByTestId("estimate-earlier")).toContainText("dao động");
  const cmp = panel.getByTestId("estimate-comparison");
  await expect(cmp).toContainText("Trên 3 bài giám khảo đã chấm");
  await expect(cmp).toContainText("1/3 bài");
  await expect(cmp).toContainText("cao hơn giám khảo 1.5 band");
  await expect(panel.getByRole("button")).toHaveCount(0); // no runs left
});

test("a test that cannot be estimated says why", async ({ page }) => {
  await open(page, {
    ...idle,
    can_ask: false,
    why_not: "Bài thi có quá ít lời nói (dưới 2 phút) để ước lượng.",
  });
  const panel = page.getByTestId("estimate-panel");
  await expect(panel).toContainText("dưới 2 phút");
  await expect(panel.getByRole("button")).toHaveCount(0);
});

test("a visitor gets no panel", async ({ page }) => {
  await open(page, null);
  await expect(page.getByTestId("exam-result")).toBeVisible();
  await expect(page.getByTestId("estimate-panel")).toHaveCount(0);
});
