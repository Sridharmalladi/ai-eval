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
    .getByRole("button", { name: "Try an example", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Evaluate response", exact: true })
    .click();
  await page
    .getByRole("heading", { name: "Evaluation results", exact: true })
    .waitFor();
  await page
    .getByText("Required text “oxygen” was not found.", { exact: true })
    .waitFor();
  await page.getByText("Review wording", { exact: true }).waitFor();
  const exportURL = await page
    .getByRole("link", { name: "Export", exact: true })
    .getAttribute("href");
  const exported = await page.request.get("http://127.0.0.1:5173" + exportURL);
  if (!exported.ok() || !(await exported.json()).checks.length)
    throw new Error("No evaluation export");
  await mkdir("test-results", { recursive: true });
  await page.screenshot({
    path: "test-results/evaluation.png",
    fullPage: true,
  });
  await page
    .getByRole("button", { name: "Saved evaluations", exact: true })
    .click();
  await page.locator(".saved-item").first().click();
  await page
    .getByRole("heading", { name: "Evaluation results", exact: true })
    .waitFor();
  await page.getByText("Get an AI review", { exact: false }).click();
  await page
    .getByRole("button", { name: "Load reviewer models", exact: true })
    .click();
  await page
    .getByText("AI review is not configured.", { exact: false })
    .waitFor();
  await page
    .getByRole("button", { name: "Saved evaluations", exact: true })
    .click();
  await page.locator(".delete").first().click();
  await page.getByRole("button", { name: "Evaluate", exact: true }).click();
  await page.getByRole("button", { name: "Clear", exact: true }).click();
  await page
    .getByLabel("What did you ask?", { exact: true })
    .fill("Return valid JSON");
  await page
    .getByLabel("What did the AI answer?", { exact: true })
    .fill('{"answer": true}');
  await page.getByText("Add specific requirements", { exact: false }).click();
  await page.getByLabel("Answer format", { exact: true }).selectOption("json");
  await page
    .getByRole("button", { name: "Evaluate response", exact: true })
    .click();
  await page
    .getByText("The entire response is valid JSON.", { exact: true })
    .waitFor();
  await page.setViewportSize({ width: 390, height: 844 });
  if (
    await page.evaluate(
      () => document.documentElement.scrollWidth > innerWidth + 1,
    )
  )
    throw new Error("Mobile horizontal overflow");
  if (external.length || errors.length)
    throw new Error(JSON.stringify({ external, errors }));
  console.log(
    "PASS: evaluate response, evidence, reference caveat, save/reopen/delete, export, optional review disabled, JSON check, mobile layout; no external calls or browser errors",
  );
} finally {
  await browser.close();
}
