#!/usr/bin/env node
// tells.mjs - looks at a print piece's HTML source in headless Chrome and asks three questions that the
// look score tends to miss (and a fourth when you give it the client's words). No dependencies: drives
// Chrome over the DevTools protocol (needs Node 22+).
//
//   1. Repeats: three or more boxes that look identical and cover a big part of the piece.
//   2. Button shapes: a solid pill with a few words, which reads as a web button on paper.
//   3. Kurdish line height: Arabic-script text of two or more lines set tighter than 1.5 times its size.
//   4. With --brief: every line of visible text whose words are not in the brief (chatbots add taglines
//      nobody asked for). Numbers and the brief's own words don't count; case, accents and punctuation are
//      ignored; it works for Kurdish and Arabic (a tatweel, a joiner or a vowel mark doesn't make a word new).
//
// Usage:
//   node tells.mjs <html file> [--size=WIDTHxHEIGHT] [--brief=<text file>] [--json]
// --brief: a plain text file (UTF-8) with the words the client gave: names, dates, prices, the lines they wrote.
// The size defaults to the page's own @page size (an A3 page is about 1123x1587 CSS px), else 1080x1350.
// Exit 0: nothing found. Exit 1: something found, so it can be a gate. Exit 2: the page can't be loaded.
// Read each finding as a question for the designer, not a verdict: the page may have a reason.

import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";

const args = process.argv.slice(2);
const opts = Object.fromEntries(args.filter(a => a.startsWith("--")).map(a => {
  const [k, ...v] = a.replace(/^--/, "").split("=");
  return [k, v.length ? v.join("=") : true];
}));
const pos = args.filter(a => !a.startsWith("--"));
const fail = (msg, code = 2) => { console.error(msg); process.exit(code); };

if (!pos[0]) fail("Usage: node tells.mjs <html file> [--size=WIDTHxHEIGHT] [--brief=<text file>] [--json]");
if (typeof WebSocket === "undefined") fail("This script needs Node 22 or newer (global WebSocket).");
if (!fs.existsSync(pos[0])) fail(`I can't find the page: ${pos[0]}. Check the file name and try again.`);
let forced = null;
if (opts.size !== undefined) {
  const m = /^(\d+)x(\d+)$/i.exec(String(opts.size));
  if (!m) fail("The size must look like WIDTHxHEIGHT, for example --size=1080x1350.");
  forced = [Number(m[1]), Number(m[2])];
}
const target = pathToFileURL(path.resolve(pos[0])).href;

// The client's own words, for --brief. "--brief file" works as well as "--brief=file".
let briefWords = null;
if (opts.brief !== undefined) {
  const file = opts.brief === true ? pos[1] : opts.brief;
  if (!file) fail("--brief needs the file with the client's words, for example --brief=brief.txt.");
  if (!fs.existsSync(file)) fail(`I can't find the brief: ${file}. Check the file name and try again.`);
  briefWords = new Set(wordsOf(fs.readFileSync(file, "utf8")));
}

// Words without case, accents, punctuation, joiners, tatweel and vowel marks, so a word matches however it
// is typed ("5pm" and "5 pm" are the same words). Arabic yeh and kaf are folded onto the Kurdish letters, because that is a spelling check's job
// (rtl_text.py), not a reason to call a word new.
function wordsOf(text) {
  return text.normalize("NFD").replace(/[\u200b-\u200f\u202a-\u202e\u2066-\u2069\u0640\ufeff]/g, "").replace(/\p{M}/gu, "")
    .toLowerCase().replace(/[\u064a\u0649]/g, "\u06cc").replace(/\u0643/g, "\u06a9")
    .split(/[^\p{L}\p{N}]+|(?<=\p{N})(?=\p{L})|(?<=\p{L})(?=\p{N})/u).filter(Boolean);
}

