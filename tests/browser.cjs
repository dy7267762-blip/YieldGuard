// Standalone acceptance test. Run from the repository root with Node 24 and Playwright.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const url = "https://localhost:" + (process.env.WEB_PORT || 8443);
async function run() {
  const browser = await chromium.launch({
    channel: process.env.CHROME_CHANNEL || "chrome",
    headless: true,
  });
  const p = await browser.newPage({
    ignoreHTTPSErrors: true,
    viewport: { width: 1280, height: 920 },
  });
  const errors = [];
  const timings = {};
  p.on("pageerror", (e) => errors.push(e.message));
  p.on("console", (m) => {
    if (m.type() === "error") console.error(m.text());
  });
  const button = (name) => p.getByRole("button", { name, exact: true });
  const link = (name) => p.getByRole("link", { name, exact: true });
  const visible = (text) =>
    p.getByText(text, { exact: true }).first().waitFor({ timeout: 150000 });
  async function shot(name) {
    await p.evaluate(() => document.fonts.ready);
    await p.waitForTimeout(300);
    assert(
      await p.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth,
      ),
      "overflow at " + name,
    );
    await p.screenshot({ path: "docs/screenshots/" + name + ".png" });
    console.log("Verified", name);
  }
  async function login(name) {
    await p.locator("[name=username]").fill(name);
    await p
      .locator("[name=password]")
      .fill(process.env[name.toUpperCase() + "_PASSWORD"]);
    const start = Date.now();
    await button("Sign in").click();
    await visible("93.36%");
    await p.locator(".signal").first().waitFor();
    timings[name] = Date.now() - start;
  }
  try {
    await p.goto(url);
    await visible("Sign in");
    await shot("login");
    await login("engineer");
    assert.equal(await link("Approval").count(), 0);
    await shot("overview");
    await p.setViewportSize({ width: 375, height: 812 });
    await shot("mobile");
    await link("Feature rankings").click();
    await visible("S060");
    await shot("mobile-features");
    await p.setViewportSize({ width: 1280, height: 920 });
    await shot("features");
    await p.getByLabel("Search sensors").fill("S104");
    await visible("1–1 of 1");
    await p.getByRole("button", { name: "Investigate" }).first().click();
    await button("Open investigation").click();
    await button("Generate 8D draft").click();
    await visible("D8 · Closure and recognition");
    const caseURL = p.url();
    await p
      .getByLabel("Question", { exact: true })
      .fill("What belongs in D3 containment?");
    await button("Send question").click();
    await visible("8D · D3 Containment");
    await shot("workspace");
    await p
      .getByLabel("Team", { exact: true })
      .fill("Process engineer and quality manager to verify the S104 signal.");
    await button("Submit for approval").click();
    await visible("Pending");
    await button("Sign out").click();
    await login("manager");
    await link("Approval").click();
    await p.locator("a.case").first().click();
    assert.equal(p.url(), caseURL);
    await visible("Approve and close");
    await button("Approve and close").scrollIntoViewIfNeeded();
    await shot("approval");
    await button("Approve and close").click();
    await visible("Closed");
    await visible("Approved · manager");
    assert.deepEqual(errors, []);
    assert(Math.max(...Object.values(timings)) < 3000);
    fs.writeFileSync(
      "docs/evidence/browser.json",
      JSON.stringify(
        {
          loginToDataMs: timings,
          errors,
          checks: [
            "desktop",
            "mobile",
            "ranking search",
            "draft",
            "chat",
            "edit",
            "submit",
            "manager approval",
            "audit",
          ],
        },
        null,
        2,
      ) + "\n",
    );
    console.log(timings);
  } catch (e) {
    console.error(
      errors,
      await p
        .locator("body")
        .innerText()
        .then((t) => t.slice(0, 400)),
    );
    throw e;
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(e.message);
  process.exitCode = 1;
});
