import { test, expect } from "@playwright/test";

test.describe("Demo page", () => {
  test("loads and shows preview SVG", async ({ page }) => {
    await page.goto("/demo/");
    await expect(page.locator("#preview svg")).toBeVisible();
  });

  test("changing theme updates SVG content", async ({ page }) => {
    await page.goto("/demo/");
    await expect(page.locator("#preview svg")).toBeVisible();

    const initialSvg = await page.locator("#preview svg").innerHTML();
    await page.selectOption("#theme", "dark");
    await page.waitForTimeout(100); // allow re-render
    const updatedSvg = await page.locator("#preview svg").innerHTML();
    expect(updatedSvg).not.toEqual(initialSvg);
    expect(updatedSvg).toContain("#0D1117"); // dark theme background
  });

  test("typing username updates embed snippet", async ({ page }) => {
    await page.goto("/demo/");
    await page.fill("#username", "octocat");
    await expect(page.locator("#snippet-md")).toContainText("octocat.svg");
    await expect(page.locator("#snippet-html")).toContainText("octocat.svg");
  });

  test("sample data label is visible", async ({ page }) => {
    await page.goto("/demo/");
    await expect(page.locator(".banner")).toContainText("Sample preview");
  });
});