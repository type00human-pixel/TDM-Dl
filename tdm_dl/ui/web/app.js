"use strict";
const paths = {
  home: "M3 10 12 3l9 7v11h-6v-7H9v7H3z",
  search: "M21 21l-5-5M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0",
  collection: "M4 4v16M9 4v16M14 4l6 16",
  explore: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M16 8l-3 5-5 3 3-5z",
  download: "M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5",
  settings:
    "M9 3h6l1 4 4 1v8l-4 1-1 4H9l-1-4-4-1V8l4-1zm6 9a3 3 0 1 0-6 0 3 3 0 0 0 6 0",
  left: "m14 6-6 6 6 6",
  right: "m10 6 6 6-6 6",
  close: "m6 6 12 12M6 18 18 6",
  pause: "M8 5v14M16 5v14",
  play: "m8 4 12 8-12 8z",
  music:
    "M9 18V5l11-2v13M9 8l11-2M9 18a3 3 0 1 1-3-3c2 0 3 1 3 3m11-2a3 3 0 1 1-3-3c2 0 3 1 3 3",
  arrow: "M6 18 18 6M6 6h12v12",
  grid: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
  table: "M3 4h18v16H3zM3 9h18M3 14h18M8 4v16",
  check: "m5 12 4 4L20 5",
  folder: "M3 6h7l2 3h9v12H3z",
  refresh: "M20 8a8 8 0 1 0 0 8M20 3v5h-5",
};
const icon = (name) =>
  `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[name] || paths.music}"/></svg>`;
const esc = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const key = (m) => `${m.kind}:${m.id}`;
const route = () => location.hash.slice(1) || "home";
const state = {
  bridge: null,
  preview: false,
  settingsHelp: {},
  library: { albums: [], playlists: [] },
  home: { sections: [], notice: "" },
  explore: { sections: [], title: "Explore" },
  artistSection: "",
  exploreExpanded: {},
  account: { logged_in: false, busy: true, name: "", error: "" },
  results: [],
  detail: null,
  settings: {},
  queue: { items: [], progress: 0, paused: false },
  selected: new Set(),
  filter: "Top results",
  query: "",
  loading: true,
  error: "",
  panel: false,
  version: 0,
};
const pending = new Map();
let requestCount = 0;
let toastTimer;
function call(action, payload = {}) {
  if (!state.bridge)
    return Promise.reject(
      new Error(
        "Open this interface through the desktop application to connect to TIDAL.",
      ),
    );
  return new Promise((resolve, reject) => {
    const id = String(++requestCount);
    const timeout = setTimeout(() => {
      pending.delete(id);
      reject(new Error("This request timed out. Please try again."));
    }, payload.deep ? 3600000 : payload.inspect ? 600000 : 90000);
    pending.set(id, { resolve, reject, timeout });
    state.bridge.request(id, action, JSON.stringify(payload));
  });
}
function tr(text) {
  return window.TDM_I18N
    ? window.TDM_I18N.text(text, state.settings.interface_language || "en")
    : text;
}
function translateUI() {
  if (window.TDM_I18N)
    window.TDM_I18N.apply(
      document.getElementById("app"),
      state.settings.interface_language || "en",
    );
}
function toast(message) {
  const el = document.getElementById("toast");
  el.textContent = tr(message);
  el.className = "show";
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (el.className = ""), 4500);
}
function art(m) {
  return `<div class="art ${m.kind === "artist" ? "artist-art" : m.kind === "video" ? "video-art" : ""}">${m.cover ? `<img src="${esc(m.cover)}" alt="" loading="lazy">` : `${icon("music").replace("<svg ", '<svg class="fallback" ')}`}<span class="card-arrow">${icon("arrow")}</span></div>`;
}
function card(m) {
  if (m.kind === "page")
    return `<button class="genre-card" data-go="explore/${encodeURIComponent(m.id)}">${esc(m.title)}${icon("arrow")}</button>`;
  return `<article class="card"><button class="card-main" data-open="${esc(key(m))}">${art(m)}<b class="card-name"><span title="${esc(m.title)}">${esc(m.title)}</span>${m.explicit ? '<span class="badge" title="Explicit content" aria-label="Explicit content">E</span>' : ""}</b></button><span class="sub">${m.artist ? artistLink(m) : esc(tr(m.kind.charAt(0).toUpperCase() + m.kind.slice(1)))}</span><small>${esc(m.kind.toUpperCase())}${["album", "playlist"].includes(m.kind) && m.duration > 0 ? " · " + formatDuration(m.duration) : ""}</small></article>`;
}
function empty(title, message, action = "search", label = "Search music") {
  return `<div class="empty">${icon("music")}<h2>${esc(title)}</h2><p>${esc(message)}</p><button class="button" data-action="${action}">${esc(label)}</button></div>`;
}
function section(
  title,
  items,
  sub = "",
  collection = true,
  sourceTitle = false,
) {
  return `<section><div class="section-head"><div><h2 ${sourceTitle ? "data-tidal" : ""}>${esc(title)}</h2>${sub ? `<p>${esc(sub)}</p>` : ""}</div>${collection ? `<button class="text-button" data-go="collection">View collection ${icon("right")}</button>` : `<div class="row-navigation"><button class="round" data-action="scroll-left" aria-label="Scroll ${esc(title)} left">${icon("left")}</button><button class="round" data-action="scroll-right" aria-label="Scroll ${esc(title)} right">${icon("right")}</button></div>`}</div><div class="cards ${collection ? "" : "home-row"}">${items.map(card).join("")}</div></section>`;
}
function render() {
  const r = route();
  document.getElementById("app").innerHTML =
    `<aside><a class="brand" href="#home" aria-label="TDM Downloader"><img class="brand-wordmark" src="tdm-wordmark.svg" alt="TDM Downloader"></a><nav>${[
      ["home", "Home"],
      ["search", "Search"],
      ["explore", "Explore"],
      ["collection", "Collection"],
      ["downloads", "Downloads"],
    ]
      .map(
        ([id, label]) =>
          `<a href="#${id}" class="${r === id || (id === "explore" && r.startsWith("explore/")) ? "active" : ""}">${icon(id === "downloads" ? "download" : id)}${label}${id === "downloads" ? `<em id="nav-count">${state.queue.items.length}</em>` : ""}</a>`,
      )
      .join(
        "",
      )}</nav><div class="sidebar-bottom"><a class="bottom-link ${r === "settings" ? "active" : ""}" href="#settings">${icon("settings")}Settings</a><a class="account" ${state.account.logged_in ? "data-tidal" : ""} href="#account"><span class="dot ${state.account.logged_in ? "" : "offline"}"></span>${state.preview ? "Design preview" : state.account.busy ? "Connecting to TIDAL…" : state.account.logged_in ? esc(state.account.name) : "Not signed in"}</a></div></aside><div class="shell">${state.preview ? '<div class="preview-banner">Design preview · TIDAL and downloads connect when opened in the desktop app.</div>' : ""}<header><button class="round" data-action="back" aria-label="Go back">${icon("left")}</button><button class="round" data-action="forward" aria-label="Go forward">${icon("right")}</button><form class="search" id="search-form">${icon("search")}<input id="query" aria-label="Search music" placeholder="Search or paste a TIDAL link" value="${esc(state.query)}"></form><div class="header-end"><button class="round" data-action="panel" aria-label="Open download queue">${icon("download")}</button>${state.account.logged_in ? `<a href="#account" class="avatar" aria-label="Open TIDAL account">${esc((state.account.name || "T").slice(0, 2).toUpperCase())}</a>` : `<button class="button primary" data-action="login" ${state.account.busy ? "disabled" : ""}>${state.account.busy ? "Connecting…" : "Log in"}</button>`}</div></header><main class="content" id="content">${content()}</main></div><div class="queue-footer"><button data-action="panel">${icon("download")}Download queue <small id="queue-count">${state.queue.items.length} items</small></button><div class="progress"><div id="footer-progress" style="width:${Math.max(0, state.queue.progress)}%"></div></div><small id="queue-mode">${state.queue.paused ? "Paused" : "Ready"}</small><button data-action="toggle_queue" aria-label="Pause or resume queue">${icon(state.queue.paused ? "play" : "pause")}</button></div>${state.panel ? `<div class="scrim" data-action="panel"></div><section class="queue-panel"><div class="section-head"><h2>Download queue</h2><button class="round" data-action="panel" aria-label="Close queue">${icon("close")}</button></div><div id="panel-queue">${queueRows()}</div><div class="toolbar"><a class="button" href="#downloads">View all downloads</a></div></section>` : ""}`;
  attachImageFallbacks();
  translateUI();
}
function content() {
  if (route() === "account") return accountPage();
  if (route() === "settings")
    return state.loading ? loadingPage() : settingsPage();
  if (
    !state.preview &&
    !state.account.logged_in &&
    route() !== "home" &&
    !route().startsWith("explore")
  ) {
    if (state.account.busy)
      return loadingPage("Connecting to your saved TIDAL account…");
    return empty(
      "Your music starts here",
      state.account.error ||
        "Log in to TIDAL to explore recommendations, search, and download music.",
      "login",
      "Log in to TIDAL",
    );
  }
  if (state.loading)
    return '<div class="loading" role="status" aria-live="polite"><div class="skeleton"></div><div class="skeleton"></div><div class="skeleton"></div><p>Loading your music…</p></div>';
  if (state.error)
    return empty(
      "Something needs attention",
      state.error,
      "retry",
      "Try again",
    );
  const r = route();
  if (r === "settings") return settingsPage();
  if (r === "downloads") return downloadPage();
  if (r === "explore" || r.startsWith("explore/")) return explorePage();
  if (r.startsWith("detail/")) return detailPage();
  if (r === "search") return searchPage();
  const { albums, playlists } = state.library;
  if (r === "collection")
    return `<p class="eyebrow">MADE PERSONAL</p><div class="section-head"><h1>Your collection</h1><button class="button" data-action="retry">${icon("refresh")}Refresh</button></div>${albums.length ? section("Saved albums", albums) : ""}${playlists.length ? section("Your playlists", playlists) : ""}${!albums.length && !playlists.length ? empty("Your collection starts here", "Search for an artist, album, or playlist to start downloading.") : ""}`;
  return `${!state.account.logged_in ? `<div class="account-summary"><div><b>Discover music on TIDAL</b><p>Explore public playlists and new releases. Log in to download your favorites.</p></div><button class="button primary" data-action="login">Log in</button></div>` : ""}${state.home.notice ? `<div class="notice">${esc(state.home.notice)} <button class="text-button" data-action="retry">Try again</button></div>` : ""}${state.home.sections.map((group) => section(group.title, group.items, "", false, true)).join("")}${!state.home.sections.length ? empty("Discover your next favorite", state.account.logged_in ? "Search for music or open your saved collection while recommendations are unavailable." : "Public recommendations will appear here when TIDAL is available.") : ""}`;
}
function loadingPage(message = "Loading your music…") {
  return `<div class="loading" role="status" aria-live="polite"><div class="skeleton"></div><div class="skeleton"></div><div class="skeleton"></div><p>${esc(message)}</p></div>`;
}
function accountPage() {
  const account = state.account;
  if (account.login_url && !account.logged_in) {
    return `<section class="settings login-panel"><p class="eyebrow">CONNECT YOUR TIDAL ACCOUNT</p><h1>Sign in to TIDAL</h1><p>1. Open TIDAL and approve this app in your browser.</p><p>2. Return here and check the connection.</p><div class="login-link">${esc(account.login_url)}</div><p class="muted">${tr("Link expires at")} ${new Date(account.expires_at * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}. ${tr("Your password is entered only on TIDAL.")}</p>${account.error ? `<div class="notice" role="status">${esc(account.error)}</div>` : ""}<div class="toolbar"><button class="button primary" data-action="open_login_link" ${account.busy ? "disabled" : ""}>Open TIDAL</button><button class="button" data-action="complete_login" ${account.busy ? "disabled" : ""}>${account.busy ? "Checking connection…" : "I've signed in · Check connection"}</button><button class="button" data-action="cancel_login" ${account.busy ? "disabled" : ""}>Cancel</button></div></section>`;
  }
  return `<div class="settings"><p class="eyebrow">YOUR TIDAL ACCOUNT</p><h1 ${account.logged_in ? "data-tidal" : ""}>${account.logged_in ? esc(account.name) : "Welcome to your music"}</h1><p>${account.logged_in ? "Signed in to TIDAL. Your saved session is restored when you open the app." : "Sign in securely in your browser. This application never asks for your password."}</p>${account.error ? `<div class="notice">${esc(account.error)}</div>` : ""}<div class="toolbar"><button class="button ${account.logged_in ? "" : "primary"}" data-action="${account.logged_in ? "logout" : "login"}" ${account.busy ? "disabled" : ""}>${account.busy ? "Connecting…" : account.logged_in ? "Log out" : "Log in to TIDAL"}</button>${account.logged_in ? '<a class="button" href="#home">Explore your music</a>' : ""}</div></div>`;
}
function searchRank(items, query) {
  const normalize = (value) =>
    String(value || "")
      .normalize("NFKD")
      .toLocaleLowerCase()
      .replace(/[^\p{L}\p{N}]/gu, "");
  const term = normalize(query);
  const priority = { artist: 0, album: 1, track: 2, playlist: 3, video: 4 };
  const score = (item) => {
    const title = normalize(item.title);
    const artist = normalize(item.artist);
    if (!term) return 0;
    return (
      (item.kind === "artist" && title === term ? 50 : 0) +
      (title === term
        ? 100
        : title.startsWith(term)
          ? 80
          : title.includes(term)
            ? 60
            : 0) +
      (artist === term ? 35 : artist.includes(term) ? 20 : 0)
    );
  };
  return items
    .map((item, index) => ({ item, index, score: score(item) }))
    .sort(
      (a, b) =>
        b.score - a.score ||
        (priority[a.item.kind] ?? 5) - (priority[b.item.kind] ?? 5) ||
        a.index - b.index,
    )
    .map(({ item }) => item);
}
function recentPanel() {
  if (!state.recent?.length) return "";
  return `<section class="recent"><div class="section-head"><h2>Recent searches</h2>
    <button class="button" data-tool="clear">Clear searches</button></div>
    <div class="pref-tools">${state.recent.map((term, i) =>
      `<span class="recent-term"><button data-tool="repeat" data-index="${i}" data-tidal>${esc(term)}</button>
       <button aria-label="Remove search" data-tool="delete" data-index="${i}">×</button></span>`).join("")}</div></section>`;
}