function findChrome() {
  if (process.env.CHROME_PATH && fs.existsSync(process.env.CHROME_PATH)) return process.env.CHROME_PATH;
  const pf = process.env["PROGRAMFILES"] || "C:\\Program Files";
  const pf86 = process.env["PROGRAMFILES(X86)"] || "C:\\Program Files (x86)";
  const local = process.env.LOCALAPPDATA || "";
  const list = [
    `${pf}\\Google\\Chrome\\Application\\chrome.exe`, `${pf86}\\Google\\Chrome\\Application\\chrome.exe`,
    `${local}\\Google\\Chrome\\Application\\chrome.exe`, `${pf86}\\Microsoft\\Edge\\Application\\msedge.exe`,
    `${pf}\\Microsoft\\Edge\\Application\\msedge.exe`,
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium", "/usr/bin/chromium-browser",
  ];
  return list.find(p => p && fs.existsSync(p));
}
const chrome = findChrome();
if (!chrome) fail("Chrome or Edge not found. Set CHROME_PATH to the browser's file and try again.");

const profile = fs.mkdtempSync(path.join(os.tmpdir(), "dx-tells-"));
// On Windows the browser also downloads parts of its own straight into Temp and leaves them there when it
// closes early. TEMP and TMP send them to its folder, which is deleted at the end.
const proc = spawn(chrome, [
  "--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--no-first-run",
  "--no-default-browser-check", "--disable-gpu", "--hide-scrollbars", "--mute-audio",
  "--disable-extensions", "about:blank",
], { stdio: "ignore", env: { ...process.env, TEMP: profile, TMP: profile } });
// A browser that closes with an error before it is ready (a wrong CHROME_PATH, a missing library) is
// reported at once. Exit code 0 is a launcher handing over to the browser, so the wait goes on.
let closed = null;
proc.on("exit", (code, signal) => { if (code !== 0) closed = signal ? `stopped by ${signal}` : `exit code ${code}`; });

const sleep = ms => new Promise(r => setTimeout(r, ms));

// The browser's helpers use files in its folder a while longer, and Windows can't delete a file in use: under a
// second as a rule, 19 s with eight browsers side by side. rmSync gives up at once there, also with maxRetries,
// and can return without an error while the folder is still there, so try until it is gone.
async function deleteProfile() {
  const until = Date.now() + 60000;
  for (;;) {
    try { fs.rmSync(profile, { recursive: true, force: true }); } catch {}
    if (!fs.existsSync(profile)) return;
    if (Date.now() > until) return console.error(`Could not delete the browser's folder ${profile}: something still uses it.`);
    await sleep(100);
  }
}
async function devtoolsUrl() {
  const file = path.join(profile, "DevToolsActivePort");
  // A cold start on GitHub's machine once took longer than 15 s, so wait up to 60.
  const until = Date.now() + 60000;
  while (Date.now() < until) {
    if (fs.existsSync(file)) {
      const [port, wsPath] = fs.readFileSync(file, "utf8").trim().split("\n");
      if (port && wsPath) return `ws://127.0.0.1:${port}${wsPath}`;
    }
    if (closed) throw new Error(`${path.basename(chrome)} closed before it was ready (${closed}).`);
    await sleep(100);
  }
  throw new Error("Chrome did not start within 60 s (no DevToolsActivePort).");
}

let ws, nextId = 1;
const pending = new Map();
const listeners = [];
function send(method, params = {}, sessionId) {
  const id = nextId++;
  ws.send(JSON.stringify({ id, method, params, ...(sessionId ? { sessionId } : {}) }));
  return new Promise((resolve, reject) => pending.set(id, { resolve, reject, method }));
}
function waitEvent(name, sessionId, timeout = 30000) {
  return new Promise(resolve => {
    const l = { name, sessionId, resolve };
    listeners.push(l);
    setTimeout(() => { const i = listeners.indexOf(l); if (i >= 0) { listeners.splice(i, 1); resolve(null); } }, timeout);
  });
}

