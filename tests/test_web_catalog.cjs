"use strict";
const fs = require("node:fs");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const source = fs.readFileSync("tdm_dl/ui/web/app.js", "utf8");
const context = {state: {}};
vm.createContext(context);
vm.runInContext(source.slice(source.indexOf("function catalogItems("), source.indexOf("function catalogHeading(")), context);
const data = {items: [
  {id:"1", title:"Zulu", release_date:"2001-01-01", quality:"Lossless", track_count:10},
  {id:"2", title:"Alpha", release_date:"2026-01-01", quality:"Hi-Res", track_count:2},
  {id:"3", title:"Beta", release_date:"2010-01-01", quality:"", track_count:5}
]};
const ids = () => Array.from(context.catalogItems(data), item => item.id);
assert.deepEqual(ids(), ["2","3","1"]);
context.state.catalogDirection=1;
assert.deepEqual(ids(), ["1","3","2"]);
context.state.catalogSort="title";
assert.deepEqual(ids(), ["2","3","1"]);
context.state.catalogDirection=-1;
assert.deepEqual(ids(), ["1","3","2"]);
context.state.catalogSort="track_count";
assert.deepEqual(ids(), ["1","3","2"]);
context.state.catalogQuality="Hi-Res";
assert.deepEqual(ids(), ["2"]);
context.state.catalogQuality="Unknown";
assert.deepEqual(ids(), ["3"]);
context.state.catalogQuality="Low";
assert.deepEqual(ids(), []);
assert.equal(data.items[0].id,"1");
console.log("Catalog date/title/count sorting, quality filters, and source preservation passed.");

vm.runInContext(source.slice(source.indexOf("function formatDuration("), source.indexOf("function trackTable(")), context);
assert.equal(context.formatDuration(49212), "13:40:12");
assert.equal(context.formatDuration(240), "4:00");
assert.equal(context.formatDuration(undefined), "—");
context.state.catalogQuality="all";
context.state.catalogSort="duration";
context.state.catalogDirection=1;
const timed={items:[{id:"1",duration:900},{id:"2",duration:120},{id:"3",duration:3600}]};
assert.deepEqual(Array.from(context.catalogItems(timed), x=>x.id),["2","1","3"]);
context.state.catalogDirection=-1;
assert.deepEqual(Array.from(context.catalogItems(timed), x=>x.id),["3","1","2"]);
