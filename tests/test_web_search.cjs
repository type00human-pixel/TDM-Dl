"use strict";
// Run with node tests/test_web_search.cjs; no browser or account is required.
const fs = require("node:fs");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const source = fs.readFileSync("tdm_dl/ui/web/app.js", "utf8");
const context = {
  state: {
    version: 0,
    query: "old query",
    results: [1],
    filter: "Videos",
    selected: new Set(),
    account: { logged_in: true },
  },
  route: () => "home",
  render: () => {},
  call: async () => ({ sections: [] }),
};
vm.createContext(context);
vm.runInContext(
  source.slice(
    source.indexOf("function searchRank("),
    source.indexOf("function searchPage("),
  ),
  context,
);
const items = [
  { kind: "video", title: "2Chainz", artist: "Other" },
  { kind: "album", title: "2chainz", artist: "2 Chainz" },
  { kind: "artist", title: "2 Chainz" },
  { kind: "artist", title: "2 Chainz Tribute" },
];
context.items = items;
assert.equal(
  vm.runInContext('searchRank(items, "2chainz")[0].kind', context),
  "artist",
);
assert.equal(
  vm.runInContext('searchRank(items, "2 CHAINZ")[0].title', context),
  "2 Chainz",
);
context.items = [
  { kind: "album", title: "Other" },
  { kind: "track", title: "NITROUS" },
  { kind: "video", title: "Something else" },
];
assert.equal(
  vm.runInContext('searchRank(items, "nitrous")[0].kind', context),
  "track",
);
vm.runInContext(
  source.slice(source.indexOf("const esc ="), source.indexOf("const key =")),
  context,
);
vm.runInContext(
  source.slice(
    source.indexOf("function artistLink("),
    source.indexOf("function formatDuration("),
  ),
  context,
);
assert(
  vm
    .runInContext('artistLink({artist:"Don Toliver",artist_id:"77"})', context)
    .includes("#detail/artist/77"),
);
vm.runInContext(source.slice(source.indexOf("function qualityBadge("), source.indexOf("function trackTable(")), context);
context.tr = (value) => value;
context.art = () => "";
context.icon = () => "";
context.key = (m) => `${m.kind}:${m.id}`;
context.formatDuration = () => "3:00";
vm.runInContext(
  source.slice(
    source.indexOf("function artistTracks("),
    source.indexOf("function promotionCard("),
  ),
  context,
);
context.state.artistSection = "";
context.artist = {
  media: { kind: "artist", id: "77", title: "Artist" },
  sections: [
    {
      title: "Top Tracks",
      items: [{ id: "1", kind: "track", title: "Song", quality: "Hi-Res" }],
    },
    {
      title: "Credits",
      items: [{ id: "2", kind: "track", title: "Credit", quality: "Lossless" }],
    },
  ],
};
const artistHTML = vm.runInContext("artistPage(artist)", context);
assert(!artistHTML.includes("data-artist-tab"));
assert(artistHTML.includes("Hi-Res"));
assert(artistHTML.includes("Lossless"));
assert(artistHTML.includes('data-artist-section="Top Tracks"'));
assert(artistHTML.includes('data-artist-section="Credits"'));
assert(!source.includes('class="output-badge"'));
vm.runInContext(
  source.slice(
    source.indexOf("async function loadRoute()"),
    source.indexOf("async function enqueue("),
  ),
  context,
);
(async () => {
  await vm.runInContext("loadRoute()", context);
  assert.equal(context.state.query, "");
  assert.equal(context.state.results.length, 0);
  assert.equal(context.state.filter, "Top results");
  console.log(
    "Search relevance, compact artist names, Home clearing, and header badge checks passed.",
  );
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});

// Home/search cards must expose two sibling controls, never a link inside a button.
vm.runInContext(
  source.slice(source.indexOf("function card("), source.indexOf("function empty(")),
  context,
);
const homeCard = vm.runInContext(
  'card({kind:"album",id:"1",title:"Album",artist:"Don Toliver",artist_id:"77"})',
  context,
);
assert(homeCard.includes('data-open="album:1"'));
assert(homeCard.includes('href="#detail/artist/77"'));
assert(homeCard.indexOf('</button>') < homeCard.indexOf('class="artist-link"'));
assert(!homeCard.includes('<button class="card"'));
