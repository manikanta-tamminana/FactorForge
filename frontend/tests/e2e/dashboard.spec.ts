import fs from "node:fs";
import path from "node:path";
import { expect, test } from "@playwright/test";

test("dashboard handles a failed import, runs the real backtest, and exposes explanations", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: /five-factor decision system/i }),
  ).toBeVisible();
  await expect(
    page.getByText(/no live data or order execution/i),
  ).toBeVisible();
  const fileInput = page.locator("input[type=file]");
  await fileInput.setInputFiles({
    name: "bad.csv",
    mimeType: "text/csv",
    buffer: Buffer.from("bad\n1\n"),
  });
  await page.getByLabel("Data source description").fill("Malformed test data");
  await page.getByLabel("Adjustment basis").fill("unknown");
  await page.getByRole("button", { name: "Validate dataset" }).click();
  await expect(page.getByRole("alert")).toBeVisible();
  await fileInput.setInputFiles(
    path.resolve(process.cwd(), "../backend/tests/fixtures/demo_synthetic.csv"),
  );
  await page
    .getByLabel("Data source description")
    .fill("Deterministic synthetic software fixture");
  await page.getByLabel("Adjustment basis").fill("Synthetic, unadjusted");
  await page.getByRole("button", { name: "Validate dataset" }).click();
  await expect(page.getByText(/620 daily bars/)).toBeVisible();
  await page
    .getByRole("button", { name: "Run development simulation" })
    .click();
  await expect(
    page.getByRole("heading", { name: /run results & explanations/i }),
  ).toBeVisible();
  await expect(page.getByText(/development only/)).toBeVisible();
  await expect(page.getByText(/net return/)).toBeVisible();
  await expect(page.getByLabel("Filter decisions by signal")).toBeVisible();
  await expect(page.getByLabel("Search decisions")).toBeVisible();
  await expect(
    page.locator(".table-panel .table-wrap tbody tr").first(),
  ).toBeVisible();
  await page.getByLabel("Filter decisions by signal").selectOption("BUY");
  await expect(
    page.locator(".table-panel .table-wrap tbody tr").first(),
  ).toContainText("BUY");
  await page.getByLabel("Filter decisions by signal").selectOption("ALL");
  await page
    .getByRole("button", { name: /show factor values for/i })
    .first()
    .click();
  await expect(
    page.getByRole("heading", { name: /factor contributions/i }),
  ).toBeVisible();
  await expect(page.locator('a[href$="/json"]')).toHaveAttribute("download");
  await expect(
    page.getByRole("heading", { name: /run history & reports/i }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Open result" }).first(),
  ).toBeVisible();
  await expect(page.locator('a[href$="/markdown"]')).toHaveAttribute(
    "download",
  );
  if (!process.env.CI || process.env.FACTORFORGE_CAPTURE_SCREENSHOT === "1") {
    const screenshotPath = path.resolve(
      process.cwd(),
      "../docs/screenshots/synthetic-demo.png",
    );
    fs.mkdirSync(path.dirname(screenshotPath), { recursive: true });
    await page.screenshot({ path: screenshotPath, fullPage: true });
  }
  expect(errors).toEqual([]);
});

test("mobile layout stays within the viewport and supports keyboard focus", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: /five-factor decision system/i }),
  ).toBeVisible();
  expect(
    await page
      .locator("body")
      .evaluate((el) => el.scrollWidth <= window.innerWidth),
  ).toBeTruthy();
  await page.keyboard.press("Tab");
  await expect(page.locator(":focus")).toBeVisible();
  await page.getByRole("button", { name: "Switch to dark theme" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.getByRole("button", { name: "Switch to light theme" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
});
