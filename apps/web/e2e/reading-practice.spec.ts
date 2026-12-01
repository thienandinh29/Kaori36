import { expect, test, type Page } from "@playwright/test";

// Reading practice, CP4 (specs/listening-reading/step-4.3.md).
const LEARNER =
  process.env.E2E_LEARNER_ID ?? "00000000-0000-4000-8000-0000000e2e01";
const PASSAGE =
  "Honey bees live in large colonies.\n\nWorker bees collect nectar.\n\nIn winter the bees stay together.";

async function asLearner(page: Page) {
  await page.addInitScript((value) => {
    localStorage.setItem("nodetrail_english_learner", value);
  }, LEARNER);
}

test("with no question served yet, the page says why (real API)", async ({
  page,
}) => {
  await asLearner(page);
  await page.goto("/doc");
  await expect(
    page.getByText("Chưa có bài đọc nào sẵn sàng", { exact: false }),
  ).toBeVisible();
});

test("a learner answers, sees the key and the deciding sentence", async ({
  page,
}) => {
  await asLearner(page);
  const posted: unknown[] = [];
  const trace = {
    kind: "bkt_update",
    concept_slug: "reading-detail",
    at: "2026-12-01T09:00:00Z",
    prior: 0.2,
    posterior: 0.1,
    evidence: {},
    rule: "reading.answer",
    rule_vi: "Đọc: tìm thông tin chi tiết: trả lời sai",
    alternatives: [],
  };
  await page.route("**/api/backend/reading/**", async (route) => {
    const url = new URL(route.request().url());
    const json = (b: unknown) =>
      route.fulfill({
        contentType: "application/json",
        body: JSON.stringify(b),
      });
    if (url.pathname.endsWith("/reading/texts"))
      return json({
        texts: [{ slug: "bees", title: "Honey bees", questions: 2, words: 16 }],
      });
    if (url.pathname.endsWith("/reading/texts/bees"))
      return json({
        slug: "bees",
        title: "Honey bees",
        passage: PASSAGE,
        items: [
          {
            id: "bees-tfng-1",
            kind: "tfng",
            skill: "detail",
            statement: "Bees live alone.",
          },
          {
            id: "bees-headings-1",
            kind: "headings",
            skill: "main_idea",
            headings: ["Colonies", "Nectar", "Winter", "Enemies"],
            paragraphs: [0, 1, 2],
          },
        ],
      });
    posted.push(route.request().postDataJSON());
    return json(
      posted.length === 1
        ? {
            correct: false,
            score: 0,
            key: "FALSE",
            competency: "reading-detail",
            trace,
            evidence: ["Honey bees live in large colonies."],
          }
        : {
            correct: true,
            score: 1,
            key: "0: 0, 1: 1, 2: 2",
            competency: "reading-main-idea",
            trace,
            evidence: [],
          },
    );
  });
  await page.goto("/doc");
  await page.getByRole("link", { name: "Honey bees" }).click();
  const q = page.getByTestId("reading-question");
  await expect(q.getByText("Bees live alone.")).toBeVisible();
  await q.getByRole("button", { name: "TRUE", exact: true }).click();
  await expect(q.getByRole("status")).toContainText("Chưa đúng.");
  await expect(q.getByRole("status")).toContainText("FALSE");
  await expect(page.locator("mark")).toHaveText(
    "Honey bees live in large colonies.",
  );
  await q.getByRole("button", { name: "Câu tiếp" }).click();
  for (const [i, h] of [
    ["1", "1"],
    ["2", "2"],
    ["3", "3"],
  ] as const)
    await page.getByLabel(`Đoạn ${i}`).selectOption(h);
  await page.getByRole("button", { name: "Kiểm tra" }).click();
  await expect(page.getByRole("status")).toContainText("Đúng.");
  expect(posted).toEqual([
    { learner_id: LEARNER, answer: "TRUE" },
    { learner_id: LEARNER, answer: { "0": 0, "1": 1, "2": 2 } },
  ]);
  await page.getByRole("button", { name: "Xong" }).click();
  await expect(page.getByText("Bạn đã làm hết câu hỏi")).toBeVisible();
});

