// Heritage Scan Map. Reads data/scans.geojson (written by build.py) and shows it on a MapLibre map.
"use strict";

// Scan types, grouped for the filter chips. Every colour has at least 3:1 contrast on the map's land and water,
// and 4.5:1 under the white numbers on shared pins.
const GROUPS = [
  {id: "lidar", label: "Lidar", colour: "#1E6B63", types: ["terrestrial_lidar", "aerial_lidar", "mobile_lidar"]},
  {id: "mixed", label: "Lidar + photo", colour: "#6D4272", types: ["lidar_and_photogrammetry"]},
  {id: "photo", label: "Photogrammetry", colour: "#946200", types: ["photogrammetry", "aerial_photogrammetry"]},
  {id: "splat", label: "Splats & meshes", colour: "#B84A27", types: ["3dgs", "mesh"]},
  {id: "unknown", label: "Not stated", colour: "#75665C", types: ["unknown"]}
];
const TYPE_LABEL = {
  terrestrial_lidar: "Terrestrial lidar", aerial_lidar: "Aerial lidar", mobile_lidar: "Mobile lidar",
  lidar_and_photogrammetry: "Lidar + photogrammetry", photogrammetry: "Photogrammetry",
  aerial_photogrammetry: "Aerial photogrammetry", "3dgs": "Gaussian splat", mesh: "Mesh", unknown: "Type not stated"
};
const groupOf = {};
for (const g of GROUPS) for (const t of g.types) groupOf[t] = g;
const groupFor = t => groupOf[t] || GROUPS[GROUPS.length - 1];

const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const safeUrl = u => /^https?:\/\//i.test(u || "") ? u : null;
const fold = s => String(s || "").normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
const fmtCoord = (lat, lon) => `${Math.abs(lat).toFixed(4)}° ${lat >= 0 ? "N" : "S"}, ${Math.abs(lon).toFixed(4)}° ${lon >= 0 ? "E" : "W"}`;
const fmtDate = d => {
  if (!d) return "";
  const m = /^(\d{4})(?:-(\d{2}))?/.exec(d);
  if (!m) return d;
  if (!m[2]) return m[1];
  return new Date(Date.UTC(+m[1], +m[2] - 1, 1)).toLocaleDateString("en-GB", {month: "short", year: "numeric", timeZone: "UTC"});
};

let all = [], shown = [], selected = null;
const activeGroups = new Set();   // empty = all
let query = "";

// ---------- Base map in sand, sienna and verdigris ----------
const BASE = {
  background: "#F3E5D8", water: "#C8D8D1", waterway: "#B4CBC3", park: "#EAD8C4", wood: "#E6D3BE",
  residential: "#EEDFD0", building: "#E6D2BF", buildingLine: "#D9C2AC",
  casing: "#E0CAB5", road: "#F7ECE1", rail: "#DCC7B3", boundary: "rgba(107,83,71,0.45)",
  label: "#6B5347", labelStrong: "#2B1D16", labelWater: "#3F6A64", halo: "#FBF3EB"
};
// Recolours the style before it is drawn, so the grey original never shows.
function tintBaseMap(style) {
  for (const l of style.layers) {
    const id = l.id, set = (p, v) => { (l.paint ??= {})[p] = v; };
    if (l.type === "background") set("background-color", BASE.background);
    else if (l.type === "fill") {
      if (id === "water") set("fill-color", BASE.water);
      else if (id === "park") set("fill-color", BASE.park);
      else if (id.includes("wood")) set("fill-color", BASE.wood);
      else if (id.includes("residential")) set("fill-color", BASE.residential);
      else if (id === "building") { set("fill-color", BASE.building); set("fill-outline-color", BASE.buildingLine); }
      else if (id.includes("ice") || id.includes("glacier")) set("fill-color", "#FAF4EE");
      else if (id.includes("pier") || id.includes("aeroway")) set("fill-color", BASE.background);
    } else if (l.type === "line") {
      if (id === "waterway") set("line-color", BASE.waterway);
      else if (id.startsWith("boundary")) set("line-color", BASE.boundary);
      else if (id.includes("rail")) set("line-color", BASE.rail);
      else if (id.includes("casing")) set("line-color", BASE.casing);
      else if (id.includes("subtle")) set("line-color", "rgba(224,202,181,0.7)");
      else set("line-color", BASE.road);
    } else if (l.type === "symbol") {
      const strong = id.startsWith("label_country") || id.startsWith("label_city");
      set("text-color", id.startsWith("water") ? BASE.labelWater : strong ? BASE.labelStrong : BASE.label);
      set("text-halo-color", BASE.halo);
      set("text-halo-width", 1.2);
    }
  }
  return style;
}

