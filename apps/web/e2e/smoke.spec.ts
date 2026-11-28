import { expect, test } from "@playwright/test";

test.describe("Chakma AI E2E Smoke", () => {
  test("Script converter and Dataset explorer dialogs work", async ({ page }) => {
    await page.goto("/");
    await expect(page).toHaveTitle("Chakma AI");

    // Script converter
    await page.getByRole("button", { name: "Script converter" }).click();
    const convInput = page.locator("#convInput");
    await expect(convInput).toBeVisible();
    await convInput.fill("𑄟𑄪𑄃𑄨 𑄈𑄪𑄎𑄨।");
    const dialog = page.getByRole("dialog");
    await expect(dialog).toContainText("মুই খুজি।");
    await expect(dialog).toContainText("mui khuji.");
    await page.keyboard.press("Escape");
    await expect(dialog).toBeHidden();

    // Dataset explorer
    await page.getByRole("button", { name: "Dataset explorer" }).click();
    const dsDialog = page.getByRole("dialog");
    await expect(dsDialog).toBeVisible();
    await expect(dsDialog.locator("tbody tr").first()).toBeVisible({ timeout: 10_000 });
    await page.keyboard.press("Escape");
    await expect(dsDialog).toBeHidden();
  });

  test("Streams a reply, shows Details with references, persists across refresh, and deletes cleanly", async ({
    page,
  }) => {
    if (process.env.PLAYWRIGHT_MOCK_STREAM === "1") {
      await page.route("**/api/chat/stream", async (route) => {
        const body =
          'event: meta\ndata: {"provider":"ollama","model":"chakma-ai","detected_script":"latin","references":[{"en":"Hello","ccp":"𑄎𑄪𑄎𑄪","ccp_bn":"জুজু","ccp_roman":"Jujju"}]}\n\n' +
          'event: delta\ndata: {"text":"𑄟𑄪𑄃𑄨 "}\n\n' +
          'event: delta\ndata: {"text":"𑄉𑄧𑄟𑄴।"}\n\n' +
          'event: done\ndata: {"text":"𑄟𑄪𑄃𑄨 𑄉𑄧𑄟𑄴।","latency_ms":42}\n\n';
        await route.fulfill({
          status: 200,
          headers: { "content-type": "text/event-stream" },
          body,
        });
      });
    }

    await page.goto("/");
    await page.getByRole("button", { name: "Jujju! Kene asos?" }).click();

    await expect(page).toHaveURL(/\/chat\/.+/, { timeout: 15_000 });
    const convUrl = page.url();

    // Wait for streaming to finish and Details toggle to appear
    const detailsBtn = page.getByRole("button", { name: "Details" }).first();
    await expect(detailsBtn).toBeVisible({ timeout: 45_000 });
    await detailsBtn.click();
    await expect(page.getByText("Provider:")).toBeVisible();
    await expect(page.locator("table")).toBeVisible();

    // Refresh and confirm DB persistence
    await page.reload();
    await expect(page).toHaveURL(convUrl);
    await expect(page.getByText("Jujju! Kene asos?").first()).toBeVisible({ timeout: 10_000 });
    await expect(page.getByRole("button", { name: "Details" }).first()).toBeVisible({
      timeout: 10_000,
    });

    // Clean up test conversation via sidebar menu
    const sidebarLink = page.locator("aside a", { hasText: "Jujju! Kene asos?" }).first();
    await expect(sidebarLink).toBeVisible();
    const row = sidebarLink.locator("..");
    await row.hover();
    await row.getByRole("button", { name: "Conversation options" }).click({ force: true });
    await page.getByRole("menuitem", { name: "Delete" }).click();
    await expect(page).toHaveURL(/\/$/, { timeout: 10_000 });
  });

  test("Stop button aborts streaming mid-generation", async ({ page }) => {
    await page.goto("/");
    const input = page.getByPlaceholder("Message Chakma AI...");
    await input.fill("Tell me a long story about Chakma hills in detail.");
    await page.getByRole("button", { name: "Send message" }).click();

    const stopBtn = page.getByRole("button", { name: "Stop generating" });
    await expect(stopBtn).toBeVisible({ timeout: 10_000 });
    await stopBtn.click();

    await expect(page.getByText("Stopped", { exact: true })).toBeVisible({
      timeout: 10_000,
    });
    await expect(page.getByRole("button", { name: "Send message" })).toBeVisible({
      timeout: 10_000,
    });

    // Clean up test conversation
    const sidebarLink = page.locator("aside a", { hasText: "Tell me a long story" }).first();
    await expect(sidebarLink).toBeVisible({ timeout: 10_000 });
    const row = sidebarLink.locator("..");
    await row.hover();
    await row.getByRole("button", { name: "Conversation options" }).click({ force: true });
    await page.getByRole("menuitem", { name: "Delete" }).click();
    await expect(page).toHaveURL(/\/$/, { timeout: 10_000 });
  });
});
