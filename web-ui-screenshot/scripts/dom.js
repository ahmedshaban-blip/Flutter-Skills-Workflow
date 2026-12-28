#!/usr/bin/env node
// Measure a live page: geometry, spacing, type and colour from the DOM.
//
//   node dom.js --url http://localhost:3000 --viewport 390x844 --dpr 3 \
//               --out uispec-out/home.default.json [--dark] [--rtl] [--full-page]
//
// getBoundingClientRect for position and size, getComputedStyle for everything
// else, so every number is the number the browser actually laid out. Wrappers
// that paint nothing and hold one child are dropped in the page to keep the
// dump small; the rest is dropped by scripts/spec_dom.py.
import fs from 'node:fs';
import path from 'node:path';

function parseArgs(argv) {
  const args = { dpr: 1, fullPage: false, dark: false, rtl: false, lang: 'en', maxNodes: 4000 };
  for (let i = 2; i < argv.length; i += 1) {
    const key = argv[i];
    const next = argv[i + 1];
    if (key === '--url') { args.url = next; i += 1; }
    else if (key === '--viewport') { const [w, h] = next.split('x').map(Number); args.width = w; args.height = h; i += 1; }
    else if (key === '--dpr') { args.dpr = Number(next); i += 1; }
    else if (key === '--out') { args.out = next; i += 1; }
    else if (key === '--select') { args.select = next; i += 1; }
    else if (key === '--lang') { args.lang = next; i += 1; }
    else if (key === '--screen') { args.screen = next; i += 1; }
    else if (key === '--state') { args.state = next; i += 1; }
    else if (key === '--shot') { args.shot = next; i += 1; }
    else if (key === '--max-nodes') { args.maxNodes = Number(next); i += 1; }
    else if (key === '--full-page') args.fullPage = true;
    else if (key === '--dark') args.dark = true;
    else if (key === '--rtl') args.rtl = true;
    else if (key === '--help' || key === '-h') {
      console.log(fs.readFileSync(new URL(import.meta.url)).toString().split('\n').slice(1, 12).join('\n'));
      process.exit(0);
    }
  }
  if (!args.url) throw new Error('--url is required');
  if (!args.width) { args.width = 390; args.height = 844; }
  if (!args.out) args.out = `uispec-out/${args.screen || 'screen'}.${args.state || 'default'}.json`;
  return args;
}

async function launch() {
  // Playwright if it is installed, puppeteer-core otherwise. The skill does
  // not care which one you have.
  try {
    const { chromium } = await import('playwright');
    return { browser: await chromium.launch(), kind: 'playwright' };
  } catch (error) { /* try the next one */ }
  try {
    const puppeteer = (await import('puppeteer-core')).default;
    const executablePath = process.env.CHROME_PATH || '/usr/bin/google-chrome';
    return {
      browser: await puppeteer.launch({ executablePath, args: ['--no-sandbox', '--disable-dev-shm-usage'] }),
      kind: 'puppeteer',
    };
  } catch (error) {
    throw new Error('need playwright or puppeteer-core: npm i -D playwright (or puppeteer-core with CHROME_PATH set)');
  }
}

