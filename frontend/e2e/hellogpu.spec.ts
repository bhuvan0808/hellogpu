import { test, expect } from "@playwright/test";
import path from "node:path";

// Playwright runs with cwd = the config dir (frontend); samples live one level up.
const SAMPLE_DIR = path.resolve(process.cwd(), "../sample_data");

test("app loads with landing hero and CTAs", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /where your GPU money goes/i })).toBeVisible();
  await expect(page.getByTestId("try-demo")).toBeVisible();
});

test("demo mode loads data and renders dashboard metrics", async ({ page }) => {
  await page.goto("/");
  await page.getByTestId("try-demo").click();
  await expect(page).toHaveURL(/\/dashboard/);
  await expect(page.getByTestId("dashboard")).toBeVisible();
  await expect(page.getByTestId("metric-total-cost")).toContainText("$");
});

test("alerts page lists anomalies after demo load", async ({ page }) => {
  await page.goto("/");
  await page.getByTestId("try-demo").click();
  await expect(page).toHaveURL(/\/dashboard/);

  await page.goto("/alerts");
  await expect(page.getByTestId("alerts-page")).toBeVisible();
  const items = page.getByTestId("alert-item");
  await expect(items.first()).toBeVisible();
  expect(await items.count()).toBeGreaterThan(0);

  // severity filter narrows the list to high-severity badges
  await page.getByTestId("filter-high").click();
  await expect(page.locator(".badge.medium")).toHaveCount(0);
});

test("CSV upload works and redirects to dashboard", async ({ page }) => {
  await page.goto("/");
  await page
    .getByTestId("file-input")
    .setInputFiles(path.join(SAMPLE_DIR, "mixed_demo.csv"));
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 15_000 });
  await expect(page.getByTestId("dashboard")).toBeVisible();
});

test("malformed CSV shows a user-friendly error", async ({ page }) => {
  await page.goto("/");
  await page
    .getByTestId("file-input")
    .setInputFiles(path.join(SAMPLE_DIR, "invalid", "malformed.csv"));
  await expect(page.getByTestId("upload-error")).toBeVisible();
  await expect(page.getByTestId("upload-error")).toContainText(/required columns/i);
});

test("reports page generates a markdown report", async ({ page }) => {
  await page.goto("/");
  await page.getByTestId("try-demo").click();
  await expect(page).toHaveURL(/\/dashboard/);

  await page.goto("/reports");
  await page.getByTestId("generate-report").click();
  await expect(page.getByTestId("report-output")).toContainText("HelloGPU Cost & Usage Report");
});