function searchPage() {
  const filters = [
    "Top results",
    "Profiles",
    "Albums",
    "Tracks",
    "Playlists",
    "Videos",
  ];
  const kinds = {
    Profiles: "artist",
    Artists: "artist",
    Albums: "album",
    Tracks: "track",
    Playlists: "playlist",
    Videos: "video",
  };
  const ranked = searchRank(state.results, state.query);
  const top = ["Top results", "All"].includes(state.filter);
  const results = top
    ? ranked
    : ranked.filter((m) => m.kind === kinds[state.filter]);
  let body = "";
  if (results.length && top) {
    body = "";
    for (const [title, kind] of Object.entries(kinds).filter(
      ([name]) => name !== "Artists",
    )) {
      const items = ranked.filter((m) => m.kind === kind);
      if (items.length) body += section(title, items.slice(0, 12), "", false);
    }
  } else if (results.length) {
    body =
      state.filter === "Tracks"
        ? trackTable(results)
        : `<div class="cards">${results.map(card).join("")}</div>`;
  } else
    body = empty(
      state.query ? "No matches found" : "What would you like to hear?",
      state.query
        ? "Try a different name or choose another result type."
        : "Search by track, artist, album, or playlist.",
    );
  return `<p class="eyebrow">FIND YOUR NEXT FAVORITE</p><h1>${state.query ? tr("Results for") + " “" + esc(state.query) + "”" : "Find your music"}</h1>${recentPanel()}<div class="filters">${filters.map((f) => `<button data-filter="${f}" class="${f === state.filter || (f === "Top results" && state.filter === "All") || (f === "Profiles" && state.filter === "Artists") ? "active" : ""}">${f}</button>`).join("")}</div>${body}`;
}
function artistLink(media) {
  return media.artist_id
    ? `<a class="artist-link" data-tidal href="#detail/artist/${encodeURIComponent(media.artist_id)}">${esc(media.artist)}</a>`
    : `<span data-tidal>${esc(media.artist)}</span>`;
}
function formatDuration(seconds) {
  if (!Number.isFinite(Number(seconds)) || Number(seconds) <= 0) return "—";
  seconds = Math.floor(Number(seconds));
  const minutes = Math.floor(seconds / 60);
  const tail = String(seconds % 60).padStart(2, "0");
  return seconds >= 3600
    ? `${Math.floor(seconds / 3600)}:${String(minutes % 60).padStart(2, "0")}:${tail}`
    : `${minutes}:${tail}`;
}
function qualityBadge(media) {
  const label = media.atmos && ["Low", "High"].includes(media.quality) ? "" : media.quality || "";
  const atmos = media.atmos ? '<span data-tidal class="audio-quality audio-quality--atmos">Atmos</span>' : "";
  if (!label) return atmos;
  const tone = {"Hi-Res": "hires", "Lossless": "lossless", "High": "high", "Low": "low"}[label] || "other";
  return `<span data-tidal class="audio-quality audio-quality--${tone}" title="${esc(tr("Source quality"))}: ${esc(label)}">${esc(label)}</span>${atmos}`;
}

