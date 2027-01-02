// Checks TBML Composer's themes, share codes and shortcuts. Run: node tests/composer.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const page = readFileSync(new URL("../TbmlComposer/index.html", import.meta.url), "utf8").replaceAll("\r\n", "\n");
const code = /^\/\/ ---- Themes and keys\..*?^\/\/ ---- End of themes and keys ----$/ms.exec(page)[0];
const { THEMES, KEYS, LAYOUTS, resolveTheme, themeCode, readThemeCode, contrast, readKeys, writeKeys, pressedKeys, sameKeys, keysOf, clashes, keysCode, readKeysCode, ownKeys } =
  new Function(`${code}\nreturn { THEMES, KEYS, LAYOUTS, resolveTheme, themeCode, readThemeCode, contrast, readKeys, writeKeys, pressedKeys, sameKeys, keysOf, clashes, keysCode, readKeysCode, ownKeys };`)();

// Themes
assert.equal(THEMES.length, 36);
assert.equal(new Set(THEMES.map((t) => t.id)).size, 36);
for (const theme of THEMES) {
  for (const [key, hex] of Object.entries(resolveTheme(theme))) assert.match(hex, /^#([0-9a-f]{3}|[0-9a-f]{6})$/i, `${theme.id} ${key}`);
  const read = readThemeCode(themeCode(theme));
  assert.equal(read.name, theme.name);
  assert.equal(read.scheme, theme.scheme);
  for (const [key, hex] of Object.entries(read.tokens)) assert.equal(hex, theme.tokens[key]);
}
assert.equal(contrast("#ffffff", "#000000"), 21);
assert.equal(resolveTheme({ tokens: { accent: "#ffff00" } })["on-accent"], "#15161a");
for (const bad of ["", "hello", "ctm1:dim:x:fff", "ctm1:dark:x:zzz", "ctm1:dark:%E0:28292c,1a1a1c,3e3e41,ffffff,aaaaaa,696b77,818cf8"]) assert.throws(() => readThemeCode(bad), /theme code/);

// Shortcuts: no preset gives two actions the same keys
for (const layout of Object.keys(LAYOUTS)) {
  for (const id of Object.keys(LAYOUTS[layout].keys)) assert.ok(KEYS.some(([known]) => known === id), `${layout}: ${id}`);
  for (const [id] of KEYS) assert.deepEqual(clashes(id, keysOf(id, layout, {}), layout, {}), [], `${layout}: ${id}`);
}
const press = (key, mods = {}) => pressedKeys({ key, code: "", ctrlKey: false, metaKey: false, shiftKey: false, altKey: false, getModifierState: (name) => name === mods.graph, ...mods });
assert.ok(sameKeys(press("<", { shiftKey: true }), readKeys("shift+%3C")), "US keyboard");
assert.ok(sameKeys(press("<"), readKeys("shift+%3C")), "a keyboard with its own < key");
assert.ok(!sameKeys(press("D", { shiftKey: true }), readKeys("d")), "Shift counts for letters");
assert.equal(press("[", { ctrlKey: true, altKey: true, graph: "AltGraph" }).mod, false, "AltGr+8 types [");
assert.equal(press("Shift", { shiftKey: true }), null);
for (const [id, , , keys] of KEYS) assert.equal(writeKeys(readKeys(keys)), keys, id);

const own = { "sync.tap": "k", "global.redoAlternate": "none" };
assert.deepEqual(readKeysCode(keysCode("osu", own)), { layout: "osu", own });
assert.deepEqual(readKeysCode("csk1:composer:9:timeline.editWord=q;sync.tap=b").own, { "sync.tap": "b" }, "Composer's other actions are left out");
assert.deepEqual(readKeysCode("csk1:composer:9:timeline.toggleSnap=f").own, { "timeline.toggleSnap": "f", "timeline.toggleFollow": "none" }, "an imported key wins");
for (const bad of ["", "ctm1:x", "csk1:nope:9:", "csk1:constructor:9:", "csk1:composer:10:", "csk1:composer:9:sync.tap=hyper+b", "csk1:composer:9:sync.tap=%E0%A4%A"]) assert.throws(() => readKeysCode(bad), /code/);
assert.deepEqual(ownKeys({ "sync.tap": "%E0%A4%A", "global.undo": "u", nope: "x" }), { "global.undo": "u" });
console.log("ALL PASSED");
