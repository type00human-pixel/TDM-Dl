"use strict";
const fs = require("node:fs");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const context = { window: {} };
vm.createContext(context);
vm.runInContext(fs.readFileSync("tdm_dl/ui/web/i18n.js", "utf8"), context);
const source = fs.readFileSync("tdm_dl/ui/web/app.js", "utf8");
vm.runInContext(
  source.slice(
    source.indexOf("const settingGroups ="),
    source.indexOf("function settingsPage()"),
  ) + ";window.groups=settingGroups;",
  context,
);
const i18n = context.window.TDM_I18N;
for (const [title, description, rows] of context.window.groups) {
  for (const text of [
    title,
    description,
    ...rows.flatMap((row) => [row[1], row[4]]),
  ].filter(Boolean)) {
    assert(i18n.thai[text], `Missing Thai UI string: ${text}`);
  }
}
assert.equal(i18n.text("Home", "th"), "หน้าหลัก");
assert.equal(i18n.text("Home", "en"), "Home");
assert.equal(i18n.text("Don Toliver", "th"), "Don Toliver");
assert.equal(i18n.text("3 items", "th"), "3 รายการ");
assert.equal(i18n.text("Show tracks", "th"), "แสดงรายการเพลง");
assert.equal(i18n.text("Retry download", "ja"), "再試行");
assert.equal(i18n.text("Downloading", "ja"), "ダウンロード中");
assert.equal(i18n.text("3 items", "ja"), "3 件");
const html = fs.readFileSync("tdm_dl/ui/web/index.html", "utf8");
assert(html.indexOf('src="i18n.js"') < html.indexOf('src="app.js"'));
console.log(
  "Thai settings-label coverage, language fallback, and script loading order passed.",
);

for (const language of ["th", "ja", "zh-CN", "es"]) {
  const dictionary = i18n.translations[language];
  assert.deepEqual(Object.keys(dictionary).sort(), Object.keys(i18n.thai).sort());
  assert(Object.values(dictionary).every((value) => value.trim()));
  assert.equal(i18n.text("Don Toliver", language), "Don Toliver");
  assert(source.includes('["' + language + '",'));
}
assert(!source.includes("⌘ K"));
assert(!source.includes("Saved albums and playlists,"));