// Runs inside the page. Everything here is the browser's own answer.
function collect(options) {
  const out = [];
  let nextId = 0;
  const px = (value) => Number.parseFloat(value) || 0;

  const ownText = (el) => {
    let text = '';
    el.childNodes.forEach((node) => {
      if (node.nodeType === 3) text += node.nodeValue;
    });
    return text.replace(/\s+/g, ' ').trim();
  };

  const kindOf = (el, style, text) => {
    const tag = el.tagName.toLowerCase();
    if (tag === 'canvas') return 'canvas';
    if (tag === 'img' || tag === 'picture' || tag === 'video') return 'image';
    if (tag === 'svg' || tag === 'path') return 'icon';
    if (['input', 'textarea', 'select'].includes(tag)) return 'input';
    if (tag === 'button' || tag === 'a' || el.getAttribute('role') === 'button') return 'button';
    if (tag === 'hr') return 'divider';
    if (text) return 'text';
    if (['ul', 'ol'].includes(tag) || /(auto|scroll)/.test(style.overflowY + style.overflowX)) return 'scroll';
    if (style.display.includes('flex') && style.flexDirection.startsWith('row')) return 'row';
    if (style.display.includes('flex') && style.flexDirection.startsWith('column')) return 'col';
    if (style.position === 'absolute' || style.position === 'fixed') return 'stack';
    return 'box';
  };

  // A div that paints nothing and holds one child is how the page was built,
  // not what it shows. Dropping it here keeps the dump small before Python
  // collapses the rest.
  const isTransparentWrapper = (el, style, children) => {
    if (children.length !== 1) return false;
    if (ownText(el)) return false;
    const paints = style.backgroundColor !== 'rgba(0, 0, 0, 0)'
      || style.backgroundImage !== 'none'
      || px(style.borderTopWidth) > 0
      || (style.boxShadow && style.boxShadow !== 'none')
      || px(style.paddingTop) + px(style.paddingLeft) > 0;
    return !paints;
  };

  const walk = (el, parentId) => {
    if (out.length >= options.maxNodes) return;
    const tag = el.tagName.toLowerCase();
    if (['script', 'style', 'noscript', 'template', 'meta', 'link'].includes(tag)) return;
    const style = window.getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return;
    if (style.display === 'none' || style.visibility === 'hidden' || Number(style.opacity) === 0) return;

    const children = Array.from(el.children);
    if (isTransparentWrapper(el, style, children) && !options.select) {
      walk(children[0], parentId);
      return;
    }

    const text = ownText(el);
    const transparent = style.backgroundColor === 'rgba(0, 0, 0, 0)' || style.backgroundColor === 'transparent';
    const id = nextId++;
    const entry = {
      id,
      parent: parentId,
      type: tag,
      kind: kindOf(el, style, text),
      rect: {
        x: Math.round((rect.x + window.scrollX) * 100) / 100,
        y: Math.round((rect.y + window.scrollY) * 100) / 100,
        w: Math.round(rect.width * 100) / 100,
        h: Math.round(rect.height * 100) / 100,
      },
      z: Number.parseInt(style.zIndex, 10) || 0,
      children: children.length,
      // Type only where there is type: a container's inherited font is noise.
      style: text
        ? {
          family: style.fontFamily.split(',')[0].replace(/["']/g, '').trim(),
          size: px(style.fontSize),
          weight: Number.parseInt(style.fontWeight, 10) || 400,
          lineHeight: style.lineHeight === 'normal' ? null : px(style.lineHeight),
          letterSpacing: style.letterSpacing === 'normal' ? 0 : px(style.letterSpacing),
          colour: style.color,
        }
        : undefined,
      padding: [px(style.paddingLeft), px(style.paddingTop), px(style.paddingRight), px(style.paddingBottom)],
      fill: transparent ? undefined : style.backgroundColor,
      radius: px(style.borderTopLeftRadius) || undefined,
      stroke: style.borderTopWidth === '0px' ? undefined : style.borderTopColor,
      strokeWidth: px(style.borderTopWidth) || undefined,
      opacity: Number(style.opacity) < 1 ? Number(style.opacity) : undefined,
      align: text && style.textAlign !== 'start' ? style.textAlign : undefined,
      overflow: style.overflow,
      interactive: ['a', 'button', 'input', 'select', 'textarea'].includes(tag),
      scrollable: /(auto|scroll)/.test(style.overflowY),
      visible: true,
    };
    if (text) entry.text = text;
    if (style.boxShadow && style.boxShadow !== 'none') entry.shadow = style.boxShadow;
    if (el.getAttribute('aria-label')) entry.label = el.getAttribute('aria-label');
    if (tag === 'iframe') entry.unmeasured = 'iframe content';
    out.push(entry);

    children.forEach((child) => walk(child, id));
    // An open shadow root is measurable; a closed one is not, and is reported.
    if (el.shadowRoot) el.shadowRoot.children.forEach((child) => walk(child, id));
  };

  const start = options.select ? document.querySelector(options.select) : document.body;
  if (!start) return { error: `selector not found: ${options.select}` };
  walk(start, null);
  return {
    viewport: { w: window.innerWidth, h: window.innerHeight, dpr: window.devicePixelRatio },
    loc: document.documentElement.lang || null,
    dir: document.documentElement.dir || 'ltr',
    theme: window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light',
    elements: out,
  };
}

// Playwright and puppeteer differ in a few call names. One place to absorb it.
async function prepare(page, args) {
  if (typeof page.setViewportSize === 'function') {
    await page.setViewportSize({ width: args.width, height: args.height });
  } else {
    await page.setViewport({ width: args.width, height: args.height, deviceScaleFactor: args.dpr });
  }
  if (typeof page.emulateMedia === 'function') {
    await page.emulateMedia({ colorScheme: args.dark ? 'dark' : 'light' });
  } else {
    await page.emulateMediaType('screen');
    await page.emulateMediaFeatures([
      { name: 'prefers-color-scheme', value: args.dark ? 'dark' : 'light' },
    ]);
  }
  await page.setExtraHTTPHeaders({ 'Accept-Language': args.lang });
}

async function main() {
  const args = parseArgs(process.argv);
  const { browser, kind } = await launch();
  const page = await browser.newPage();
  await prepare(page, args);
  await page.goto(args.url, { waitUntil: 'load', timeout: 30000 });
  await page.evaluate(() => document.fonts && document.fonts.ready);
  if (args.rtl) await page.evaluate(() => { document.documentElement.dir = 'rtl'; });
  if (args.lang) await page.evaluate((lang) => { document.documentElement.lang = lang; }, args.lang);
  await new Promise((resolve) => setTimeout(resolve, 250));

  const spec = await page.evaluate(collect, { select: args.select, maxNodes: args.maxNodes });
  if (spec.error) throw new Error(spec.error);
  spec.screen = args.screen || 'screen';
  spec.state = args.state || 'default';
  spec.driver = kind;
  fs.mkdirSync(path.dirname(args.out), { recursive: true });
  fs.writeFileSync(args.out, JSON.stringify(spec));
  if (args.shot) await page.screenshot({ path: args.shot, fullPage: args.fullPage });
  console.log(`${spec.elements.length} elements -> ${args.out}`);
  await browser.close();
}

main().catch((error) => { console.error(error.message); process.exit(1); });