// ---- runs inside the page. Everything it needs is in here (it is sent as text). ----
function inspect(cfg) {
  const W = innerWidth, H = innerHeight, area = W * H;
  const px = v => parseFloat(v) || 0;
  const alpha = c => {
    if (!c || c === "transparent") return 0;
    const m = /^rgba?\(([^)]*)\)$/.exec(c);
    if (!m) return 1; // a colour function the browser kept as written (oklch, color()): it is a real colour
    const parts = m[1].split(/[,\/\s]+/).filter(Boolean);
    return parts.length > 3 ? Number(parts[3]) : 1;
  };
  const hasContent = el => el.textContent.trim().length > 0 || !!el.querySelector("img,svg,canvas,picture,video");
  const describe = el => {
    const cls = [...el.classList].slice(0, 2).map(c => "." + c).join("");
    let s = el.tagName.toLowerCase() + (el.id ? "#" + el.id : "") + cls;
    const t = el.textContent.replace(/\s+/g, " ").trim();
    if (t) s += ` ("${t.length > 28 ? t.slice(0, 28) + "..." : t}")`;
    return s;
  };
  const visible = (el, cs) => cs.display !== "none" && cs.visibility !== "hidden" && Number(cs.opacity) > 0.05;
  const all = [...document.body.querySelectorAll("*")].filter(el => !/^(SCRIPT|STYLE|LINK|META|TITLE|HEAD|BR)$/.test(el.tagName));
  const findings = [];

  // Boxes you can see: a fill, an image or a border, with something in them.
  const boxes = [];
  for (const el of all) {
    const cs = getComputedStyle(el);
    if (!visible(el, cs)) continue;
    const r = el.getBoundingClientRect();
    if (r.width < W * 0.08 || r.height < H * 0.05 || r.width * r.height > area * 0.7) continue;
    const fill = alpha(cs.backgroundColor) > 0.1 || cs.backgroundImage !== "none";
    const border = px(cs.borderTopWidth) > 0 && cs.borderTopStyle !== "none" && alpha(cs.borderTopColor) > 0.1;
    if (!(fill || border) || !hasContent(el)) continue;
    boxes.push({ el, cs, r });
  }
  const sig = ({ cs }) => [cs.backgroundColor, cs.backgroundImage, cs.borderTopLeftRadius, cs.borderBottomRightRadius,
    cs.borderTopWidth, cs.borderTopStyle, cs.borderTopColor].join("|");
  const groups = [];
  for (const b of boxes) {
    const g = groups.find(g => g.sig === sig(b) && Math.abs(g.w - b.r.width) <= 4 && Math.abs(g.h - b.r.height) <= 4);
    if (g) g.items.push(b); else groups.push({ sig: sig(b), w: b.r.width, h: b.r.height, items: [b] });
  }
  for (const g of groups) {
    // a box and the wrapper around it are one box, not two
    const items = g.items.filter(a => !g.items.some(b => b !== a && a.el.contains(b.el)));
    const covered = items.reduce((n, b) => n + b.r.width * b.r.height, 0) / area;
    if (items.length < 3 || covered < 0.15) continue;
    const pct = Math.round(covered * 100);
    findings.push({
      kind: "repeat",
      confidence: items.length <= 5 ? "likely" : "maybe",
      where: `${items.length} x ${describe(items[0].el).replace(/ \(.*$/, "")}, ${Math.round(g.w)}x${Math.round(g.h)} px each`,
      examples: items.slice(0, 4).map(b => describe(b.el)),
      count: items.length,
      coverage: pct,
      message: `${items.length} boxes look identical (same size, fill and corners) and cover ${pct}% of the piece. ` +
        "Three of the same box reads as a template, and none of them is the one to look at." +
        (items.length > 5 ? " If this is a real list or a table, it is fine." : ""),
      todo: "Make one the hero, vary the sizes, or turn the set into one object (a single shape with the names inside it).",
    });
  }

  // Buttons: a solid fill, fully rounded ends, a few words and no picture.
  for (const el of all) {
    const cs = getComputedStyle(el);
    if (!visible(el, cs)) continue;
    const r = el.getBoundingClientRect();
    if (r.height < 16 || r.height > H * 0.2 || r.width > W * 0.9 || r.width / r.height < 1.6) continue;
    if (alpha(cs.backgroundColor) < 0.9 || cs.backgroundImage !== "none") continue;
    const text = el.textContent.replace(/\s+/g, " ").trim();
    const words = text ? text.split(" ").length : 0;
    if (words < 1 || words > 6 || text.length > 40 || el.querySelector("img,svg,canvas,picture,video")) continue;
    const radii = ["TopLeft", "TopRight", "BottomRight", "BottomLeft"].map(k => cs["border" + k + "Radius"]);
    if (radii.some(v => v.includes("%"))) continue; // 50% makes an oval, a sticker: not a button
    if (Math.min(...radii.map(v => Math.min(px(v), r.height / 2))) < r.height * 0.45) continue;
    // a child of a pill that fills it is the same pill
    if (el.children.length === 1 && el.children[0].getBoundingClientRect().height >= r.height * 0.9) continue;
    const named = el.tagName === "BUTTON" || el.tagName === "A" || el.getAttribute("role") === "button" ||
      /btn|button|cta/i.test(el.getAttribute("class") || "");
    findings.push({
      kind: "button",
      confidence: named ? "sure" : "likely",
      where: describe(el),
      message: `A solid shape with rounded ends and ${words === 1 ? "one word" : words + " words"} in it. ` +
        "On paper that reads as a web button, but nobody can press it.",
      todo: "Set the words as part of the layout (a line of type, a rule, a stamp), or give the shape a job that belongs on paper.",
    });
  }

  // Kurdish and Arabic text: two or more lines need open line height.
  const arabic = /[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]/g;
  const letters = /[\p{L}]/gu;
  const blocks = new Map();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    if (!n.nodeValue.trim()) continue;
    let b = n.parentElement;
    while (b && getComputedStyle(b).display.startsWith("inline")) b = b.parentElement;
    if (!b || /^(SCRIPT|STYLE)$/.test(b.tagName)) continue;
    if (!blocks.has(b)) blocks.set(b, []);
    blocks.get(b).push(n);
  }
  for (const [b, nodes] of blocks) {
    const cs = getComputedStyle(b);
    if (!visible(b, cs)) continue;
    const text = nodes.map(n => n.nodeValue).join(" ");
    const nAr = (text.match(arabic) || []).length, nAll = (text.match(letters) || []).length;
    if (!nAll || nAr / nAll < 0.5) continue;
    const tops = [];
    for (const n of nodes) {
      const range = document.createRange();
      range.selectNodeContents(n);
      for (const q of range.getClientRects()) if (q.width > 1 && q.height > 1) tops.push(q.top);
    }
    tops.sort((a, c) => a - c);
    const fs = px(cs.fontSize);
    const lines = tops.reduce((cnt, t, i) => (i === 0 || t - tops[i - 1] > fs * 0.5 ? cnt + 1 : cnt), 0);
    if (lines < 2) continue; // one line of display text may be tight
    // "normal" has no number: measure the distance between lines instead
    let lh = px(cs.lineHeight);
    if (cs.lineHeight === "normal" || !lh) {
      const starts = tops.filter((t, i) => i === 0 || t - tops[i - 1] > fs * 0.5);
      lh = (starts[starts.length - 1] - starts[0]) / (starts.length - 1);
    }
    const ratio = lh / fs;
    if (ratio >= 1.495) continue;
    const shown = (Math.round(ratio * 100) / 100).toString();
    findings.push({
      kind: "kurdish-line-height",
      confidence: "sure",
      where: describe(b),
      lines,
      lineHeight: Number(shown),
      message: `Arabic-script text on ${lines} lines is set at line height ${shown}. Kurdish and Arabic need more room ` +
        "than Latin: the dots and marks reach into the line above.",
      todo: "Raise it to 1.55 to 1.85 for text (1.55 for headings), then look at the dots and marks for collisions.",
    });
  }

  // Lines of visible text for --brief: one per block, per <br> and per SVG <text> (Chrome gives each its own block).
  let lines;
  if (cfg.lines) {
    lines = [];
    const shown = n => {
      const p = n.parentElement;
      if (!p || getComputedStyle(p).visibility === "hidden") return false;
      for (let e = p; e && e !== document.documentElement; e = e.parentElement) {
        const c = getComputedStyle(e);
        if (c.display === "none" || Number(c.opacity) < 0.05) return false;
      }
      return !/^(SCRIPT|STYLE|NOSCRIPT)$/.test(p.tagName);
    };
    const blockOf = el => {
      let b = el;
      while (b && b !== document.body && getComputedStyle(b).display.startsWith("inline")) b = b.parentElement;
      return b || document.body;
    };
    const open = new Map(), order = [];
    const flush = e => {
      const t = e.parts.join(" ").replace(/\s+/g, " ").trim();
      if (t) lines.push({ text: t, where: describe(e.block) });
      e.parts = [];
    };
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      const isBr = n.nodeType === 1;
      if (isBr && n.tagName !== "BR") continue;
      const block = blockOf(isBr ? n.parentElement : n.parentElement);
      if (!isBr && !shown(n)) continue;
      if (!open.has(block)) { open.set(block, { block, parts: [] }); order.push(block); }
      const e = open.get(block);
      if (isBr) flush(e); else e.parts.push(n.nodeValue);
    }
    for (const b of order) flush(open.get(b));
  }
  return { findings, lines, text: cfg.text ? document.body.innerText : undefined };
}