function trackTable(items, albumView = false) {
  return `<div class="toolbar"><button class="button primary" data-action="download-selected">${icon("download")}Download selected <span id="selected-count">${state.selected.size || ""}</span></button></div><table class="tracks"><thead><tr><th><input type="checkbox" id="select-all" aria-label="Select all tracks" ${items.every((m) => state.selected.has(key(m))) ? "checked" : ""}></th><th class="track-number">#</th><th>Title</th>${albumView ? "" : '<th>Album</th><th class="quality-column">Quality</th>'}<th>Time</th><th></th></tr></thead><tbody>${items.map((m, index) => `<tr><td><input type="checkbox" data-select="${esc(key(m))}" aria-label="Select ${esc(m.title)}" ${state.selected.has(key(m)) ? "checked" : ""}></td><td class="track-number" data-tidal>${index + 1}</td><td><div class="track-title">${art(m)}<div><b>${esc(m.title)}${m.explicit ? '<span class="badge">E</span>' : ""}${albumView && m.atmos ? qualityBadge({atmos:true}) : ""}</b><small>${artistLink(m)}</small></div></div></td>${albumView ? "" : `<td class="muted album-cell" title="${esc(m.album)}">${esc(m.album)}</td><td class="quality-column">${qualityBadge(m) || "—"}</td>`}<td class="muted">${formatDuration(m.duration)}</td><td><button class="round" data-download="${esc(key(m))}" aria-label="Download ${esc(m.title)}">${icon("download")}</button></td></tr>`).join("")}</tbody></table>`;
}
function fileChecks(tracks, space) {
  const checked = tracks.filter(track => track.inspection);
  const missing = checked.filter(track => track.inspection.status === "Missing");
  return `<section class="file-checks">
    ${space ? `<p class="muted">${tr("Estimated audio size")} ≈ ${fileSize(space.estimated)} · ${tr("Free space")} ${space.free < 0 ? "—" : fileSize(space.free)}
      ${space.free >= 0 && space.free < space.estimated + 33554432 ? `<b class="file-warning">${tr("Insufficient disk space")}</b>` : ""}</p>` : ""}
    <div class="file-actions"><button class="button" data-inspect="scan">${tr("Preview and check files")}</button>
      <button class="button" data-inspect="deep">${tr("Full audio check")}</button>
      ${missing.length ? `<button class="button primary" data-inspect="missing">${tr("Download missing tracks")} (${missing.length})</button>` : ""}
      ${checked.length ? `<strong>${tr("Missing tracks")} · ${missing.length} / ${checked.length}</strong>
      <button class="button" data-inspect="filter" aria-pressed="false">${tr("Show missing only")}</button>
      <button class="button" data-inspect="close">${tr("Hide preview")}</button>` : ""}
    </div>
    ${checked.length ? `<p class="muted">${tr("Estimated paths in the download folder. Audio properties describe the saved file, not the original source.")}</p>
    <div class="file-results">${checked.map(track => {
      const info = track.inspection;
      return `<article class="file-result" data-missing="${info.status === "Missing"}">
        <div><b data-tidal>${esc(info.number)} · ${esc(track.title)}</b>
        <small data-tidal>${[track.artist, track.album, info.isrc && "ISRC " + info.isrc, track.quality].filter(Boolean).map(esc).join(" · ")}</small>
        <code data-tidal>${esc(info.filename || "—")}</code>
        ${info.actual ? `<small>${tr("Saved file")} · <span data-tidal>${esc(info.actual)}</span></small>` : ""}
        ${info.tags ? `<small>${tr("File tags")} · <span data-tidal>${esc(info.tags)}</span></small>` : ""}</div>
        <div><b class="${info.status === "File found" ? "file-ok" : "file-warning"}">${esc(tr(info.status))}</b>
        <small data-tidal>${esc(info.audio || "")}</small></div>
      </article>`;
    }).join("")}</div>` : ""}
  </section>`;
}

function detailPage() {
  const d = state.detail;
  if (!d)
    return empty(
      "Choose an album",
      "Search or open an album from your collection.",
    );
  const m = d.media;
  if (m.kind === "artist" && d.sections) return artistPage(d);
  const tracks = d.items.filter((m) => m.kind === "track");
  return `<div class="hero">${art(m)}<div><p class="eyebrow">${esc(tr(m.kind.charAt(0).toUpperCase() + m.kind.slice(1)))}</p><h1>${esc(m.title)}</h1><p>${artistLink(m)}${d.items.length ? " · " + d.items.length + " " + tr("tracks") : ""}${m.duration > 0 ? " · " + formatDuration(m.duration) : ""}</p>${m.kind === "album" ? `<div class="album-meta">${m.release_date ? `<span data-tidal>${esc(m.release_date.slice(0, 4))}</span>` : ""}${qualityBadge({...m, atmos: m.atmos || tracks.some(t => t.atmos)})}</div>` : ""}</div></div><div class="toolbar"><button class="button primary" data-download="${esc(key(m))}">${icon("download")}${esc(tr("Download " + m.kind))}</button><span class="aside-note">${tr("Saved as")} ${m.kind === "video" ? (state.settings.video_convert_mp4 ? tr("MP4 video") : tr("Original video (.ts)")) : state.settings.audio_format === "alac" ? "Apple Lossless (.m4a)" : tr("Original audio")} · <a href="#settings">Change</a></span></div>${d.limited ? '<div class="notice">Showing the first 100 items. Download the whole album or playlist to include all items.</div>' : ""}${m.kind === "video" && !state.settings.video_download ? `<div class="notice">Video downloads are turned off. <a href="#settings">Enable video downloads in Preferences.</a></div>` : ""}${tracks.length ? fileChecks(tracks, m.space) + trackTable(tracks, m.kind === "album") : m.kind === "video" ? `<p class="muted">${tr("Music video")} · ${formatDuration(m.duration)} · ${tr("Video quality")}: ${esc(state.settings.quality_video)}p. <a href="#settings">Video settings</a></p>` : `<div class="cards">${d.items.map(card).join("")}</div>`}`;
}
function explorePage() {
  const page = state.explore;
  return `<h1 ${route() === "explore" ? "" : "data-tidal"}>${esc(page.title || "Explore")}</h1>${route() !== "explore" ? '<div class="toolbar"><a class="button" href="#explore">All genres & moods</a></div>' : ""}${page.sections
    .map((group) => {
      if (group.featured)
        return `<section><h2 data-tidal>${esc(group.title)}</h2><div class="featured-row">${group.items.map(promotionCard).join("")}</div></section>`;
      if (group.items.every((m) => m.kind === "page"))
        return `<section><div class="section-head"><h2 data-tidal>${esc(group.title)}</h2><button class="text-button" data-explore-section="${esc(group.title)}">${state.exploreExpanded[group.title] ? "Show less" : "View all"}</button></div><div class="${state.exploreExpanded[group.title] ? "genre-grid" : "genre-row"}">${group.items.map(card).join("")}</div></section>`;
      return section(group.title, group.items, "", false, true);
    })
    .join(
      "",
    )}${!page.sections.length ? empty("Nothing here yet", "Try another category or refresh this page.", "retry", "Try again") : ""}`;
}
function artistTracks(items) {
  return `<table class="tracks artist-tracks"><colgroup><col class="artist-title-col"><col><col class="artist-quality-col"><col class="artist-time-col"><col class="artist-action-col"></colgroup><thead><tr><th>Title</th><th>Album</th><th class="quality-column">Quality</th><th>Time</th><th></th></tr></thead><tbody>${items.map((m) => `<tr><td><div class="track-title">${art(m)}<div><b>${esc(m.title)}${m.explicit ? '<span class="badge" title="Explicit content">E</span>' : ""}</b><small>${artistLink(m)}</small></div></div></td><td class="muted album-cell" title="${esc(m.album)}">${esc(m.album)}</td><td class="quality-column">${qualityBadge(m) || "—"}</td><td>${formatDuration(m.duration)}</td><td><button class="round" data-download="${esc(key(m))}" aria-label="Download ${esc(m.title)}">${icon("download")}</button></td></tr>`).join("")}</tbody></table>`;
}
function artistPage(d) {
  if (d.catalog) return artistCatalog(d);
  const m = d.media;
  const groups = d.sections.filter(
    (group) => !state.artistSection || group.title === state.artistSection,
  );
  return `<div class="hero">${art(m)}<div><p class="eyebrow">ARTIST</p><h1>${esc(m.title)}</h1></div></div><div class="toolbar"><button class="button primary" data-download="${esc(key(m))}">${icon("download")}Download artist</button>${state.artistSection ? '<button class="button" data-artist-section="">Back to artist</button>' : ""}${artistViewToggle(false)}</div>${groups.map((group) => `<section><div class="section-head"><h2 data-tidal>${esc(group.title)}</h2>${!state.artistSection && (group.has_more || group.items.length > 6 || ["Top Tracks", "Credits"].includes(group.title)) ? `<button class="text-button" data-artist-section="${esc(group.title)}">View all</button>` : ""}</div>${["Top Tracks", "Credits"].includes(group.title) ? artistTracks(group.items) : `<div class="cards ${state.artistSection ? "" : "home-row"}">${group.items.map(card).join("")}</div>`}${state.artistSection && group.has_more ? `<div class="toolbar"><button class="button" data-artist-more="${esc(group.title)}">Load more</button></div>` : ""}</section>`).join("")}`;
}
function artistViewToggle(table) {
  return `<div class="view-toggle" aria-label="Artist display"><button class="round ${!table ? "active" : ""}" data-artist-view="groups" aria-label="Grouped view" title="Grouped view">${icon("grid")}</button><button class="round ${table ? "active" : ""}" data-artist-view="catalog" aria-label="All releases table" title="All releases table">${icon("table")}</button></div>`;
}
function catalogItems(d) {
  const field = state.catalogSort || "release_date";
  const direction = state.catalogDirection || -1;
  const quality = state.catalogQuality || "all";
  return d.items
    .filter(
      (item) => quality === "all" || (item.quality || "Unknown") === quality,
    )
    .slice()
    .sort((a, b) => {
      const left = a[field] ?? "";
      const right = b[field] ?? "";
      const comparison =
        ["track_count", "duration"].includes(field)
          ? Number(left) - Number(right)
          : String(left).localeCompare(String(right), undefined, {
              numeric: true,
              sensitivity: "base",
            });
      return direction * comparison || String(a.id).localeCompare(String(b.id));
    });
}
function catalogHeading(field, label) {
  const active = (state.catalogSort || "release_date") === field;
  const ascending = state.catalogDirection === 1;
  return `<th aria-sort="${active ? (ascending ? "ascending" : "descending") : "none"}"><button data-catalog-sort="${field}">${tr(label)} <span aria-hidden="true">${active ? (ascending ? "↑" : "↓") : "↕"}</span></button></th>`;
}
function artistCatalog(d) {
  const m = d.media;
  const items = catalogItems(d);
  return `<div class="hero">${art(m)}<div><p class="eyebrow">ARTIST</p><h1>${esc(m.title)}</h1></div></div><div class="toolbar"><button class="button primary" data-action="download-selected">${icon("download")}Download selected</button>${artistViewToggle(true)}</div><div class="section-head"><h2>All releases</h2><label class="catalog-quality">${tr("Source quality")} <select id="catalog-quality"><option value="all">${tr("All qualities")}</option>${["Hi-Res", "Lossless", "High", "Low", "Unknown"].map((q) => `<option value="${q}" ${(state.catalogQuality || "all") === q ? "selected" : ""}>${q === "Unknown" ? tr("Unknown") : q}</option>`).join("")}</select></label><span class="muted">${items.length} ${tr("releases")}</span></div>${d.limited ? '<div class="notice">Showing the first 10,000 releases per category.</div>' : ""}<table class="tracks release-table"><thead><tr><th><input type="checkbox" id="select-all" aria-label="Select all releases" ${items.length && items.every((item) => state.selected.has(key(item))) ? "checked" : ""}></th>${catalogHeading("title", "Title")}${catalogHeading("release_group", "Type")}${catalogHeading("release_date", "Release date")}${catalogHeading("track_count", "Tracks")}${catalogHeading("duration", "Time")}${catalogHeading("quality", "Quality")}<th></th></tr></thead><tbody>${items.map((item) => `<tr><td><input type="checkbox" data-select="${esc(key(item))}" aria-label="Select ${esc(item.title)}" ${state.selected.has(key(item)) ? "checked" : ""}></td><td><button class="release-title" data-open="${esc(key(item))}" data-tidal>${art(item)}<span>${esc(item.title)}${item.explicit ? '<span class="badge">E</span>' : ""}</span></button></td><td>${esc(tr(item.release_group || "Album"))}</td><td data-tidal>${esc(item.release_date || "—")}</td><td>${item.track_count || "—"}</td><td data-tidal>${formatDuration(item.duration)}</td><td data-tidal>${qualityBadge(item) || "—"}</td><td><button class="round" data-download="${esc(key(item))}" aria-label="Download ${esc(item.title)}">${icon("download")}</button></td></tr>`).join("")}</tbody></table>`;
}
async function openSharedMedia(text) {
  const reference = await call("resolve_link", { text });
  if (reference?.kind && reference.id) {
    state.query = "";
    navigate(`detail/${reference.kind}/${reference.id}`);
    return true;
  }
  return false;
}
function promotionCard(m) {
  const attributes =
    m.kind === "external"
      ? `href="${esc(m.id)}"`
      : m.kind === "page"
        ? `data-go="explore/${encodeURIComponent(m.id)}"`
        : `data-open="${esc(key(m))}"`;
  const tag = m.kind === "external" ? "a" : "button";
  return `<${tag} class="card promotion-card" ${attributes}>${art(m)}<small class="promotion-label">${esc(m.eyebrow || "TIDAL")}</small><b>${esc(m.title)}</b><span class="sub">${esc(m.artist)}</span></${tag}>`;
}
let downloadFilter = "All";
let historyQuery = "";
let historyOffset = 0;
let historyRows = [];
let historyRequest = 0;