const map = new maplibregl.Map({
  container: "map",
  center: [12, 28], zoom: 1.6, minZoom: 1,
  attributionControl: false,
  cooperativeGestures: false
});
map.setStyle("https://tiles.openfreemap.org/styles/positron", {transformStyle: (_, style) => tintBaseMap(style)});
map.addControl(new maplibregl.AttributionControl({compact: true, customAttribution:
  'Scans: <a href="https://openheritage3d.org/" target="_blank" rel="noopener">Open Heritage 3D</a>, ' +
  '<a href="https://archaeologydataservice.ac.uk/" target="_blank" rel="noopener">ADS</a>, ' +
  '<a href="https://sketchfab.com/HistoricEnvironmentScotland" target="_blank" rel="noopener">HES</a>. ' +
  'Sites: <a href="https://www.wikidata.org/" target="_blank" rel="noopener">Wikidata</a>. Each scan keeps its own licence.'}), "bottom-left");
map.addControl(new maplibregl.NavigationControl({showCompass: false}), "bottom-right");

// ---------- Scan layers ----------
const colourExpr = ["match", ["get", "type"]];
for (const g of GROUPS) for (const t of g.types) colourExpr.push(t, g.colour);
colourExpr.push(groupFor("unknown").colour);

function collection(features) { return {type: "FeatureCollection", features}; }

// Several scans can share one exact point. The pin shows how many, and the scan panel steps through them.
const pointKey = f => f.geometry.coordinates.join();
function countStacks() {
  const n = {};
  for (const f of shown) n[pointKey(f)] = (n[pointKey(f)] || 0) + 1;
  for (const f of shown) f.properties._stack = n[pointKey(f)];
}
function stackOf(f) {
  const same = list => list.filter(x => pointKey(x) === pointKey(f));
  return shown.includes(f) ? same(shown) : same(all);
}

function addScanLayers() {
  const clustered = $("t-cluster").checked, stacked = [">", ["get", "_stack"], 1];
  for (const id of ["pulse", "selected", "stack-count", "points", "cluster-count", "clusters"]) if (map.getLayer(id)) map.removeLayer(id);
  for (const id of ["scans", "chosen"]) if (map.getSource(id)) map.removeSource(id);

  map.addSource("scans", {type: "geojson", data: collection(shown), cluster: clustered, clusterRadius: 42, clusterMaxZoom: 11, promoteId: "id"});
  map.addSource("chosen", {type: "geojson", data: collection(selected ? [selected] : [])});

  map.addLayer({id: "clusters", type: "circle", source: "scans", filter: ["has", "point_count"], paint: {
    "circle-color": "#2B1D16", "circle-opacity": 0.88,
    "circle-radius": ["step", ["get", "point_count"], 13, 10, 16, 50, 20, 150, 25],
    "circle-stroke-width": 3, "circle-stroke-color": "rgba(251,243,235,0.9)"}});
  map.addLayer({id: "cluster-count", type: "symbol", source: "scans", filter: ["has", "point_count"],
    layout: {"text-field": ["get", "point_count_abbreviated"], "text-size": 12, "text-font": ["Noto Sans Bold"], "text-allow-overlap": true},
    paint: {"text-color": "#FBF3EB"}});
  map.addLayer({id: "points", type: "circle", source: "scans", filter: ["!", ["has", "point_count"]], paint: {
    "circle-color": colourExpr,
    "circle-radius": ["interpolate", ["linear"], ["zoom"], 1, ["case", stacked, 8, 5], 8, ["case", stacked, 9, 6.5], 14, ["case", stacked, 10, 8]],
    "circle-stroke-width": 1.5, "circle-stroke-color": "#FFFFFF"}});
  map.addLayer({id: "stack-count", type: "symbol", source: "scans", filter: ["all", ["!", ["has", "point_count"]], stacked],
    layout: {"text-field": ["to-string", ["get", "_stack"]], "text-size": 11, "text-font": ["Noto Sans Bold"]},
    paint: {"text-color": "#FFFFFF"}});
  map.addLayer({id: "pulse", type: "circle", source: "chosen", paint: {
    "circle-radius": 12, "circle-color": "rgba(0,0,0,0)", "circle-stroke-width": 2,
    "circle-stroke-color": "#B84A27", "circle-stroke-opacity": 0.8}});
  map.addLayer({id: "selected", type: "circle", source: "chosen", paint: {
    "circle-radius": 9, "circle-color": colourExpr, "circle-stroke-width": 2.5, "circle-stroke-color": "#FFFFFF"}});
}

