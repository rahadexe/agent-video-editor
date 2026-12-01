// Read by every `npx remotion ...` command (studio, compositions, render).
import fs from 'fs';
import {Config} from '@remotion/cli/config';

// Prefer an installed Chrome. Remotion's downloaded headless shell is sometimes blocked or damaged on Windows
// ("spawn EFTYPE"), which breaks `npm run compositions` and renders. Set CHROME_PATH to pick a browser yourself;
// with none found, Remotion falls back to its own download. A --browser-executable flag still wins.
const candidates = [
  process.env.CHROME_PATH,
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium-browser',
  '/usr/bin/chromium',
];
const chrome = candidates.find((p): p is string => Boolean(p) && fs.existsSync(p as string));
if (chrome) {
  Config.setBrowserExecutable(chrome);
}
