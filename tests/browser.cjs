const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");
const { chromium, webkit, devices } = require("playwright");

const base = process.env.KBK_TEST_URL || "http://127.0.0.1:4173/";
const screenshots = process.env.KBK_SCREENSHOTS;
const engine = process.env.KBK_BROWSER === "webkit" ? webkit : chromium;
const executablePath = process.env.KBK_BROWSER_EXECUTABLE;
const widths = [[375, 667], [390, 844], [430, 932], [768, 1024], [1280, 800], [1440, 900]];

async function verifyLayout(page, width) {
  assert.equal(await page.locator("h1").count(), 1);
  const title = (await page.locator("h1").innerText()).replace(/\s+/g, " ");
  assert.equal(title, "Kyle Bryce Khedun");
  const layout = await page.evaluate(() => {
    const rect = document.querySelector("h1").getBoundingClientRect();
    const image = document.querySelector(".profile.mono");
    return {
      width: document.documentElement.scrollWidth,
      view: document.documentElement.clientWidth,
      headingInside: rect.left >= 0 && rect.right <= innerWidth,
      portraitReady: image.complete && image.naturalWidth > 0,
    };
  });
  assert.ok(layout.width <= layout.view, `Overflow at ${width}: ${JSON.stringify(layout)}`);
  assert.ok(layout.headingInside && layout.portraitReady, `Heading or portrait at ${width}`);
}