// Calm pulse ring around the chosen scan.
let pulseStart = performance.now();
function animatePulse(now) {
  if (map.getLayer("pulse")) {
    const on = $("t-pulse").checked && !reduceMotion;
    const k = on ? ((now - pulseStart) % 2200) / 2200 : 0;
    map.setPaintProperty("pulse", "circle-radius", on ? 10 + k * 16 : 13);
    map.setPaintProperty("pulse", "circle-stroke-opacity", on ? 0.85 * (1 - k) : 0.6);
  }
  requestAnimationFrame(animatePulse);
}

// ---------- Filtering ----------
function matches(f, q) {
  const p = f.properties;
  if (activeGroups.size && !activeGroups.has(groupFor(p.type).id)) return false;
  if (!q) return true;
  return q.every(w => p._text.includes(w));
}
function applyFilter() {
  const q = fold(query).split(/\s+/).filter(Boolean);
  shown = all.filter(f => matches(f, q));
  countStacks();
  renderPager();
  if (map.getSource("scans")) map.getSource("scans").setData(collection(shown));
  $("shown").textContent = shown.length === all.length
    ? `Showing all ${all.length.toLocaleString()} scans`
    : `Showing ${shown.length.toLocaleString()} of ${all.length.toLocaleString()} scans`;
  renderChips();
}

function renderChips() {
  const q = fold(query).split(/\s+/).filter(Boolean);
  const countIn = g => all.filter(f => groupFor(f.properties.type).id === g.id && (!q.length || q.every(w => f.properties._text.includes(w)))).length;
  const box = $("chips");
  const allN = all.filter(f => !q.length || q.every(w => f.properties._text.includes(w))).length;
  const chips = [`<button type="button" class="chip" data-g="all" aria-pressed="${!activeGroups.size}">All scans <span class="n">${allN}</span></button>`];
  for (const g of GROUPS) {
    const n = countIn(g);
    if (!all.some(f => groupFor(f.properties.type).id === g.id)) continue;
    chips.push(`<button type="button" class="chip" data-g="${g.id}" aria-pressed="${activeGroups.has(g.id)}"><i class="dot" style="--c:${g.colour}"></i>${esc(g.label)} <span class="n">${n}</span></button>`);
  }
  const focused = box.contains(document.activeElement) && document.activeElement.dataset.g;
  box.innerHTML = chips.join("");
  if (focused) box.querySelector(`[data-g="${focused}"]`)?.focus();
}
$("chips").addEventListener("click", e => {
  const b = e.target.closest(".chip");
  if (!b) return;
  const g = b.dataset.g;
  if (g === "all") activeGroups.clear();
  else if (activeGroups.has(g)) activeGroups.delete(g);
  else activeGroups.add(g);
  applyFilter();
});

// ---------- Search with suggestions ----------
const input = $("q"), results = $("results");
let hits = [], cursor = -1;
function renderResults() {
  const q = fold(query).split(/\s+/).filter(Boolean);
  if (!q.length) { results.hidden = true; input.setAttribute("aria-expanded", "false"); return; }
  hits = shown.slice(0, 8);
  cursor = Math.min(cursor, hits.length - 1);
  results.innerHTML = hits.length ? hits.map((f, i) => {
    const p = f.properties, g = groupFor(p.type);
    const sub = [p.site && p.site !== p.title ? p.site : null, p.place, p.provider].filter(Boolean).join(" · ");
    return `<li role="option" id="opt-${i}" data-i="${i}" aria-selected="${i === cursor}"><i class="dot" style="--c:${g.colour}"></i><span class="r-body"><span class="r-title">${esc(p.title)}</span><span class="r-sub">${esc(sub)}</span></span></li>`;
  }).join("") : `<li class="empty" role="option" aria-disabled="true">No scans match “${esc(query)}”.</li>`;
  results.hidden = false;
  input.setAttribute("aria-expanded", "true");
  if (cursor >= 0) input.setAttribute("aria-activedescendant", `opt-${cursor}`); else input.removeAttribute("aria-activedescendant");
}
input.addEventListener("input", () => { query = input.value; cursor = -1; applyFilter(); renderResults(); });
input.addEventListener("focus", renderResults);
input.addEventListener("keydown", e => {
  if (results.hidden) return;
  if (e.key === "ArrowDown") { e.preventDefault(); cursor = Math.min(cursor + 1, hits.length - 1); renderResults(); }
  else if (e.key === "ArrowUp") { e.preventDefault(); cursor = Math.max(cursor - 1, 0); renderResults(); }
  else if (e.key === "Escape") { results.hidden = true; input.setAttribute("aria-expanded", "false"); }
});
$("search-form").addEventListener("submit", e => {
  e.preventDefault();
  const f = hits[cursor >= 0 ? cursor : 0];
  if (f) choose(f, true);
  else if (shown.length) fitTo(shown);
});
results.addEventListener("mousedown", e => {
  const li = e.target.closest("li[data-i]");
  if (!li) return;
  e.preventDefault();
  choose(hits[+li.dataset.i], true);
});
document.addEventListener("click", e => { if (!e.target.closest(".search")) { results.hidden = true; input.setAttribute("aria-expanded", "false"); } });
document.addEventListener("keydown", e => {
  const typing = /INPUT|TEXTAREA/.test(document.activeElement.tagName);
  if ((e.key === "/" && !typing) || (e.key.toLowerCase() === "k" && (e.metaKey || e.ctrlKey))) { e.preventDefault(); input.focus(); input.select(); }
});