function fileSize(bytes) {
  if (bytes >= 1e9) return (bytes / 1e9).toFixed(2) + " GB";
  return (bytes / 1e6).toFixed(2) + " MB";
}

function errorHelp(reason) {
  const action = {
    "Insufficient disk space": "Free space and retry",
    "Folder access denied": "Choose a writable folder",
    "Stereo stream received": "Try another release or disable Atmos for stereo",
    "Atmos track not found": "Try another release or disable Atmos for stereo",
    "Atmos stream unavailable": "Try another release or disable Atmos for stereo",
    "Cannot verify Dolby Atmos": "Check FFmpeg support for E-AC-3 JOC",
    "Conversion failed": "Check FFmpeg and the output format",
    "Stream unavailable": "Check account access and source availability",
    "Rate limited": "Wait and reduce concurrent downloads",
    "Connection interrupted": "Check your connection and retry",
    "File or network error": "Check the network and download folder"
  };
  const known = Object.hasOwn(action, reason);
  return tr(known ? reason : "Transfer failed") + " — " + tr(known ? action[reason] : "Check the network and download folder");
}

function downloadSummary() {
  const counts = new Map();
  for (const job of state.queue.items) {
    for (const row of job.tracks?.length ? job.tracks : [job]) {
      const status = downloadStatus(row.status);
      counts.set(status, (counts.get(status) ?? 0) + 1);
    }
  }
  const totals = ["Completed", "Failed", "Skipped", "Queued"].map(status =>
    `<span><strong>${counts.get(status) ?? 0}</strong> ${tr(status)}</span>`).join("");
  const metrics = state.queue.metrics || {};
  const active = state.queue.items.find(job => downloadStatus(job.status) === "Downloading");
  let transfer = "";
  if (active && metrics.elapsed && !state.queue.paused) {
    const tracks = active.tracks || [];
    const finished = tracks.filter(track => ["Completed", "Failed", "Skipped"].includes(downloadStatus(track.status))).length;
    const fraction = tracks.length ? finished / tracks.length : state.queue.progress / 100;
    const total = !tracks.length && metrics.expected >= metrics.transferred && metrics.expected
      ? " / " + fileSize(metrics.expected) : "";
    const seconds = fraction > 0 && fraction < 1 ? Math.ceil(metrics.elapsed * (1 - fraction) / fraction) : 0;
    transfer = `<div class="transfer-rate">${fileSize(metrics.speed)}/s · ${fileSize(metrics.transferred)}${total} · ${tr("Estimated time left")} ${seconds ? formatDuration(seconds) : "—"}</div>`;
  }
  return `${state.queue.offline ? `<p class="file-warning" role="status">${tr("Offline. Waiting to reconnect…")}</p>` : ""}<div class="download-totals">${totals}</div>${transfer}`;
}

function downloadPage() {
  const history = downloadFilter === "History";
  const tabs = ["All", "Downloading", "Queued", "Completed", "Failed", "Skipped", "History"];
  return `<div class="section-head"><h1>Downloads</h1>${history ? "" : `<div class="download-actions"><button class="button" data-report>${tr("Export diagnostics")}</button><button class="button" data-action="toggle_queue">${icon(state.queue.paused ? "play" : "pause")}${tr(state.queue.paused ? "Resume queue" : "Pause queue")}</button><button class="button" data-action="clear_finished">Clear completed</button></div>`}</div>
    <div class="download-tabs">${tabs.map(tab => `<button data-action="queue-filter" data-tab="${tab}" aria-pressed="${tab === downloadFilter}">${tr(tab)}</button>`).join("")}</div>
    ${history ? `<form id="history-search"><input type="search" aria-label="${tr("Search history")}" placeholder="${tr("Search history")}" value="${esc(historyQuery)}"><button class="button">Search</button><button type="button" class="button" data-action="history-refresh">Refresh</button></form><div id="history-list">${historyList()}</div>` :
      `<div id="queue-summary">${downloadSummary()}</div><div id="downloads-queue">${queueRows(downloadFilter)}</div>`}`;
}