function pageSizeFromCss() {
  // The size the page asks for with @page, in CSS pixels. null when it doesn't ask.
  const unit = { px: 1, mm: 96 / 25.4, cm: 96 / 2.54, in: 96, pt: 96 / 72, pc: 16 };
  const named = { A3: [297, 420], A4: [210, 297], A5: [148, 210], A6: [105, 148], B4: [250, 353], B5: [176, 250],
    letter: [8.5 * 25.4, 11 * 25.4], legal: [8.5 * 25.4, 14 * 25.4] };
  const len = t => { const m = /^([\d.]+)(px|mm|cm|in|pt|pc)$/.exec(t); return m ? Number(m[1]) * unit[m[2]] : null; };
  for (const sheet of document.styleSheets) {
    let rules;
    try { rules = sheet.cssRules; } catch { continue; }
    for (const r of rules) {
      if (r.constructor.name !== "CSSPageRule" || !r.style.size) continue;
      const t = r.style.size.trim().split(/\s+/).filter(x => !/^(landscape|portrait)$/i.test(x));
      const land = /landscape/i.test(r.style.size);
      let w, h;
      if (t.length === 2 && len(t[0]) && len(t[1])) { w = len(t[0]); h = len(t[1]); }
      else if (t.length === 1 && len(t[0])) { w = h = len(t[0]); }
      else if (t.length === 1 && named[t[0].toUpperCase()] || named[t[0]]) {
        const [a, b] = named[t[0].toUpperCase()] || named[t[0]];
        w = a * unit.mm; h = b * unit.mm;
        if (land) [w, h] = [h, w];
      }
      if (w && h) return [Math.round(w), Math.round(h)];
    }
  }
  return null;
}