function fitTo(features) {
  const b = new maplibregl.LngLatBounds();
  for (const f of features) b.extend(f.geometry.coordinates);
  map.fitBounds(b, {padding: 60, maxZoom: 12, duration: reduceMotion ? 0 : 900});
}

// ---------- Inspector ----------
// "All rights reserved (view at source only)" -> "All rights reserved"; the full wording shows on hover.
const shortLicence = l => (l || "Not stated").replace(/\s*\(.*\)\s*$/, "")
  .replace("Open Government Licence", "OGL").replace("ADS Terms of Use and Access", "ADS terms").replace("Licence not stated", "Not stated").replace("All rights reserved", "View only");
function stat(label, value) { return `<div><dt>${esc(label)}</dt><dd>${value}</dd></div>`; }
function choose(f, fly) {
  selected = f;
  results.hidden = true; input.setAttribute("aria-expanded", "false");
  if (map.getSource("chosen")) map.getSource("chosen").setData(collection([f]));
  pulseStart = performance.now();
  const p = f.properties, g = groupFor(p.type);
  const [lon, lat] = f.geometry.coordinates;
  $("i-type").hidden = false;
  $("i-type").innerHTML = `<i class="dot" style="--c:${g.colour}"></i>${esc(TYPE_LABEL[p.type] || TYPE_LABEL.unknown)}`;
  $("i-date").textContent = fmtDate(p.date);
  $("i-title").textContent = p.title;
  $("i-title").title = p.title;
  const where = [p.site && p.site !== p.title ? p.site : null, p.site_local && p.site_local !== p.site ? p.site_local : null, p.place].filter(Boolean);
  $("i-place").textContent = where.length ? where.join(" · ") : fmtCoord(lat, lon);
  const lic = safeUrl(p.licence_url);
  $("i-stats").innerHTML =
    stat("Host", esc(p.provider === "Archaeology Data Service" ? "ADS" : p.provider === "Open Heritage 3D" ? "OH3D" : p.provider)) +
    stat("Licence", lic ? `<a href="${esc(lic)}" target="_blank" rel="noopener" title="${esc(p.licence)}">${esc(shortLicence(p.licence))}</a>` : `<span title="${esc(p.licence || "")}">${esc(shortLicence(p.licence))}</span>`) +
    stat("Commercial", p.commercial === "yes" ? "Yes" : p.commercial === "no" ? "No" : "Ask");
  $("i-desc").textContent = p.description || `Published by ${p.provider}. Follow the link to see the scan, its files and how you may use them.`;
  const url = safeUrl(p.url), viewer = safeUrl(p.viewer);
  const actions = [];
  if (viewer) actions.push(`<button type="button" class="btn btn-primary" id="open-viewer"><svg class="ic" aria-hidden="true"><use href="#i-cube"/></svg>Open 3D viewer</button>`);
  if (url) actions.push(`<a class="btn ${viewer ? "btn-ghost" : "btn-primary"}" href="${esc(url)}" target="_blank" rel="noopener">${viewer ? "Source" : "View at source"}<svg class="ic" aria-hidden="true"><use href="#i-out"/></svg></a>`);
  $("i-actions").innerHTML = actions.join("");
  if (viewer) $("open-viewer").addEventListener("click", () => openViewer(p));
  $("i-credit").textContent = p.credit || "";
  $("inspector").scrollTop = 0;
  renderPager();
  // On a phone the panel sits below the map, so bring it into view. Does nothing when it is already visible.
  $("inspector").scrollIntoView({block: "nearest", behavior: reduceMotion ? "auto" : "smooth"});
  try { history.replaceState(null, "", "#scan=" + encodeURIComponent(p.id)); } catch (e) { /* preview sandbox */ }
  if (fly) map.flyTo({center: [lon, lat], zoom: Math.max(map.getZoom(), 12), duration: reduceMotion ? 0 : 1400, essential: true});
}