(async () => {
  const browser = await engine.launch({
    ...(executablePath ? { executablePath } : {}),
    ...(engine === chromium ? { args: ["--no-sandbox", "--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"] } : {}),
  });
  try {
    if (screenshots) await fs.mkdir(screenshots, { recursive: true });
    for (const [width, height] of widths) {
      const mobile = width < 651;
      const context = await browser.newContext({
        ...(mobile ? devices["iPhone 13"] : {}),
        viewport: { width, height },
        deviceScaleFactor: mobile ? 2 : 1,
      });
      const page = await context.newPage();
      const failures = [];
      page.on("pageerror", (error) => failures.push(error.message));
      page.on("response", (response) => {
        if (response.status() >= 400 && response.url().startsWith(base)) failures.push(`${response.status()} ${response.url()}`);
      });
      assert.equal((await page.goto(base)).status(), 200);
      await page.evaluate(() => document.fonts.ready);
      await verifyLayout(page, width);
      if (screenshots && [390, 1440].includes(width)) {
        await page.screenshot({path: path.join(screenshots, width === 390 ? "KBK_Mobile.png" : "KBK_Desktop.png")});
      }
      const colour = page.getByRole("button", { name: "Colour", exact: true });
      if (mobile) await colour.tap(); else await colour.click();
      assert.equal(await colour.getAttribute("aria-pressed"), "true");
      await colour.click();
      assert.equal(await colour.getAttribute("aria-pressed"), "false");

      if (width === 1440 && engine === chromium) {
        await page.locator(".hero-figure").hover({ position: { x: 110, y: 210 } });
        await page.waitForFunction(() => document.querySelector("[data-portrait]").dataset.engine);
        const renderer = await page.locator("[data-portrait]").getAttribute("data-engine");
        if (renderer === "webgl") {
          await page.locator(".portrait-canvas").waitFor({ state: "visible" });
        } else {
          const fallback = await page.locator(".profile.colour").evaluate((el) => getComputedStyle(el).maskImage);
          assert.match(fallback, /radial-gradient/);
        }
        await page.locator("h1").hover();
        await page.locator(".portrait-canvas").waitFor({ state: "hidden" });
        assert.equal(await page.locator(".is-pointer").count(), 0);
        console.log(`PASS desktop portrait reveal (${renderer})`);
      }

      if (width <= 900) {
        const menu = page.locator(".mobile-nav summary");
        const links = page.getByRole("navigation", { name: "Mobile navigation" });
        await menu.click();
        assert.equal(await page.locator(".mobile-nav").evaluate((el) => el.open), true);
        const touchLayout = await links.evaluate((el) => {
          const panel = el.getBoundingClientRect();
          return panel.left >= 0 && panel.right <= innerWidth && panel.bottom <= innerHeight
            && [...el.querySelectorAll("a")].every((link) => link.offsetHeight >= 44);
        });
        assert.ok(touchLayout, `Mobile menu geometry at ${width}`);
        await links.getByRole("link", { name: "About" }).press("Escape");
        assert.equal(await page.locator(".mobile-nav").evaluate((el) => el.open), false);
        assert.equal(await menu.evaluate((el) => el === document.activeElement), true);
        await menu.press("Enter");
        await links.getByRole("link", { name: "Projects" }).click();
        await page.waitForURL("**/#projects");
        assert.equal(await page.locator(".mobile-nav").evaluate((el) => el.open), false);
        assert.equal(await page.evaluate(() => document.activeElement.id), "projects");
      } else {
        await page.getByRole("navigation", { name: "Main navigation" }).getByRole("link", { name: "Projects" }).click();
        await page.waitForURL("**/#projects");
      }

      await page.waitForFunction(() => {
        const progress = document.querySelector(".site-header").style.getPropertyValue("--read");
        const desktop = document.querySelector(".desktop-nav");
        const activeLinks = document.querySelectorAll('.site-header a[aria-current="location"][href$="#projects"]');
        return Number(progress) > 0 && document.querySelector("#projects").classList.contains("chapter-entered")
          && activeLinks.length === 2 && (!desktop.offsetWidth || desktop.classList.contains("has-highlight"));
      });
      await page.getByRole("link", { name: "ExoCortexOS", exact: true }).click();
      assert.equal(await page.locator("h1").innerText(), "ExoCortexOS");
      assert.ok(await page.getByRole("button", { name: "Share project" }).isVisible());
      await page.goBack();
      const atlas = page.locator("[data-atlas]");
      await atlas.locator("summary").nth(1).click();
      await page.waitForFunction(() => document.querySelector("[data-atlas]").dataset.active === "knowledge");
      await atlas.locator("summary").nth(2).click();
      assert.equal(await atlas.locator("details[open]").count(), 1);
      await page.locator("[data-method] summary").first().press("Enter");
      assert.ok(await page.getByText("Start with a specific source of friction.", {exact: false}).isVisible());

      if (width === 390) {
        const draft = page.locator(".intro-draft");
        await draft.locator("summary").click();
        await draft.getByLabel("A few lines about your idea").fill("I can help review the prototype.");
        const [download] = await Promise.all([
          page.waitForEvent("download"),
          draft.getByRole("button", { name: "Download draft" }).click(),
        ]);
        const body = await fs.readFile(await download.path(), "utf-8");
        assert.match(body, /Hi Kyle,[\s\S]+I can help review the prototype/);
        await page.setViewportSize({ width: 844, height: 390 });
        await verifyLayout(page, 844);
      }
      assert.deepEqual(failures, []);
      console.log(`PASS ${width}×${height} ${mobile ? "(touch)" : ""}`);
      await context.close();
    }

    const noMotion = await browser.newPage({ reducedMotion: "reduce", viewport: { width: 1440, height: 900 } });
    await noMotion.goto(base);
    assert.equal(await noMotion.locator(".reading-progress").isVisible(), false);
    await noMotion.locator(".hero-figure").hover();
    assert.equal(await noMotion.locator(".portrait-canvas").isVisible(), false);
    assert.equal(await noMotion.evaluate(() => getComputedStyle(document.documentElement).scrollBehavior), "auto");
    assert.equal(await noMotion.locator(".hero h1 span").first().evaluate((el) => getComputedStyle(el).animationName), "none");
    await noMotion.close();

    const plain = await browser.newPage({ javaScriptEnabled: false, viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
    await plain.goto(base);
    await verifyLayout(plain, 390);
    await plain.locator(".mobile-nav summary").click();
    await plain.getByRole("navigation", { name: "Mobile navigation" }).getByRole("link", { name: "About" }).click();
    await plain.waitForURL("**/#about");
    assert.ok(await plain.getByRole("heading", { name: /could work better/ }).count());
    console.log("PASS reduced motion, JavaScript-disabled reading and anchor navigation");
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