function historyList() {
  const rows = historyRows.slice(0, 50).map(row => `<div class="queue-row"><div class="queue-info"><b data-tidal>${esc(row.title)}</b><small data-tidal>${new Date(row.saved * 1000).toLocaleString(state.settings.interface_language)} · ${fileSize(row.size)} · ${esc(row.actual || tr("Unverified format"))}</small></div><button class="round" data-action="open-folder" data-receipt="${row.id}" aria-label="Open folder" title="Open folder">${icon("folder")}</button></div>`).join("");
  return (rows || `<p>${tr("Nothing here yet")}</p>`) +
    `<div class="download-actions">${historyOffset ? '<button class="button" data-action="history-prev">Previous</button>' : ""}${historyRows.length > 50 ? '<button class="button" data-action="history-next">Next</button>' : ""}</div>`;
}

async function loadHistory(offset = 0) {
  const request = ++historyRequest;
  try {
    const rows = await call("history", { query: historyQuery, offset });
    if (request !== historyRequest) return;
    historyRows = rows;
    historyOffset = offset;
    const list = document.getElementById("history-list");
    if (list) {
      list.innerHTML = historyList();
      translateUI();
    }
  } catch (error) {
    toast(error.message);
  }
}

const expandedDownloads = new Map();
function downloadStatus(status) {
  if (status.includes("✅")) return "Completed";
  if (status.includes("❌")) return "Failed";
  if (status.includes("↪")) return "Skipped";
  if (status.includes("▶")) return "Downloading";
  return "Queued";
}
function queueTracks(job) {
  const tracks = job.tracks || [];
  if (!tracks.length) return "";
  const expanded = expandedDownloads.get(job.id) ?? downloadStatus(job.status) === "Downloading";
  const completed = tracks.filter((track) => ["Completed", "Skipped"].includes(downloadStatus(track.status))).length;
  return `<button class="button queue-details" data-queue-details="${esc(job.id)}" aria-expanded="${expanded}">${tr(expanded ? "Hide tracks" : "Show tracks")} <span data-tidal>${completed}/${tracks.length}</span></button>${expanded ? `<ol class="queue-tracks">${tracks.map((track, position) => {
    const status = downloadStatus(track.status);
    return `<li><span class="queue-track-number">${position + 1}</span><b data-tidal>${esc(track.title)}${track.error ? `<small class="download-error">${esc(errorHelp(track.error))}</small>` : ""}</b><span class="queue-status ${status === "Failed" ? "failed" : status === "Completed" ? "done" : ""}">${tr(status)}</span>${status === "Failed" && downloadStatus(job.status) === "Failed" ? `<button class="round" data-retry-track="${esc(job.id)}" data-position="${position}" aria-label="Retry download" title="Retry download">${icon("refresh")}</button>` : ""}</li>`;
  }).join("")}</ol>` : ""}`;
}
function queueRows(filter = "All") {
  const items = state.queue.items.filter(job => filter === "All" || downloadStatus(job.status) === filter);
  if (!items.length && state.queue.items.length) return `<p>${tr("Nothing here yet")}</p>`;
  if (!items.length)
    return empty(
      "Your queue is clear",
      "Choose music and add it to your downloads.",
    );
  let hasEarlierWaiting = false;
  return items
    .map((j) => {
      const done = j.status.includes("✅");
      const active = j.status.includes("▶");
      const failed = j.status.includes("❌");
      const waiting = j.status.includes("⏳");
      const canMove = waiting && hasEarlierWaiting;
      if (waiting) hasEarlierWaiting = true;
      const label = downloadStatus(j.status);
      return `<div class="queue-entry"><div class="queue-row"><div class="queue-symbol">${icon(done ? "check" : "music")}</div><div class="queue-info"><b data-tidal title="${esc(j.title)}">${esc(j.title)}</b><small><span data-tidal>${esc(tr(j.kind))} · ${done && j.actual ? esc(j.actual) : failed && ["Stereo stream received", "Atmos track not found", "Atmos stream unavailable", "Cannot verify Dolby Atmos"].includes(j.error) ? "Dolby Atmos" : esc(j.quality) + " " + tr("source")}</span></small>${active ? `<div class="progress"><div style="width:${Math.max(0, state.queue.progress)}%"></div></div>` : ""}</div><span class="queue-status ${done ? "done" : failed ? "failed" : ""}">${label}</span>${j.folder ? `<button class="round" data-action="open-folder" data-id="${esc(j.id)}" aria-label="Open folder" title="Open folder">${icon("folder")}</button>` : ""}${failed ? `<button class="round" data-retry-download="${esc(j.id)}" aria-label="Retry download" title="Retry download">${icon("refresh")}</button>` : ""}${canMove ? `<button class="round queue-move" data-move-download="${esc(j.id)}" aria-label="Move earlier in queue" title="Move earlier in queue">${icon("left")}</button>` : ""}<button class="round" data-cancel="${esc(j.id)}" aria-label="Remove ${esc(j.title)}">${icon("close")}</button></div>${failed && j.error && !j.tracks?.length ? `<p class="download-error">${esc(errorHelp(j.error))}</p>` : ""}${queueTracks(j)}</div>`;
    })
    .join("");
}
const settingGroups = [
  [
    "Interface",
    "Choose how the application is displayed.",
    [
      ["notify_finished", "Download notifications", "check"],
      ["minimize_to_tray", "Minimize to tray", "check"],
      [
        "interface_language",
        "Application language",
        "select",
        [
          ["en", "English"],
          ["th", "ไทย"],
          ["ja", "日本語"],
          ["zh-CN", "简体中文"],
          ["es", "Español"],
        ],
      ],
    ],
  ],
  [
    "Audio",
    "Source quality is separate from the format saved on your device.",
    [
      [
        "quality_audio",
        "Source audio quality",
        "select",
        [
          ["LOW", "96 kbps"],
          ["HIGH", "320 kbps"],
          ["LOSSLESS", "Lossless"],
          ["HI_RES_LOSSLESS", "Hi-Res Lossless"],
        ],
      ],
      [
        "audio_format",
        "Save audio as",
        "select",
        [
          ["original", "Original audio"],
          ["alac", "Apple Lossless (ALAC .m4a)"],
        ],
        "ALAC preserves the downloaded audio; it does not improve a lossy source.",
      ],
      [
        "download_dolby_atmos",
        "Download Dolby Atmos",
        "check",
        null,
        "Save Atmos tracks separately. If Atmos cannot be verified, stop instead of saving stereo.",
      ],
      ["extract_flac", "Extract FLAC from MP4", "check"],
      ["video_download", "Download videos", "check"],
      ["video_convert_mp4", "Convert videos to MP4", "check"],
    ],
  ],
  [
    "Artwork & lyrics",
    "Keep your collection organized with artwork and metadata.",
    [
      [
        "metadata_cover_dimension",
        "Cover size",
        "select",
        [
          ["80", "80 × 80"],
          ["160", "160 × 160"],
          ["320", "320 × 320"],
          ["640", "640 × 640"],
          ["1280", "1280 × 1280"],
          ["origin", "Original size"],
        ],
      ],
      ["metadata_cover_embed", "Embed cover artwork", "check"],
      ["cover_album_file", "Save album cover separately", "check"],
      ["lyrics_embed", "Embed lyrics", "check"],
      ["lyrics_file", "Save lyrics as a separate file", "check"],
      ["mark_explicit", "Mark explicit tracks", "check"],
    ],
  ],
  [
    "Downloads",
    "Choose where and how your music is saved.",
    [
      ["download_base_path", "Download folder", "folder"],
      ["skip_existing", "Skip existing files", "check"],
      [
        "symlink_to_track",
        "Link tracks instead of duplicating files",
        "check",
        null,
        "Use symbolic links for tracks shared across playlists and albums.",
      ],
      ["playlist_create", "Create playlist files", "check"],
      ["download_delay", "Delay between downloads", "check"],
      ["auto_retries", "Automatic retries", "number"],
      ["downloads_concurrent_max", "Concurrent downloads", "number"],
      [
        "quality_video",
        "Video quality",
        "select",
        [
          ["360", "360p"],
          ["480", "480p"],
          ["720", "720p"],
          ["1080", "1080p"],
        ],
      ],
      [
        "path_binary_ffmpeg",
        "FFmpeg executable",
        "ffmpeg",
        null,
        "Required for Apple Lossless conversion.",
      ],
    ],
  ],
  [
    "File organization",
    "Use the same naming templates as the existing application.",
    [
      [
        "use_primary_album_artist",
        "Use primary album artist for folders",
        "check",
      ],
      ["album_track_num_pad_min", "Minimum track-number digits", "number"],
      ["format_track", "Track path template", "text"],
      ["format_video", "Video path template", "text"],
      ["format_album", "Album path template", "text"],
      ["format_playlist", "Playlist path template", "text"],
      ["format_mix", "Mix path template", "text"],
    ],
  ],
];
async function checkAppUpdate(silent = false) {
  if (state.checkingUpdate || state.preview) return;
  state.checkingUpdate = true;
  try {
    state.appUpdate = await call("check_update");
    state.updateError = "";
    if (state.appUpdate.available) toast(tr("A new version is available") + ": " + state.appUpdate.latest);
  } catch (error) {
    state.updateError = error.message;
    if (!silent) toast(error.message);
  } finally {
    state.checkingUpdate = false;
    if (route() === "settings") render();
  }
}
function updatePanel() {
  const info = state.appUpdate;
  return `<section class="settings-section"><h2>${tr("App updates")}</h2><p>${info ? esc(tr("Installed version")) + ": " + esc(info.current) + " · " + esc(tr("Latest version")) + ": " + esc(info.latest) : esc(tr("Check for a newer version of TDM Downloader."))}</p><p role="status">${esc(state.updateError || (info ? tr(info.available ? "A new version is available" : "You're up to date") : ""))}</p><div class="toolbar"><button class="button" data-action="check-update" ${state.checkingUpdate ? "disabled" : ""}>${tr("Check for updates")}</button>${info?.available ? `<a class="button primary" href="${esc(info.url)}">${tr("Download update")}</a>` : ""}</div><p>${tr("Download the update, close the app, then replace the installed application. Your settings are kept.")}</p></section>`;
}
function preferenceTools() {
  return `<section class="settings-section"><h2>Download presets</h2>
    <p>Presets and exports use saved settings. Save changes first.</p>
    <div class="pref-tools"><input id="preset-name" maxlength="60" placeholder="Preset name" aria-label="Preset name">
    <button class="button" data-tool="save">Save preset</button></div>
    <div id="preset-list">${presetList()}</div>
    <h2>Settings backup</h2><p>Account data, history, local paths and presets are excluded.</p>
    <div class="pref-tools"><button class="button" data-tool="export">Export settings</button>
    <button class="button" data-tool="import">Import settings</button></div></section>`;
}

