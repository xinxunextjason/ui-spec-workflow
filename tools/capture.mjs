#!/usr/bin/env node
// 截图 + 无障碍树。用法：从本工具包根目录运行 node tools/capture.mjs <plan.json>。
import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';

const ACTIONS = ['click', 'hover', 'press', 'type', 'mouse', 'goto', 'localStorage'];
const NAME = /^[a-z0-9][a-z0-9_-]*$/i;
const SCHEMES = ['light', 'dark', 'no-preference'];
const WAIT_UNTIL = ['commit', 'domcontentloaded', 'load', 'networkidle'];

function nonnegative(value) {
  return Number.isFinite(value) && value >= 0;
}

function validateAction(item, action, baseUrl) {
  if (!action || typeof action !== 'object' || Array.isArray(action)) {
    throw new Error(`${item.id}: actions must be objects`);
  }
  const keys = Object.keys(action);
  const actionKeys = keys.filter(key => ACTIONS.includes(key));
  if (!keys.length || keys.some(key => key !== 'wait' && !ACTIONS.includes(key)) || actionKeys.length > 1) {
    throw new Error(`${item.id}: invalid action; combine at most one action with wait`);
  }
  const [key] = actionKeys;
  const value = action[key];
  if (Object.hasOwn(action, 'wait') && !nonnegative(action.wait)) throw new Error(`${item.id}: invalid wait`);
  if (key === 'goto') navigationUrl(value, baseUrl);
  if (['click', 'hover', 'press', 'type'].includes(key) &&
      (typeof value !== 'string' || (key !== 'type' && !value.trim()))) {
    throw new Error(`${item.id}: invalid ${key} action`);
  }
  if (key === 'mouse' && !(Array.isArray(value) && value.length === 2 && value.every(Number.isFinite))) {
    throw new Error(`${item.id}: mouse requires [x, y]`);
  }
  if (key === 'localStorage' && (!value || typeof value !== 'object' || Array.isArray(value) ||
      !Object.values(value).every(entry => typeof entry === 'string'))) {
    throw new Error(`${item.id}: localStorage needs an object with string values`);
  }
}

