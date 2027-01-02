// Checks reading, writing and playing .tbml. Run: node tests/tbml.mjs (needs Google Chrome, for its XML reader)
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const source = readFileSync(new URL("../upgraded-lyrics.js", import.meta.url), "utf8").replaceAll("\r\n", "\n");
const take = (name, from = source) => {
  const [code, indent] = new RegExp(`^( *)function ${name}\\(.*?^\\1}$`, "ms").exec(from) || [];
  if (!code) throw new Error(`${name} not found`);
  return code.replaceAll(`\n${indent}`, "\n").trim();
};
// TBML Composer is one file with no build step, so it holds copies. They must not drift apart.
const composer = readFileSync(new URL("../TbmlComposer/index.html", import.meta.url), "utf8").replaceAll("\r\n", "\n");
for (const name of ["lastStarted", "beatAt", "parseTtmlTime", "parseTbml", "tbmlOf"])
  if (take(name) !== take(name, composer)) throw new Error(`${name} differs between upgraded-lyrics.js and TbmlComposer/index.html`);
const functions = ["lastStarted", "beatAt", "parseTtmlTime", "parseTbml", "tbmlOf", "findDrops"].map((name) => take(name)).join("\n");

const checks = () => {
  const failed = [];
  const check = (name, ok) => ok || failed.push(name);
  const rejects = (name, tbml, message) => {
    try { parseTbml(tbml); failed.push(`${name}: accepted`); } catch (err) { check(`${name}: "${err.message}"`, err.message === message); }
  };
  const file = (beats) => `<?xml version="1.0" encoding="UTF-8"?><tbml version="1.0"><body>${beats}</body></tbml>`;
  const good = [{ start: 42100, end: 42560, strength: 0.85, drop: false }, { start: 62560, end: 63020, strength: 1, drop: true }];

  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  check("round trip", same(parseTbml(tbmlOf(good, 185200)), good));
  check("drop left out means false, and beats are sorted", same(
    parseTbml(file('<beat begin="2s" end="2.5s" strength="0"/><beat begin="0:01.000" end="1500ms" strength="1"/>')),
    [{ start: 1000, end: 1500, strength: 1, drop: false }, { start: 2000, end: 2500, strength: 0, drop: false }]));
  rejects("broken XML", "<tbml><beat>", "Not a TBML file");
  rejects("empty file", "", "Not a TBML file");
  rejects("TTML", '<tt xmlns="http://www.w3.org/ns/ttml"/>', "Not a TBML file");
  rejects("no beats", file(""), "No beats in that file");
  rejects("bad time", file('<beat begin="x" end="1s" strength="1"/>'), "Beat 1: wrong begin or end");
  rejects("end before begin", file('<beat begin="2s" end="1s" strength="1"/>'), "Beat 1: wrong begin or end");
  for (const strength of ["1.1", "-0.1", "", "loud"])
    rejects(`strength "${strength}"`, file(`<beat begin="1s" end="2s" strength="${strength}"/>`), "Beat 1: strength must be 0 to 1");
  rejects("no strength", file('<beat begin="1s" end="2s"/>'), "Beat 1: strength must be 0 to 1");
  rejects("bad drop", file('<beat begin="1s" end="2s" strength="1" drop="yes"/>'), "Beat 1: drop must be true or false");

  trackBeats = good;
  check("silent before, between and after beats", [0, 50000, 70000].every((ms) => beatAt(ms) === 0));
  check("hits at its strength, then fades", beatAt(42100) === 0.85 && Math.abs(beatAt(42330) - 0.425) < 1e-9);
  check("a drop is 1.5x stronger once squared", Math.abs(beatAt(62560) ** 2 - 1.5) < 1e-9);

  const song = (...parts) => parts.flatMap(([beats, db]) => Array(beats).fill(db));
  check("finds the drop", same(findDrops(song([64, -10], [32, -3], [64, -10])), [[64, 96]]));
  check("no drop in an even song, or a short one", same(findDrops(song([200, -5])), []) && same(findDrops(song([10, -5])), []));
  document.title = "done";
  document.body.textContent = failed.length ? `FAILED\n${failed.join("\n")}` : "ALL PASSED";
};

const dir = mkdtempSync(join(tmpdir(), "tbml-"));
try {
  const page = join(dir, "test.html");
  writeFileSync(page, `<meta charset="utf-8"><body><script>let trackBeats; const DROP_BOOST = Math.sqrt(1.5);\n${functions}\n(${checks})()</script>`);
  const chrome = process.env.CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
  const html = execFileSync(chrome, ["--headless=new", "--disable-gpu", `--user-data-dir=${join(dir, "profile")}`, "--dump-dom", pathToFileURL(page).href], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"], timeout: 30000 });
  const result = /<body>(.*?)<\/body>/s.exec(html)?.[1].trim();
  console.log(result);
  if (result !== "ALL PASSED") process.exitCode = 1;
} finally {
  rmSync(dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
}