test("shows verified explanation, trap name, other options, and hides on learner flag", async ({
  page,
}) => {
  await asLearner(page);
  const flagged: unknown[] = [];
  const trace = {
    kind: "bkt_update",
    concept_slug: "reading-detail",
    at: "2026-12-01T09:00:00Z",
    prior: 0.2,
    posterior: 0.1,
    evidence: {},
    rule: "reading.answer",
    rule_vi: "Đọc: tìm thông tin chi tiết",
    alternatives: [],
  };
  await page.route("**/api/backend/reading/**", async (route) => {
    const url = new URL(route.request().url());
    const json = (b: unknown) =>
      route.fulfill({
        contentType: "application/json",
        body: JSON.stringify(b),
      });
    if (url.pathname.endsWith("/reading/texts/bees"))
      return json({
        slug: "bees",
        title: "Honey bees",
        passage: PASSAGE,
        items: [
          {
            id: "bees-mcq-1",
            kind: "mcq",
            skill: "detail",
            stem: "What do bees do in winter?",
            options: ["Stay together", "Collect nectar", "Live alone"],
          },
          {
            id: "bees-mcq-2",
            kind: "mcq",
            skill: "detail",
            stem: "Where do honey bees live?",
            options: ["In large colonies", "In caves", "Alone"],
          },
        ],
      });
    if (url.pathname.endsWith("/explanation-flag")) {
      flagged.push({
        path: url.pathname,
        body: route.request().postDataJSON(),
      });
      return json({ item_id: "bees-mcq-1", flagged: true });
    }
    if (url.pathname.endsWith("/bees-mcq-1/answer"))
      return json({
        correct: false,
        score: 0,
        key: "A. Stay together",
        competency: "reading-detail",
        trace,
        evidence: ["In winter the bees stay together."],
        trap: "wrong_part",
        explanation: {
          key: {
            why_vi: "Bài đọc nêu rằng vào mùa đông đàn ong ở cạnh nhau.",
            quotes: ["In winter the bees stay together."],
          },
          chosen: {
            option: "B. Collect nectar",
            trap: "wrong_part",
            why_vi: "Thu mật hoa là việc của ong thợ, không nói về mùa đông.",
            quotes: ["Worker bees collect nectar."],
          },
          others: [
            {
              option: "C. Live alone",
              trap: "opposite",
              why_vi: "Bài đọc nói ong sống thành đàn lớn.",
              quotes: ["Honey bees live in large colonies."],
            },
          ],
        },
      });
    return json({
      correct: true,
      score: 1,
      key: "A. In large colonies",
      competency: "reading-detail",
      trace,
      evidence: ["Honey bees live in large colonies."],
      trap: null,
      explanation: {
        key: {
          why_vi: "Câu đầu tiên nêu ong mật sống thành đàn lớn.",
          quotes: ["Honey bees live in large colonies."],
        },
        chosen: null,
        others: [
          {
            option: "B. In caves",
            trap: "not_stated",
            why_vi: "Bài đọc không nhắc đến hang động.",
            quotes: [],
          },
        ],
      },
    });
  });

  await page.goto("/doc/bees");
  const q = page.getByTestId("reading-question");
  await q.getByRole("button", { name: /B\. Collect nectar/ }).click();

  const box1 = page.getByTestId("reading-explain-bees-mcq-1");
  await expect(box1).toContainText(
    "Đúng ở chỗ khác trong bài, không trả lời câu này",
  );
  await expect(box1).toContainText(
    "Giải thích tự động, đã kiểm tra chéo bằng máy; chưa được giáo viên duyệt.",
  );
  await expect(box1).toContainText("Thu mật hoa là việc của ong thợ");
  await expect(box1).toContainText("vào mùa đông đàn ong ở cạnh nhau");
  await box1.getByText("Vì sao các lựa chọn khác sai?").click();
  await expect(box1).toContainText("C. Live alone");
  await expect(box1).toContainText("Ngược với bài");

  // Learner flags the explanation: immediately hidden and recorded.
  await box1.getByRole("button", { name: "Giải thích này sai?" }).click();
  await expect(box1.getByTestId("reading-explain-flagged")).toContainText(
    "Đã ẩn giải thích và ghi nhận báo lỗi.",
  );
  await expect(box1).not.toContainText("Thu mật hoa là việc của ong thợ");
  await expect(box1.getByTestId("reading-trap")).toHaveCount(0);
  expect(flagged).toEqual([
    {
      path: "/api/backend/reading/items/bees-mcq-1/explanation-flag",
      body: { learner_id: LEARNER },
    },
  ]);

  // Next question (answered right): shows key explanation and other options one tap away.
  await q.getByRole("button", { name: "Câu tiếp" }).click();
  await q.getByRole("button", { name: /A\. In large colonies/ }).click();
  const box2 = page.getByTestId("reading-explain-bees-mcq-2");
  await expect(box2).toContainText(
    "Câu đầu tiên nêu ong mật sống thành đàn lớn.",
  );
  await box2.getByText("Vì sao các lựa chọn khác sai?").click();
  await expect(box2).toContainText("B. In caves");
  await expect(box2).toContainText("Bài không nói điều này");
});
