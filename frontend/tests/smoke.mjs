import { chromium } from "@playwright/test";
import { mkdir } from "node:fs/promises";
const browser = await chromium.launch();
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 1100 },
  });
  const external = [],
    errors = [];
  page.on("request", (r) => {
    if (!["127.0.0.1", "localhost"].includes(new URL(r.url()).hostname))
      external.push(r.url());
  });
  page.on("pageerror", (e) => errors.push(String(e)));
  await page.goto("http://127.0.0.1:5173");
  await page
    .getByRole("heading", {
      name: "The quality criteria are built in",
      exact: true,
    })
    .waitFor();
  await page
    .getByLabel("Start with a practice question", { exact: false })
    .selectOption("math-001");
  await mkdir("test-results", { recursive: true });
  await page.screenshot({
    path: "test-results/evaluation.png",
    fullPage: true,
  });
  await page
    .getByLabel("Question", { exact: true })
    .fill("A different question");
  await page.getByText("Add a trusted reference", { exact: false }).click();
  if (
    await page
      .getByLabel("Reference or source material", { exact: true })
      .inputValue()
  )
    throw new Error(
      "Editing a practice question kept a stale hidden reference",
    );
  await page
    .getByLabel("Start with a practice question", { exact: false })
    .selectOption("math-001");
  await page
    .getByLabel("OpenRouter API key", { exact: true })
    .fill("ci-test-key");
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByText("Connected to OpenRouter", { exact: true }).waitFor();
  await page
    .getByLabel("Answer model", { exact: true })
    .selectOption("mock/clear");
  await page
    .getByLabel("Reviewer model", { exact: true })
    .selectOption("mock/judge");
  await page
    .getByLabel("Compare with a second answer model", { exact: true })
    .check();
  await page
    .getByLabel("Second answer model", { exact: true })
    .selectOption("mock/incomplete");
  await page.getByRole("button", { name: "Preview cost", exact: true }).click();
  await page
    .getByRole("heading", { name: "Ready to evaluate", exact: true })
    .waitFor();
  await page
    .getByRole("checkbox", { name: /I approve sending this text/ })
    .check();
  await page
    .getByRole("button", { name: "Run evaluation", exact: true })
    .click();
  await page
    .getByText("2 of 2 answers evaluated · completed", { exact: true })
    .waitFor({ timeout: 30000 });
  await page.getByRole("table").waitFor();
  if (
    await page
      .getByText("No quality requirements selected", { exact: true })
      .count()
  )
    throw new Error("Old manual requirements empty state is still visible");
  const exportedURL = await page
    .getByRole("link", { name: "Export results", exact: true })
    .getAttribute("href");
  const exported = await (
    await page.request.get("http://127.0.0.1:5173" + exportedURL)
  ).json();
  if (
    exported.answers.length !== 2 ||
    exported.answers[0].grade.aggregate.assessed !== 5
  )
    throw new Error("Default rubric was not applied");
  if (JSON.stringify(exported).includes("ci-test-key"))
    throw new Error("API key leaked into export");
  await page
    .getByRole("button", { name: "Saved evaluations", exact: true })
    .click();
  await page.locator(".saved-item").first().click();
  await page
    .getByText("2 of 2 answers evaluated · completed", { exact: true })
    .waitFor();
  await page
    .getByRole("button", { name: "Paste an answer", exact: true })
    .click();
  await page
    .getByLabel("Question", { exact: true })
    .fill("What is the total cost?");
  await page.getByLabel("AI answer", { exact: true }).fill("The total is $18.");
  await page.getByRole("button", { name: "Preview cost", exact: true }).click();
  await page
    .getByRole("heading", { name: "Ready to evaluate", exact: true })
    .waitFor();
  await page
    .getByRole("checkbox", { name: /I approve sending this text/ })
    .check();
  await page
    .getByRole("button", { name: "Run evaluation", exact: true })
    .click();
  await page
    .getByText("1 of 1 answers evaluated · completed", { exact: true })
    .waitFor();
  await page
    .getByRole("button", { name: "Generate answers", exact: true })
    .click();
  await page
    .getByLabel("Run the full 8-question practice set", { exact: true })
    .check();
  await page.getByRole("button", { name: "Preview cost", exact: true }).click();
  await page
    .getByRole("heading", { name: "Ready to evaluate", exact: true })
    .waitFor();
  await page
    .getByRole("checkbox", { name: /I approve sending this text/ })
    .check();
  await page
    .getByRole("button", { name: "Run evaluation", exact: true })
    .click();
  await page
    .getByText("16 of 16 answers evaluated · completed", { exact: true })
    .waitFor({ timeout: 30000 });
  await page
    .getByLabel("Inspect a practice question", { exact: true })
    .selectOption("logic-001");
  await page
    .getByText("Does it necessarily follow", { exact: false })
    .first()
    .waitFor();
  await page.setViewportSize({ width: 390, height: 844 });
  if (
    await page.evaluate(
      () => document.documentElement.scrollWidth > innerWidth + 1,
    )
  )
    throw new Error("Mobile horizontal overflow");
  await page
    .getByRole("button", { name: "Saved evaluations", exact: true })
    .click();
  await page.locator(".delete").first().click();
  if (external.length || errors.length)
    throw new Error(JSON.stringify({ external, errors }));
  console.log(
    "PASS: backend key connection → two generated answers → automatic five-dimension judging → side-by-side scores → save/reopen/export → automatic pasted-answer judging → full practice-set comparison → delete; mobile; no external requests. Local HTTP provider fixtures only, not live benchmark results.",
  );
} finally {
  await browser.close();
}
