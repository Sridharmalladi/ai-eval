import { chromium } from "@playwright/test";
import { mkdir } from "node:fs/promises";
const browser = await chromium.launch();
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 1000 },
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
    .getByRole("status")
    .filter({ hasText: "Backend connected" })
    .waitFor();
  await page
    .getByRole("button", { name: "Run offline experiment", exact: true })
    .click();
  await page
    .getByText("completed", { exact: true })
    .first()
    .waitFor({ timeout: 30000 });
  await page
    .getByRole("button", { name: "Trace explorer", exact: true })
    .click();
  await page.getByLabel("Failed runs only").check();
  await page.locator(".run-list button").first().click();
  await page.getByLabel("Event filter").selectOption("FAULT_TRIGGER");
  await page.locator(".events button").first().click();
  await page.getByText("Evaluator-only", { exact: true }).first().waitFor();
  await page
    .getByRole("button", { name: "Failure investigator", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Replay intervention", exact: true })
    .click();
  await page
    .getByRole("heading", {
      name: "supported_in_scripted_fixture",
      exact: true,
    })
    .waitFor();
  await page.getByRole("button", { name: "Judge lab", exact: true }).click();
  await page
    .getByLabel("Review notes")
    .fill("Browser acceptance annotation, not a human pilot label.");
  await page
    .getByRole("button", { name: "Save human annotation", exact: true })
    .click();
  await page
    .getByText("Human annotation saved separately from deterministic grades.", {
      exact: true,
    })
    .waitFor();
  await page.getByRole("button", { name: "Model arena", exact: true }).click();
  await page
    .getByRole("button", { name: "Compare configurations", exact: true })
    .click();
  await page.getByText("paired_difference", { exact: false }).waitFor();
  await mkdir("../docs/images", { recursive: true });
  await page.screenshot({
    path: "../docs/images/offline-comparison.png",
    fullPage: true,
  });
  await page
    .getByRole("button", { name: "Release center", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Evaluate release gate", exact: true })
    .click();
  await page
    .getByRole("heading", { name: "INCONCLUSIVE", exact: true })
    .waitFor();
  const exported = await page
    .getByRole("link", { name: "Export evidence" })
    .getAttribute("href");
  const response = await page.request.get("http://127.0.0.1:5173" + exported);
  if (!response.ok() || !(await response.json()).runs.length)
    throw new Error("Missing evidence export");
  await page.getByRole("button", { name: "Architecture", exact: true }).click();
  await page
    .getByRole("heading", { name: "From a task to an accountable decision" })
    .waitFor();
  await page.setViewportSize({ width: 390, height: 844 });
  await page
    .getByRole("button", { name: "Experiment studio", exact: true })
    .click();
  if (
    await page.evaluate(
      () => document.documentElement.scrollWidth > innerWidth + 1,
    )
  )
    throw new Error("Mobile horizontal overflow");
  if (external.length || errors.length)
    throw new Error(JSON.stringify({ external, errors }));
  console.log(
    "PASS: experiment → failed trace → safe replay → separate annotation → measured comparison → INCONCLUSIVE gate → sanitized export; mobile layout; zero external requests or browser errors",
  );
} finally {
  await browser.close();
}