function presetList() {
  return (state.presets || []).map(({name}, i) =>
    `<div class="pref-tools"><b data-tidal>${esc(name)}</b>
      <button class="button" data-tool="apply" data-index="${i}">Load preset</button>
      <button class="button" data-tool="remove" data-index="${i}">Delete preset</button></div>`
  ).join("");
}

function settingsPage() {
  return `<div class="settings"><p class="eyebrow">MAKE IT YOURS</p><h1>Preferences</h1><p>All download options from the original Preferences, organized in one place.</p><div class="account-summary"><div><b ${state.account.logged_in ? "data-tidal" : ""}>${state.account.logged_in ? esc(state.account.name) : "TIDAL account"}</b><p>${state.account.logged_in ? "Signed in" : state.account.busy ? "Connecting…" : "Not signed in"}</p></div><a class="button" href="#account">Manage account</a></div>${updatePanel()}${preferenceTools()}<form id="settings-form">${settingGroups.map(([title, sub, rows]) => `<section class="settings-section"><h2>${title}</h2><p style="font-size:12px">${sub}</p>${rows.map(([name, label, type, options, hint]) => `<div class="setting-row"><div><label for="s-${name}">${label}</label>${hint || state.settingsHelp[name] ? `<p id="help-${name}">${esc(hint || state.settingsHelp[name])}</p>` : ""}</div>${type === "select" ? `<select name="${name}" id="s-${name}" aria-describedby="help-${name}">${options.map(([v, l]) => `<option value="${v}" ${state.settings[name] === v ? "selected" : ""}>${l}</option>`).join("")}</select>` : type === "check" ? `<input type="checkbox" name="${name}" id="s-${name}" aria-describedby="help-${name}" ${state.settings[name] ? "checked" : ""}>` : `<div class="field-action"><input type="${type === "number" ? "number" : "text"}" name="${name}" id="s-${name}" aria-describedby="help-${name}" value="${esc(state.settings[name])}" ${type === "number" ? (name === "auto_retries" ? 'min="0" max="5"' : name === "album_track_num_pad_min" ? 'min="0" max="99"' : 'min="1" max="20"') : ""}>${["folder", "ffmpeg"].includes(type) ? `<button type="button" data-choose="${type}" aria-label="Choose ${label}">${icon("folder")}</button>` : ""}</div>`}</div>`).join("")}</section>`).join("")}<div class="settings-save"><span class="muted">Includes all options from the original Preferences.</span><button class="button primary" type="submit">Save changes</button></div></form><section class="settings-section"><h2>Support TDM Downloader</h2><p>Free and open source. Contributions are optional and help with maintenance and development.</p><a class="button" href="https://ko-fi.com/tdm_downloader">Support on Ko-fi ${icon("arrow")}</a></section></div>`;
}
function allMedia() {
  return [
    ...state.library.albums,
    ...state.library.playlists,
    ...state.results,
    ...state.explore.sections.flatMap((group) => group.items),
    ...state.home.sections.flatMap((group) => group.items),
    ...(state.detail ? [state.detail.media, ...state.detail.items] : []),
  ];
}
function currentTracks() {
  if (state.detail?.catalog && route().startsWith("detail/"))
    return catalogItems(state.detail);
  return route().startsWith("detail/")
    ? (state.detail?.items || []).filter((m) => m.kind === "track")
    : state.results.filter(
        (m) =>
          m.kind === "track" &&
          (state.filter === "All" || state.filter === "Tracks"),
      );
}
function navigate(r) {
  if (route() === r) loadRoute();
  else location.hash = r;
}
async function loadRoute() {
  const version = ++state.version;
  if (route() === "home") {
    state.query = "";
    state.results = [];
    state.filter = "Top results";
  }
  state.error = "";
  state.loading = true;
  state.selected.clear();
  render();
  try {
    const r = route();
    let destination;
    let result;
    if (
      !state.preview &&
      !state.account.logged_in &&
      r !== "home" &&
      !r.startsWith("explore") &&
      r !== "settings" &&
      r !== "account"
    ) {
      state.loading = false;
      render();
      return;
    }
    if (r === "home") {
      destination = "home";
      result = await call(state.account.logged_in ? "home" : "guest_home");
    } else if (r === "explore" || r.startsWith("explore/")) {
      destination = "explore";
      result = await call("explore", {
        path:
          r === "explore" ? "pages/explore" : decodeURIComponent(r.slice(8)),
      });
    } else if (r === "collection") {
      destination = "library";
      result = await call("library");
    } else if (r === "search") {
      destination = "results";
      const recent = await call("recent_searches", {
        operation: "list"
      }).catch(() => []);
      if (version !== state.version) return;
      state.recent = recent;
      result = state.query.trim()
        ? await call("search", { query: state.query })
        : [];
    } else if (r.startsWith("detail/")) {
      destination = "detail";
      state.artistSection = "";
      const [, kind, id] = r.split("/");
      result = await call("detail", { kind, id });
    } else if (r === "settings") {
      destination = "settings";
      const presets = await call("presets").catch(() => []);
      if (version !== state.version) return;
      state.presets = presets;
      result = await call("settings");
    }
    if (version !== state.version) return;
    if (destination) state[destination] = result;
    state.loading = false;
    render();
  } catch (e) {
    if (version !== state.version) return;
    state.loading = false;
    state.error = e.message;
    render();
  }
}
async function enqueue(items, missing) {
  try {
    if (!items.length) {
      toast("Select at least one track.");
      return;
    }
    const result = await call("enqueue", {
      missing,
      items: items.map(({ id, kind }) => ({ id, kind })),
    });
    toast(
      result.added
        ? `${result.added} item(s) added to downloads.`
        : "These items are unavailable for download.",
    );
    state.panel = true;
    await pollQueue();
    render();
  } catch (e) {
    toast(e.message);
  }
}
async function pollAccount() {
  if (!state.bridge) return;
  const previous = state.account;
  const next = await call("account");
  if (!next.logged_in) {
    state.recent = [];
    state.query = "";
  }
  state.account = next;
  if (previous.logged_in !== next.logged_in) {
    state.version++;
    state.results = [];
    state.home = { sections: [], notice: "" };
    state.library = { albums: [], playlists: [] };
    state.detail = null;
    state.selected.clear();
    if (next.logged_in) {
      if (route() === "account") location.hash = "home";
      else await loadRoute();
    } else {
      if (route() !== "home") navigate("home");
      else await loadRoute();
    }
  } else if (
    previous.busy !== next.busy ||
    previous.error !== next.error ||
    previous.name !== next.name ||
    previous.login_url !== next.login_url
  ) {
    if (!next.logged_in && !next.busy && previous.busy && route() === "home") {
      await loadRoute();
    } else {
      state.loading = false;
      render();
    }
  }
}
async function pollQueue(force = false) {
  if (!state.bridge) return;
  try {
    state.queue = await call("queue");
    for (const id of expandedDownloads.keys()) {
      if (!state.queue.items.some((job) => job.id === id)) expandedDownloads.delete(id);
    }
    const summary = document.getElementById("queue-summary");
    if (summary) summary.innerHTML = downloadSummary();
    for (const id of ["panel-queue", "downloads-queue"]) {
      const el = document.getElementById(id);
      if (!el) continue;
      const focused = el.contains(document.activeElement) ? document.activeElement : null;
      const marker = focused && Object.entries(focused.dataset).find(([name]) =>
        ["queueDetails", "retryTrack", "cancel", "retryDownload", "moveDownload"].includes(name));
      el.innerHTML = queueRows(id === "downloads-queue" ? downloadFilter : "All");
      if (marker && !force) {
        const [action, value] = marker;
        const replacement = [...el.querySelectorAll("button")].find(({ dataset }) =>
          dataset[action] === value && dataset.position === focused.dataset.position);
        replacement?.focus({ preventScroll: true });
      }
    }
    const count = document.getElementById("queue-count");
    if (count) count.textContent = `${state.queue.items.length} items`;
    const nav = document.getElementById("nav-count");
    if (nav) nav.textContent = state.queue.items.length;
    const bar = document.getElementById("footer-progress");
    if (bar) bar.style.width = Math.max(0, state.queue.progress) + "%";
    translateUI();
    const mode = document.getElementById("queue-mode");
    if (mode)
      mode.textContent = state.queue.offline ? tr("Offline. Waiting to reconnect…") : state.queue.paused
        ? tr("Paused")
        : state.queue.items.some(job => ["Queued", "Downloading"].includes(downloadStatus(job.status)))
          ? tr("Queue active")
          : tr("Ready");
  } catch (e) {
    console.warn(e.message);
  }
}
function attachImageFallbacks() {
  document.querySelectorAll(".art img").forEach((img) => {
    img.addEventListener(
      "error",
      () => {
        img.parentElement.innerHTML = icon("music").replace(
          "<svg ",
          '<svg class="fallback" ',
        );
      },
      { once: true },
    );
  });
}
async function desktopTool({tool, index}) {
  if (tool === "repeat") {
    state.query = state.recent[index];
    state.filter = "All";
    await call("recent_searches", {operation:"add", term:state.query}).catch(() => {});
    navigate("search");
  } else if (tool === "delete" || tool === "clear") {
    state.recent = await call("recent_searches", {operation: tool, term: state.recent[index]});
    render();
  } else if (tool === "export" || tool === "import") {
    if (tool === "import" && !confirm(tr("Replace saved settings?"))) return;
    if (await call(tool + "_preferences")) {
      if (tool === "import") await loadRoute();
      toast(tool === "import" ? "Settings saved." : "Backup saved");
    }
  } else if (tool === "apply") {
    const form = document.getElementById("settings-form");
    for (const [key, value] of Object.entries(state.presets[index].values)) {
      const field = form.elements.namedItem(key);
      if (!field) continue;
      if (field.type === "checkbox") field.checked = value;
      else field.value = value;
    }
    toast("Preset loaded. Save changes to apply.");
  } else {
    const input = document.getElementById("preset-name");
    const name = tool === "save" ? input.value.trim() : state.presets[index].name;
    if (!name) return input.focus();
    if (tool === "save" && state.presets.some(p => p.name === name) &&
        !confirm(tr("Replace preset?"))) return;
    state.presets = await call("presets", {name, delete: tool === "remove"});
    input.value = "";
    document.getElementById("preset-list").innerHTML = presetList();
    translateUI();
  }
}

