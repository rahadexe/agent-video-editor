/**
 * Reusable Remotion Still Renderer for QA Spot-Checks
 *
 * Usage (from engine/):
 *   node scripts/render_still.mjs --comp StarterDemo16x9 --frames 15,60,120 --out ../outputs/video/previews/stills --scale 0.5
 */
import fs from 'fs';
import path from 'path';
import {fileURLToPath} from 'url';
import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition} from '@remotion/renderer';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ENGINE_DIR = path.resolve(__dirname, '..');

function detectChrome() {
  if (process.env.CHROME_PATH && fs.existsSync(process.env.CHROME_PATH)) {
    return process.env.CHROME_PATH;
  }
  const candidates = [
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/usr/bin/google-chrome',
    '/usr/bin/chromium-browser',
    '/usr/bin/chromium',
  ];
  return candidates.find((p) => fs.existsSync(p));
}

function parseArgs(argv) {
  const args = {
    comp: 'StarterDemo16x9',
    frames: '0',
    out: path.resolve(ENGINE_DIR, '../outputs/video/previews/stills'),
    scale: 0.5,
    chrome: detectChrome(),
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--comp' && argv[i + 1]) args.comp = argv[++i];
    else if (a === '--frames' && argv[i + 1]) args.frames = argv[++i];
    else if (a === '--out' && argv[i + 1]) args.out = path.resolve(argv[++i]);
    else if (a === '--scale' && argv[i + 1]) args.scale = Number(argv[++i]);
    else if (a === '--chrome' && argv[i + 1]) args.chrome = argv[++i];
  }
  return args;
}

const main = async () => {
  const opts = parseArgs(process.argv.slice(2));
  const frames = opts.frames
    .split(',')
    .map((s) => Number(s.trim()))
    .filter((n) => Number.isFinite(n) && n >= 0);

  if (frames.length === 0) {
    throw new Error('Provide at least one valid frame via --frames 0,60,120');
  }

  fs.mkdirSync(opts.out, {recursive: true});
  const browserExecutable = opts.chrome && fs.existsSync(opts.chrome) ? opts.chrome : undefined;

  const serveUrl = await bundle({
    entryPoint: path.resolve(ENGINE_DIR, 'src/index.ts'),
  });

  const composition = await selectComposition({
    serveUrl,
    id: opts.comp,
    browserExecutable,
  });

  for (const frame of frames) {
    const filename = `${opts.comp}_f${String(frame).padStart(5, '0')}.png`;
    const outPath = path.join(opts.out, filename);
    await renderStill({
      composition,
      serveUrl,
      output: outPath,
      frame,
      scale: opts.scale,
      browserExecutable,
    });
    console.log(`Rendered: ${outPath}`);
  }
};

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