async function main() {
  ws = new WebSocket(await devtoolsUrl());
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  ws.onmessage = ev => {
    const msg = JSON.parse(typeof ev.data === "string" ? ev.data : ev.data.toString());
    if (msg.id && pending.has(msg.id)) {
      const p = pending.get(msg.id); pending.delete(msg.id);
      msg.error ? p.reject(new Error(`${p.method}: ${msg.error.message}`)) : p.resolve(msg.result);
    } else if (msg.method) {
      for (const l of [...listeners]) {
        if (l.name === msg.method && (!l.sessionId || l.sessionId === msg.sessionId)) {
          listeners.splice(listeners.indexOf(l), 1); l.resolve(msg.params);
        }
      }
    }
  };

  const { targetId } = await send("Target.createTarget", { url: "about:blank" });
  const { sessionId } = await send("Target.attachToTarget", { targetId, flatten: true });
  const s = (m, p) => send(m, p, sessionId);
  await s("Page.enable");
  await s("Emulation.setDeviceMetricsOverride", { width: 1080, height: 1350, deviceScaleFactor: 1, mobile: false });
  const loaded = waitEvent("Page.loadEventFired", sessionId);
  const nav = await s("Page.navigate", { url: target });
  if (nav.errorText) throw Object.assign(new Error(`The page would not load (${nav.errorText}).`), { load: true });
  await loaded;
  await s("Runtime.evaluate", { expression: "document.fonts ? document.fonts.ready.then(() => true) : true", awaitPromise: true });

  let size = forced;
  if (!size) {
    const r = await s("Runtime.evaluate", { returnByValue: true, expression: `(${pageSizeFromCss.toString()})()` });
    size = r.result.value || [1080, 1350];
  }
  await s("Emulation.setDeviceMetricsOverride", { width: size[0], height: size[1], deviceScaleFactor: 1, mobile: false });
  await sleep(300);
  const r = await s("Runtime.evaluate", { returnByValue: true, awaitPromise: true,
    expression: `(${inspect.toString()})(${JSON.stringify({ text: !!opts["dump-text"], lines: !!briefWords })})` });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || "The check failed inside the page.");
  const { findings, lines, text } = r.result.value;
  await send("Target.closeTarget", { targetId });

  // The client never wrote these: lines with a word that is neither in the brief nor a number.
  const invented = [];
  if (briefWords) {
    const seen = new Map();
    for (const l of lines) {
      const all = wordsOf(l.text);
      const fresh = [...new Set(all.filter(x => !/\p{N}/u.test(x) && !briefWords.has(x)))];
      if (!fresh.length) continue;
      const key = all.join(" ");
      if (seen.has(key)) { seen.get(key).count++; continue; }
      const f = {
        kind: "text-not-in-brief", confidence: "likely", where: l.where, text: l.text, words: fresh, count: 1,
        message: `This text is not in the brief (new words: ${fresh.join(", ")}).`,
        todo: "Ask the client if they want it. If not, take it out. If yes, put it on the \"Text to check\" list in DESIGN.md.",
      };
      seen.set(key, f);
      invented.push(f);
    }
    findings.push(...invented);
  }

  const sizeText = `${size[0]}x${size[1]}`;
  if (opts.json) {
    console.log(JSON.stringify({ file: pos[0], size: sizeText, findings, ...(text !== undefined ? { text } : {}) }, null, 2));
  } else if (!findings.length) {
    console.log(`Checked ${pos[0]} at ${sizeText}: nothing found. (This only checks repeated boxes, button shapes and Kurdish line height${briefWords ? ", and that every line of text is in the brief" : ""}; the look score still needs your eyes.)`);
  } else {
    console.log(`Checked ${pos[0]} at ${sizeText}: ${findings.length} thing${findings.length === 1 ? "" : "s"} to look at. Read them as questions, not verdicts.\n`);
    findings.filter(f => f.kind !== "text-not-in-brief").forEach((f, i) => {
      console.log(`${i + 1}. [${f.kind}] (${f.confidence}) ${f.where}`);
      console.log(`   ${f.message}`);
      if (f.examples) console.log(`   e.g. ${f.examples.join("; ")}`);
      console.log(`   What to do: ${f.todo}\n`);
    });
    if (invented.length) {
      console.log("Text the brief doesn't have: check each line with the client\n");
      for (const f of invented) console.log(`  - ${f.text}${f.count > 1 ? `  (x${f.count})` : ""}\n      new words: ${f.words.join(", ")}`);
      console.log(`\n   What to do: ${invented[0].todo}\n`);
    }
  }
  process.exitCode = findings.length ? 1 : 0;
}

main()
  .catch(e => { console.error(e.load ? e.message : `Could not check the page: ${e.message || e}`); process.exitCode = 2; })
  .finally(async () => {
    try { await send("Browser.close"); } catch {}
    try { ws && ws.close(); } catch {}
    await sleep(300);
    try { proc.kill(); } catch {}
    await deleteProfile();
    setTimeout(() => process.exit(process.exitCode || 0), 200);
  });