document.addEventListener("click", async (e) => {
  if (e.target.closest("[data-report]")) {
    try { if (await call("diagnostics")) toast("Report saved"); }
    catch (error) { toast(error.message); }
    return;
  }
  const inspect = e.target.closest("[data-inspect]");
  if (inspect) {
    const detail = state.detail;
    if (inspect.dataset.inspect === "missing") {
      const missing = detail.items.filter(item => item.inspection?.status === "Missing");
      if (!missing.length) return;
      inspect.disabled = true;
      try {
        if (detail.media.kind === "track") await enqueue(missing);
        else await enqueue([detail.media], missing.map(item => item.id));
      } finally { inspect.disabled = false; }
      return;
    }
    if (inspect.dataset.inspect === "filter") {
      const active = inspect.getAttribute("aria-pressed") !== "true";
      inspect.setAttribute("aria-pressed", String(active));
      inspect.closest(".file-checks").classList.toggle("missing-only", active);
      return;
    }
    if (inspect.dataset.inspect === "close") {
      detail.items.forEach(item => delete item.inspection);
      render();
      return;
    }
    const version = state.version;
    const controls = inspect.closest(".file-actions").querySelectorAll("button");
    controls.forEach(button => button.disabled = true);
    inspect.textContent = tr("Checking files…");
    try {
      const {kind, id} = detail.media;
      const result = await call("detail", {kind, id, inspect: true, deep: inspect.dataset.inspect === "deep"});
      if (version !== state.version || state.detail !== detail) return;
      if (!result.items.some(item => item.inspection)) throw Error("Cannot check file");
      state.detail = result;
      render();
      document.querySelector('[data-inspect="scan"]')?.focus({preventScroll:true});
    } catch (error) { toast(error.message); }
    finally {
      controls.forEach(button => button.disabled = false);
      inspect.textContent = tr(inspect.dataset.inspect === "deep" ? "Full audio check" : "Preview and check files");
    }
    return;
  }
  const tool = e.target.closest("[data-tool]");
  if (tool) {
    tool.disabled = true;
    try { await desktopTool(tool.dataset); }
    catch (error) { toast(error.message); }
    finally { tool.disabled = false; }
    return;
  }
  const button = e.target.closest(
    "[data-catalog-sort],[data-artist-view],[data-explore-section],[data-artist-more],[data-artist-section],[data-action],[data-go],[data-open],[data-filter],[data-download],[data-cancel],[data-retry-download],[data-move-download],[data-queue-details],[data-retry-track],[data-choose]",
  );
  if (!button) return;
  if (button.dataset.catalogSort) {
    const field = button.dataset.catalogSort;
    state.catalogDirection =
      (state.catalogSort || "release_date") === field
        ? -(state.catalogDirection || -1)
        : field === "release_date"
          ? -1
          : 1;
    state.catalogSort = field;
    render();
    return;
  }
  if (button.dataset.go) {
    navigate(button.dataset.go);
    return;
  }
  if (button.dataset.artistView) {
    button.disabled = true;
    try {
      const version = ++state.version;
      const detail = await call("detail", {
        kind: "artist",
        id: state.detail.media.id,
        view: button.dataset.artistView,
      });
      if (version !== state.version) return;
      state.detail = detail;
      state.artistSection = "";
      state.selected.clear();
      render();
      window.scrollTo(0, 0);
    } catch (error) {
      toast(error.message);
      button.disabled = false;
    }
    return;
  }
  if (button.hasAttribute("data-explore-section")) {
    const title = button.dataset.exploreSection;
    state.exploreExpanded[title] = !state.exploreExpanded[title];
    render();
    return;
  }
  if (
    button.hasAttribute("data-artist-section") ||
    button.hasAttribute("data-artist-more")
  ) {
    const title = button.dataset.artistSection ?? button.dataset.artistMore;
    if (!title) {
      state.artistSection = "";
      await loadRoute();
      return;
    }
    button.disabled = true;
    try {
      const more = button.hasAttribute("data-artist-more");
      const previous = state.detail;
      const offset = more ? previous.sections[0].next_offset : 0;
      const version = ++state.version;
      const result = await call("detail", {
        kind: "artist",
        id: previous.media.id,
        section: title,
        offset,
      });
      if (version !== state.version) return;
      if (more) {
        const items = [...previous.items, ...result.items];
        result.items = items;
        result.sections[0].items = items;
      }
      state.detail = result;
      state.artistSection = title;
      render();
      if (!more) window.scrollTo(0, 0);
    } catch (error) {
      toast(error.message);
      button.disabled = false;
    }
    return;
  }
  if (button.dataset.open) {
    const m = allMedia().find((m) => key(m) === button.dataset.open);
    if (m) navigate(`detail/${m.kind}/${m.id}`);
    return;
  }
  if (button.dataset.filter) {
    state.filter = button.dataset.filter;
    render();
    return;
  }
  if (button.dataset.download) {
    const m = allMedia().find((m) => key(m) === button.dataset.download);
    if (m) enqueue([m]);
    return;
  }
  if (button.dataset.choose) {
    try {
      const path = await call(
        button.dataset.choose === "folder" ? "choose_folder" : "choose_ffmpeg",
      );
      if (path)
        document.getElementById(
          button.dataset.choose === "folder"
            ? "s-download_base_path"
            : "s-path_binary_ffmpeg",
        ).value = path;
    } catch (error) {
      toast(error.message);
    }
    return;
  }
  const { cancel, retryDownload, moveDownload, queueDetails, retryTrack, position } = button.dataset;
  if (queueDetails) {
    expandedDownloads.set(queueDetails, button.getAttribute("aria-expanded") !== "true");
    const queue = button.closest("#downloads-queue, #panel-queue");
    queue.innerHTML = queueRows(queue.id === "downloads-queue" ? downloadFilter : "All");
    translateUI();
    const toggle = [...queue.querySelectorAll("[data-queue-details]")].find((el) => el.dataset.queueDetails === queueDetails);
    toggle?.focus();
    return;
  }
  if (cancel || retryDownload || moveDownload || retryTrack) {
    try {
      const action = cancel ? "cancel" : retryTrack ? "retry_download_track" : retryDownload ? "retry_download" : "move_download_earlier";
      await call(action, { id: cancel || retryTrack || retryDownload || moveDownload, position: Number(position) });
      await pollQueue(true);
    } catch (error) {
      toast(error.message);
    }
    return;
  }
  const a = button.dataset.action;
  if (a === "queue-filter") {
    downloadFilter = button.dataset.tab;
    render();
    if (downloadFilter === "History") await loadHistory();
    return;
  }
  if (a === "open-folder") {
    try {
      const opened = await call("open_folder", { id: button.dataset.id, receipt: Number(button.dataset.receipt) });
      if (!opened) toast("Folder unavailable");
    } catch (error) {
      toast(error.message);
    }
    return;
  }
  if (a?.startsWith("history-")) {
    await loadHistory(a === "history-next" ? historyOffset + 50 : a === "history-prev" ? Math.max(0, historyOffset - 50) : 0);
    return;
  }
  if (a === "check-update") { await checkAppUpdate(); return; }
  if (a === "scroll-left" || a === "scroll-right") {
    const row = button.closest("section").querySelector(".cards");
    row.scrollBy({
      left: row.clientWidth * (a === "scroll-left" ? -0.8 : 0.8),
      behavior: matchMedia("(prefers-reduced-motion: reduce)").matches
        ? "instant"
        : "smooth",
    });
    return;
  }
  if (
    [
      "login",
      "logout",
      "open_login_link",
      "complete_login",
      "cancel_login",
    ].includes(a)
  ) {
    button.disabled = true;
    try {
      await call(a);
      if (a === "login") navigate("account");
      await pollAccount();
    } catch (error) {
      toast(error.message);
      button.disabled = false;
    }
    return;
  }
  if (a === "search") {
    if (route() !== "search") navigate("search");
    document.getElementById("query").focus();
  } else if (a === "retry") loadRoute();
  else if (a === "back") history.back();
  else if (a === "forward") history.forward();
  else if (a === "panel") {
    state.panel = !state.panel;
    render();
  } else if (a === "download-selected")
    enqueue(currentTracks().filter((m) => state.selected.has(key(m))));
  else if (
    ["toggle_queue", "clear_finished", "advanced_settings"].includes(a)
  ) {
    try {
      await call(a);
      await pollQueue();
      if (a === "advanced_settings") loadRoute();
      else render();
    } catch (error) {
      toast(error.message);
    }
  }
});
document.addEventListener("input", (e) => {
  if (e.target.id === "query") state.query = e.target.value;
});
document.addEventListener("change", (e) => {
  if (e.target.id === "catalog-quality") {
    state.catalogQuality = e.target.value;
    state.selected.clear();
    render();
    return;
  }
  if (e.target.name === "interface_language") {
    const form = document.getElementById("settings-form");
    settingGroups
      .flatMap((group) => group[2])
      .forEach(([name, , type]) => {
        const field = form.elements[name];
        state.settings[name] =
          type === "check"
            ? field.checked
            : type === "number"
              ? Number(field.value)
              : field.value;
      });
    render();
    return;
  }
  if (e.target.dataset.select) {
    const k = e.target.dataset.select;
    if (e.target.checked) state.selected.add(k);
    else state.selected.delete(k);
    const count = document.getElementById("selected-count");
    if (count) count.textContent = state.selected.size || "";
  } else if (e.target.id === "select-all") {
    currentTracks().forEach((m) =>
      e.target.checked
        ? state.selected.add(key(m))
        : state.selected.delete(key(m)),
    );
    render();
  }
});
document.addEventListener("paste", async (e) => {
  if (e.target.id !== "query") return;
  const plain = e.clipboardData?.getData("text/plain") || "";
  const html = e.clipboardData?.getData("text/html") || "";
  const text = html.includes("tidal.com/") ? html : plain;
  if (!text.includes("tidal.com/")) return;
  e.preventDefault();
  try {
    if (!(await openSharedMedia(text))) {
      state.query = plain;
      e.target.value = plain;
    }
  } catch (error) {
    toast(error.message);
  }
});
document.addEventListener("submit", async (e) => {
  if (e.target.id === "history-search") {
    e.preventDefault();
    historyQuery = e.target.querySelector("input").value.trim();
    await loadHistory();
    return;
  }
  e.preventDefault();
  if (e.target.id === "search-form") {
    state.query = document.getElementById("query").value;
    state.filter = "All";
    try {
      if (await openSharedMedia(state.query)) return;
    } catch (error) {
      toast(error.message);
      return;
    }
    await call("recent_searches", {operation:"add", term:state.query}).catch(() => {});
    navigate("search");
  } else if (e.target.id === "settings-form") {
    const payload = {};
    settingGroups
      .flatMap((g) => g[2])
      .forEach(([name, , type]) => {
        const field = e.target.elements[name];
        payload[name] =
          type === "check"
            ? field.checked
            : type === "number"
              ? Number(field.value)
              : field.value;
      });
    const submit = e.target.querySelector("[type=submit]");
    submit.disabled = true;
    try {
      await call("save_settings", payload);
      [state.settings, state.settingsHelp] = await Promise.all([
        call("settings"),
        call("settings_help"),
      ]);
      toast("Settings saved.");
      render();
    } catch (error) {
      toast(error.message);
    } finally {
      submit.disabled = false;
    }
  }
});
// Chromium turns trackpad pinch into Ctrl+wheel. Keep ordinary scrolling intact.
document.addEventListener("wheel", (e) => {
  if (e.ctrlKey || e.metaKey) e.preventDefault();
}, {passive: false, capture: true});
for (const gesture of ["gesturestart", "gesturechange", "gestureend"])
  document.addEventListener(gesture, (e) => e.preventDefault(), {passive: false});