function readPlan(planPath) {
  const plan = JSON.parse(fs.readFileSync(planPath, 'utf8'));
  const baseUrl = new URL(plan.baseUrl);
  if (!['http:', 'https:'].includes(baseUrl.protocol)) throw new Error('baseUrl must use HTTP or HTTPS');
  if (typeof plan.outDir !== 'string' || !plan.outDir.trim()) throw new Error('outDir is required');
  const format = plan.format ?? 'jpg';
  const waitUntil = plan.waitUntil ?? 'domcontentloaded';
  if (!['jpg', 'png'].includes(format)) throw new Error('format must be jpg or png');
  if (!WAIT_UNTIL.includes(waitUntil)) throw new Error('invalid waitUntil');
  if (!nonnegative(plan.settle ?? 800)) throw new Error('invalid settle');
  const viewports = plan.viewports ?? [{ name: '1440', width: 1440, height: 900 }];
  const schemes = plan.schemes ?? ['light'];
  const pages = plan.pages;
  if (![viewports, schemes, pages].every(items => Array.isArray(items) && items.length)) {
    throw new Error('viewports, schemes and pages must be nonempty arrays');
  }
  if (!schemes.every(scheme => SCHEMES.includes(scheme))) throw new Error('invalid color scheme');
  for (const vp of viewports) {
    if (typeof vp?.name !== 'string' || !NAME.test(vp.name) ||
        ![vp.width, vp.height].every(size => Number.isInteger(size) && size > 0) ||
        !Number.isFinite(vp.dpr ?? 1) || (vp.dpr ?? 1) <= 0) {
      throw new Error('each viewport needs a safe name and positive integer dimensions');
    }
  }
  for (const item of pages) {
    if (typeof item?.id !== 'string' || !NAME.test(item.id)) throw new Error('each page needs a safe id');
    for (const [key, available] of [['viewports', viewports.map(vp => vp.name)], ['schemes', schemes]]) {
      if (item[key] !== undefined && (!Array.isArray(item[key]) || !item[key].length ||
          item[key].some(value => !available.includes(value)))) {
        throw new Error(`${item.id}: invalid ${key} filter`);
      }
    }
    if (item.path !== undefined) navigationUrl(item.path, baseUrl);
    if (!nonnegative(item.settle ?? 0) || !Array.isArray(item.actions ?? [])) {
      throw new Error(`${item.id}: invalid settle or actions`);
    }
    if (item.expectedStatus !== undefined && (!Number.isInteger(item.expectedStatus) ||
        item.expectedStatus < 100 || item.expectedStatus > 599)) {
      throw new Error(`${item.id}: expectedStatus must be an HTTP status code`);
    }
    for (const action of item.actions ?? []) validateAction(item, action, baseUrl);
    if (item.expectedStatus !== undefined && item.path === undefined &&
        !item.actions?.some(action => Object.hasOwn(action, 'goto'))) {
      throw new Error(`${item.id}: expectedStatus requires path or goto`);
    }
  }

  const names = new Set();
  const groups = [];
  for (const vp of viewports) {
    for (const scheme of schemes) {
      const shots = [];
      for (const item of pages) {
        if (item.viewports && !item.viewports.includes(vp.name)) continue;
        if (item.schemes && !item.schemes.includes(scheme)) continue;
        const name = `${item.id}-${vp.name}-${scheme}`;
        if (names.has(name.toLowerCase())) throw new Error(`duplicate output name: ${name}`);
        names.add(name.toLowerCase());
        shots.push({ item, name });
      }
      if (shots.length) groups.push({ vp, scheme, shots });
    }
  }
  if (!groups.length) throw new Error('no matching shots');
  return { ...plan, baseUrl, format, waitUntil, groups };
}

function navigationUrl(value, baseUrl) {
  if (typeof value !== 'string') throw new Error('path and goto must be strings');
  const url = new URL(value, baseUrl);
  if (!['http:', 'https:'].includes(url.protocol)) throw new Error('path and goto must use HTTP or HTTPS');
  return url.href;
}

async function navigate(page, value, plan, rec, expectedStatus) {
  const response = await page.goto(navigationUrl(value, plan.baseUrl), { waitUntil: plan.waitUntil, timeout: 60000 });
  rec.httpStatus = response?.status() ?? null;
  if (expectedStatus === undefined ? rec.httpStatus >= 400 : rec.httpStatus !== expectedStatus) {
    throw new Error(`HTTP ${rec.httpStatus ?? 'status unavailable'}${expectedStatus === undefined ? '' : ` (expected ${expectedStatus})`}`);
  }
}

async function runActions(page, plan, item, rec, finalGoto) {
  for (const action of item.actions ?? []) {
    if (action.click) await page.locator(action.click).first().click({ timeout: 8000 });
    else if (action.hover) await page.locator(action.hover).first().hover({ timeout: 8000 });
    else if (action.press) await page.keyboard.press(action.press);
    else if (Object.hasOwn(action, 'type')) await page.keyboard.type(action.type, { delay: 20 });
    else if (action.mouse) await page.mouse.move(...action.mouse, { steps: 8 });
    else if (Object.hasOwn(action, 'goto')) {
      await navigate(page, action.goto, plan, rec, action === finalGoto ? item.expectedStatus : undefined);
    }
    else if (action.localStorage) {
      await page.evaluate(kv => {
        for (const [key, value] of Object.entries(kv)) localStorage.setItem(key, value);
      }, action.localStorage);
    }
    if (action.wait) await page.waitForTimeout(action.wait);
  }
}