function renderPager() {
  const stack = selected ? stackOf(selected) : [];
  $("pager").hidden = stack.length < 2;
  if (stack.length > 1) $("pager-text").textContent = `${stack.indexOf(selected) + 1} of ${stack.length} at this point`;
}
function step(by) {
  const stack = stackOf(selected);
  choose(stack[(stack.indexOf(selected) + by + stack.length) % stack.length], false);
}
$("pager-prev").addEventListener("click", () => step(-1));
$("pager-next").addEventListener("click", () => step(1));

function resetInspector() {
  $("i-type").hidden = true;
  $("i-date").textContent = "";
  $("i-title").textContent = "Pick a scan on the map";
  $("i-place").textContent = "Or search for a site, place or host.";
  const hosts = new Set(all.map(f => f.properties.provider)).size;
  const lics = new Set(all.map(f => f.properties.licence)).size;
  const sites = new Set(all.map(f => f.properties.site_id).filter(Boolean)).size;
  $("i-stats").innerHTML = stat("Scans", all.length.toLocaleString()) + stat("Sites", sites.toLocaleString()) + stat("Licences", lics) ;
  $("i-desc").textContent = `Every pin links to the scan where it is published, by ${hosts} hosts so far. We credit each publisher and keep to their licence.`;
  $("i-actions").innerHTML = "";
  $("i-credit").textContent = "";
}

// ---------- Dialogs ----------
function openViewer(p) {
  $("viewer-title").textContent = p.title;
  $("viewer-frame").src = p.viewer;
  $("viewer-credit").textContent = p.credit || "";
  $("viewer").showModal();
}
$("viewer").addEventListener("close", () => { $("viewer-frame").src = "about:blank"; });
$("about-open").addEventListener("click", () => $("about").showModal());
for (const d of document.querySelectorAll("dialog")) {
  d.addEventListener("click", e => { if (e.target === d || e.target.closest("[data-close]")) d.close(); });
}

// ---------- Layer toggles ----------
$("t-cluster").addEventListener("change", () => { if (map.getSource("scans")) addScanLayers(); });
$("t-labels").addEventListener("change", e => {
  for (const l of map.getStyle().layers) if (l.type === "symbol" && l.source !== "scans") map.setLayoutProperty(l.id, "visibility", e.target.checked ? "visible" : "none");
});
map.on("mousemove", e => { $("coords").textContent = fmtCoord(e.lngLat.lat, e.lngLat.lng); });

// ---------- Load ----------
const ready = new Promise(res => map.on("load", res));
fetch("data/scans.geojson").then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(async data => {
  all = data.features;
  for (const f of all) {
    const p = f.properties;
    p._text = fold([p.title, p.site, p.site_local, p.place, p.provider, TYPE_LABEL[p.type]].filter(Boolean).join(" "));
  }
  shown = all;
  const sites = new Set(all.map(f => f.properties.site_id).filter(Boolean)).size;
  $("telemetry").textContent = `${all.length.toLocaleString()} scans · ${sites.toLocaleString()} named sites`;
  applyFilter();
  resetInspector();
  await ready;
  // Keep the credits folded on small screens so they don't cover the map; the (i) button opens them.
  if (innerWidth < 700) document.querySelector(".maplibregl-ctrl-attrib")?.classList.remove("maplibregl-compact-show");
  addScanLayers();
  requestAnimationFrame(animatePulse);

  map.on("click", "clusters", async e => {
    const f = e.features[0];
    const z = await map.getSource("scans").getClusterExpansionZoom(f.properties.cluster_id);
    map.easeTo({center: f.geometry.coordinates, zoom: z, duration: reduceMotion ? 0 : 600});
  });
  map.on("click", "points", e => {
    const id = e.features[0].properties.id;
    const f = all.find(x => x.properties.id === id);
    if (f) choose(f, false);
  });
  for (const id of ["clusters", "points"]) {
    map.on("mouseenter", id, () => { map.getCanvas().style.cursor = "pointer"; });
    map.on("mouseleave", id, () => { map.getCanvas().style.cursor = ""; });
  }

  const m = /scan=([^&]+)/.exec(location.hash);
  const start = m && all.find(f => f.properties.id === decodeURIComponent(m[1]));
  if (start) choose(start, true);
}).catch(err => {
  $("telemetry").textContent = "Scans could not load";
  $("i-title").textContent = "The scan list didn't load";
  $("i-desc").textContent = "Please refresh the page. If it keeps happening, report it on GitHub.";
  console.error(err);
});