document.addEventListener("keydown", (e) => {
  if ((e.metaKey || e.ctrlKey) && ["+", "=", "-", "0"].includes(e.key)) {
    e.preventDefault();
    return;
  }
  if (e.key === "Escape" && state.panel) {
    state.panel = false;
    render();
  }
});
addEventListener("hashchange", () => {
  state.panel = false;
  if (route() !== "downloads") {
    downloadFilter = "All";
    historyRows = [];
    historyQuery = "";
    historyOffset = 0;
    historyRequest++;
  }
  window.scrollTo(0, 0);
  loadRoute();
});
render();
if (window.qt && window.QWebChannel) {
  new QWebChannel(qt.webChannelTransport, async (channel) => {
    state.bridge = channel.objects.music;
    if (state.bridge.navigation)
      state.bridge.navigation.connect((target) => navigate(target));
    state.bridge.response.connect((id, raw) => {
      const task = pending.get(id);
      if (!task) {
        if (id === "menu-logout") {
          const response = JSON.parse(raw);
          if (response.error) toast(response.error);
          else pollAccount();
        }
        return;
      }
      pending.delete(id);
      clearTimeout(task.timeout);
      try {
        const result = JSON.parse(raw);
        if (result.error) task.reject(new Error(result.error));
        else task.resolve(result.result);
      } catch (error) {
        task.reject(error);
      }
    });
    try {
      [state.settings, state.settingsHelp] = await Promise.all([
        call("settings"),
        call("settings_help"),
      ]);
    } catch (error) {
      toast(error.message);
    }
    await pollAccount();
    checkAppUpdate(true);
    if (state.loading) await loadRoute();
    pollQueue();
    setInterval(() => {
      pollQueue();
      pollAccount().catch((error) => console.warn(error.message));
    }, 1500);
  });
} else {
  state.preview = true;
  state.account = { logged_in: false, busy: false, name: "", error: "" };
  state.loading = false;
  state.settings = {
    audio_format: "alac",
    quality_audio: "HI_RES_LOSSLESS",
    quality_video: "1080",
    metadata_cover_dimension: "origin",
    download_base_path: "~/Music",
    path_binary_ffmpeg: "/usr/local/bin/ffmpeg",
    auto_retries: 2,
    downloads_concurrent_max: 3,
    extract_flac: true,
    metadata_cover_embed: true,
    skip_existing: true,
  };
  render();
}