async function captureGroup(browser, plan, { vp, scheme, shots }, manifest) {
  let context, page;
  let previousFailed = false;
  try {
    for (const { item, name } of shots) {
      const rec = { id: item.id, viewport: vp.name, scheme, path: item.path ?? null, note: item.note ?? '', ok: false };
      let stage = 'navigation';
      try {
        const finalGoto = item.actions?.findLast(action => Object.hasOwn(action, 'goto'));
        if (previousFailed && item.path === undefined) {
          stage = 'continuation';
          throw new Error('previous shot failed; provide path to start an independent shot');
        }
        if (item.path !== undefined || !page) {
          if (context) await context.close();
          context = await browser.newContext({
            viewport: { width: vp.width, height: vp.height },
            deviceScaleFactor: vp.dpr ?? 1,
            isMobile: !!vp.mobile, hasTouch: !!vp.mobile,
            colorScheme: scheme, reducedMotion: plan.reducedMotion ?? 'no-preference',
            locale: plan.locale ?? 'en-US',
          });
          page = await context.newPage();
          await navigate(page, item.path ?? '', plan, rec, finalGoto ? undefined : item.expectedStatus);
        }
        stage = 'actions';
        await page.waitForTimeout(item.settle ?? plan.settle ?? 800);
        await runActions(page, plan, item, rec, finalGoto);
        stage = 'screenshot';
        const image = `${name}.${plan.format}`;
        await page.screenshot({
          path: path.join(plan.outDir, image), fullPage: !!item.fullPage,
          quality: plan.format === 'jpg' ? 82 : undefined,
        });
        rec.screenshot = image;
        if (plan.a11y !== false) {
          stage = 'a11y';
          const snapshot = await page.locator('body').ariaSnapshot({ timeout: 15000 });
          const file = `${name}.a11y.yaml`;
          fs.writeFileSync(path.join(plan.outDir, file), snapshot);
          rec.a11y = file;
        }
        rec.ok = true;
        previousFailed = false;
      } catch (error) {
        rec.failedStage = stage;
        rec.error = String(error.message).split('\n')[0];
        page = undefined;
        previousFailed = true;
      }
      manifest.push(rec);
      console.log(`${rec.ok ? 'ok ' : 'ERR'} ${name} ${rec.error ?? ''}`);
    }
  } finally {
    if (context) await context.close();
  }
}

async function main(planPath) {
  if (!planPath) throw new Error('usage: node tools/capture.mjs <plan.json>');
  const plan = readPlan(planPath);
  const candidates = ['/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'];
  const executablePath = process.env.CHROME_PATH || candidates.find(file => fs.existsSync(file));
  if (!executablePath) throw new Error('No Chrome found; set CHROME_PATH');
  fs.accessSync(executablePath, fs.constants.X_OK);
  fs.mkdirSync(plan.outDir, { recursive: true });
  const lock = path.join(plan.outDir, '.capture-lock');
  fs.mkdirSync(lock);
  const manifest = [];
  try {
    const reserved = ['manifest.json'];
    for (const group of plan.groups) {
      for (const { name } of group.shots) {
        reserved.push(`${name}.${plan.format}`);
        if (plan.a11y !== false) reserved.push(`${name}.a11y.yaml`);
      }
    }
    const existing = reserved.find(file => fs.lstatSync(path.join(plan.outDir, file), { throwIfNoEntry: false }));
    if (existing) throw new Error(`output already exists: ${existing}; use a new outDir`);
    const browser = await chromium.launch({ executablePath, headless: true });
    try {
      for (const group of plan.groups) await captureGroup(browser, plan, group, manifest);
    } finally {
      await browser.close();
    }
    fs.writeFileSync(path.join(plan.outDir, 'manifest.json'), JSON.stringify({
      baseUrl: plan.baseUrl.href, capturedAt: new Date().toISOString(), shots: manifest,
    }, null, 2), { flag: 'wx' });
  } finally {
    fs.rmdirSync(lock);
  }
  if (manifest.some(record => !record.ok)) process.exitCode = 1;
}

main(process.argv[2]).catch(error => {
  console.error(`ERROR ${error.message}`);
  process.exitCode = 1;
});
