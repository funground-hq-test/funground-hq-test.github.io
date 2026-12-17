// Opens the test site as a phone, runs one sketch, and fails if anything is wrong.
//   node check_test_site.mjs <path to playwright-core/index.mjs> [screenshot.png]
// CHROME: Chrome's path. CHROME_ARGS: extra flags, separated by | (to test a copy served from this computer).
import { pathToFileURL } from "node:url";

const SITE = "https://funground-hq-test.github.io";
const RUNNER = "https://funground-test-run.github.io";
const LIVE = /^https:\/\/funground-(hq|run)\.github\.io\//;
const [, , playwright, picture] = process.argv;
const { chromium } = await import(pathToFileURL(playwright).href);

const browser = await chromium.launch({ executablePath: process.env.CHROME ?? "/usr/bin/google-chrome",
  args: (process.env.CHROME_ARGS ?? "").split("|").filter(Boolean) });
const problems = [];
try {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true,
    ignoreHTTPSErrors: Boolean(process.env.CHROME_ARGS) });
  const page = await context.newPage();
  page.on("pageerror", (error) => problems.push(`error on the page: ${error.message}`));
  context.on("request", (request) => { if (LIVE.test(request.url())) problems.push(`asked the live site for ${request.url()}`); });

  await page.goto(`${SITE}/play/`);
  await page.waitForFunction(() => /@/.test(document.getElementById("fg-test-version")?.textContent ?? ""), null, { timeout: 30000 });
  const status = () => page.evaluate(() => document.querySelector(".play-status")?.textContent.trim() ?? "");
  await page.waitForFunction(() => /Ready|Running/.test(document.querySelector(".play-status")?.textContent ?? ""), null, { timeout: 180000 });
  console.log("status:", await status());
  await page.getByRole("button", { name: "Run", exact: true }).first().tap();
  await page.waitForFunction(() => /Running|finished|Done/i.test(document.querySelector(".play-status")?.textContent ?? ""), null, { timeout: 60000 });
  console.log("after Run:", await status());
  if (!page.frames().some((frame) => frame.url().startsWith(`${RUNNER}/preview.html`))) problems.push("the sketch is not running on the test runner");
  const strip = await page.evaluate(() => {
    const element = document.getElementById("fg-test-strip");
    element.style.pointerEvents = "auto";                 // elementFromPoint skips what lets taps through
    const box = element.getBoundingClientRect();
    const top = document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2);
    element.style.pointerEvents = "";
    return element.contains(top) ? element.innerText : null;
  });
  if (strip) console.log("strip:", strip);
  else problems.push("the Test site strip cannot be seen");
  const overflow = await page.evaluate(() => document.documentElement.scrollHeight - innerHeight);
  console.log("page taller than the screen by", overflow, "px");
  if (picture) await page.screenshot({ path: picture });
} catch (error) {
  problems.push(error.message);
} finally {
  await browser.close();
}
console.log(problems.length ? `PROBLEMS\n${[...new Set(problems)].join("\n")}` : "OK");
process.exitCode = problems.length ? 1 : 0;
