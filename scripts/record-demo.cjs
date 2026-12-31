// Direct local fixture recording for runners without a CLI session daemon.
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require(require.resolve('playwright', {
  paths: [path.resolve(__dirname, '../motion'), __dirname],
}));

async function record() {
  const browser = await chromium.launch({executablePath: process.env.AI_CREATOR_CHROME});
  try {
    const viewport = {width: Number(process.argv[2] ?? 1280), height: Number(process.argv[3] ?? 720)};
    const page = await browser.newPage({viewport, recordVideo: {dir: '.', size: viewport}});
    const video = page.video();
    await page.goto(pathToFileURL(path.resolve(__dirname, '../examples/v020/web.html')).href);
    await page.waitForTimeout(1000);
    await page.locator('button').click();
    await page.locator('output', {hasText: '5050'}).waitFor();
    await page.waitForTimeout(2000);
    await page.close();
    await video.saveAs('web.webm');
    await video.delete();
  } finally {
    await browser.close();
  }
}
record().catch(error => {console.error(error); process.exitCode = 1;});
