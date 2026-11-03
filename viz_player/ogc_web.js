// Usługi mapowe OGC w przeglądarce (wersja web): odpowiednik viz_player/ogc.py bez Pythona.
// GetCapabilities, wybór warstwy i adres kafelka dla WMS (EPSG:3857 i 4326), WMTS (EPSG:3857, 256 px) i XYZ.
// Inne układy (np. EPSG:2180) przelicza tylko aplikacja: w web warstwa jest szara z powodem.
// Serwer bez Access-Control-Allow-Origin nie da się obejść bez pośrednika, więc błąd pobrania jest pokazany wprost.
// Działa pod node (test_ogc_web.py) i w przeglądarce; bez DOMParsera, bo node go nie ma.
"use strict";
const OgcWeb = (() => {

const ORIGIN = 20037508.342789244;
const SCALE0 = 559082264.0287178;
const WEBMERC = new Set(["3857", "900913", "102100", "102113", "3785"]);

class OgcError extends Error {}

// Teksty idą przez F() strony (tłumaczenie); pod node bez F zostaje polski szablon.
function msg(text, vars) {
  vars = vars || {};
  if (typeof F === "function") return F(text, vars);
  return Object.keys(vars).reduce((s, k) => s.split("{" + k + "}").join(vars[k]), text);
}

// ---- mały parser XML: tag bez przestrzeni nazw, atrybuty, tekst. Wystarcza dla GetCapabilities. ----
const ENT = {lt: "<", gt: ">", amp: "&", quot: '"', apos: "'"};
const unent = (s) => s.replace(/&(#x[\da-f]+|#\d+|\w+);/gi, (m, e) =>
  e[0] === "#" ? String.fromCodePoint(e[1].toLowerCase() === "x" ? parseInt(e.slice(2), 16) : +e.slice(1)) : (ENT[e] !== undefined ? ENT[e] : m));

function parseXml(src) {
  const root = {tag: "#doc", attrs: {}, kids: [], text: ""};
  const stack = [root];
  const re = /<!--[\s\S]*?-->|<!\[CDATA\[([\s\S]*?)\]\]>|<\?[\s\S]*?\?>|<!DOCTYPE[^>]*>|<(\/?)([\w:.-]+)((?:\s+[\w:.-]+\s*=\s*(?:"[^"]*"|'[^']*'))*)\s*(\/?)>|([^<]+)/y;
  let pos = 0;
  while (pos < src.length) {
    re.lastIndex = pos;
    const m = re.exec(src);
    if (!m) throw new OgcError("znak " + pos);
    pos = re.lastIndex;
    const top = stack[stack.length - 1];
    if (m[1] !== undefined) top.text += m[1];
    else if (m[6] !== undefined) top.text += unent(m[6]);
    else if (m[3] !== undefined) {
      const local = m[3].slice(m[3].lastIndexOf(":") + 1);
      if (m[2]) {
        if (stack.length < 2 || top.tag !== local) throw new OgcError("zły koniec znacznika " + m[3]);
        stack.pop();
      } else {
        const attrs = {};
        for (const a of m[4].matchAll(/([\w:.-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')/g)) attrs[a[1].slice(a[1].lastIndexOf(":") + 1)] = unent(a[2] !== undefined ? a[2] : a[3]);
        const el = {tag: local, attrs, kids: [], text: ""};
        top.kids.push(el);
        if (!m[5]) stack.push(el);
      }
    }
  }
  if (stack.length !== 1 || root.kids.length !== 1) throw new OgcError("niedomknięty dokument");
  return root.kids[0];
}

const kids = (el, name) => el.kids.filter((c) => c.tag === name);
const kid = (el, name) => kids(el, name)[0] || null;
const text = (el, name, def) => { const k = el && kid(el, name); return k ? k.text.trim() : (def === undefined ? "" : def); };
const findAll = (el, name) => { const out = []; (function walk(e) { if (e.tag === name) out.push(e); e.kids.forEach(walk); })(el); return out; };
const allText = (el) => el.text + el.kids.map(allText).join("");
const href = (el) => el.attrs.href || null;

function epsg(code) {
  const m = /EPSG:(?:[\d.]*:)?(\d+)/i.exec(String(code));
  return m ? m[1] : null;
}

// ---- adresy ----
function checkUrl(url) {
  let u;
  try { u = new URL(url); } catch (e) { throw new OgcError(msg("Adres usługi musi zaczynać się od http:// albo https://")); }
  if (u.protocol !== "http:" && u.protocol !== "https:") throw new OgcError(msg("Adres usługi musi zaczynać się od http:// albo https://"));
  if (u.protocol === "http:" && globalThis.location && location.protocol === "https:") {
    throw new OgcError(msg("Ta strona jest na https, więc przeglądarka zablokuje usługę na http://. Użyj adresu https albo aplikacji."));
  }
  return u;
}

// Dokłada parametry; klucze z adresu użytkownika (np. map=...) zostają, nasze nadpisują bez względu na wielkość liter.
function withQuery(base, params) {
  const u = new URL(base);
  const mine = new Set(Object.keys(params).map((k) => k.toLowerCase()));
  const out = new URLSearchParams();
  for (const [k, v] of u.searchParams) if (!mine.has(k.toLowerCase())) out.append(k, v);
  for (const k of Object.keys(params)) out.append(k, String(params[k]));
  u.search = out.toString();
  u.hash = "";
  return u.toString();
}

async function fetchOgc(url, kind) {
  checkUrl(url);
  let res;
  try {
    res = await fetch(url);
  } catch (e) {
    // przeglądarka nie odróżnia braku CORS od braku sieci, więc nie udajemy, że znamy przyczynę
    throw new OgcError(msg("Przeglądarka nie pobrała danych: serwer nie odpowiada albo nie wysyła nagłówka CORS, którego wymaga strona. Aplikacja nie ma tego ograniczenia."));
  }
  if (!res.ok) throw new OgcError(msg("Usługa nie odpowiada: {exc}", {exc: "HTTP " + res.status}));
  return kind === "text" ? res.text() : {ctype: res.headers.get("Content-Type") || "", buf: await res.arrayBuffer()};
}

// ---- GetCapabilities ----
async function capabilities(url, fetchText) {
  url = (url || "").trim();
  if (!url) throw new OgcError(msg("Wpisz adres usługi."));
  checkUrl(url);
  if (url.includes("{z}") && url.includes("{x}")) {
    return {kind: "xyz", url, title: "", template: url, layers: [{name: "xyz", title: "Kafelki XYZ", path: "Kafelki XYZ", crs: ["EPSG:3857"]}]};
  }
  const order = url.toLowerCase().includes("wmts") ? ["WMTS", "WMS"] : ["WMS", "WMTS"];
  let last = null;
  for (const service of order) {
    const params = {SERVICE: service, REQUEST: "GetCapabilities"};
    if (service === "WMTS") params.VERSION = "1.0.0";
    const body = await (fetchText || ((u) => fetchOgc(u, "text")))(withQuery(url, params));
    let root;
    try { root = parseXml(body); } catch (e) {
      last = new OgcError(msg("Odpowiedź usługi nie jest XML-em ({exc}).", {exc: e.message}));
      continue;
    }
    if (root.tag === "WMS_Capabilities" || root.tag === "WMT_MS_Capabilities") return parseWms(root, url);
    if (root.tag === "Capabilities") return parseWmts(root, url);
    last = new OgcError(msg("Usługa zwróciła błąd: {text}", {text: allText(root).split(/\s+/).filter(Boolean).join(" ").slice(0, 200) || root.tag}));
  }
  throw last || new OgcError(msg("Nie rozpoznano usługi."));
}

function parseWms(root, url) {
  const version = root.attrs.version || "1.3.0";
  const cap = kid(root, "Capability");
  if (!cap) throw new OgcError("Brak sekcji Capability w opisie WMS.");
  let getmap = null, formats = [];
  const req = kid(cap, "Request"), gm = req && kid(req, "GetMap");
  if (gm) {
    formats = kids(gm, "Format").map((f) => f.text.trim());
    const o = findAll(gm, "OnlineResource")[0];
    if (o) getmap = href(o);
  }
  const layers = [];
  (function walk(el, crs, trail) {
    const mine = new Set(crs);
    for (const tag of ["CRS", "SRS"]) for (const c of kids(el, tag)) c.text.split(/\s+/).filter(Boolean).forEach((v) => mine.add(v));
    const title = text(el, "Title");
    const here = title ? trail.concat([title]) : trail;
    const name = text(el, "Name");
    if (name) layers.push({name, title: title || name, path: here.join(" / "), crs: [...mine].sort()});
    kids(el, "Layer").forEach((child) => walk(child, mine, here));
  })(kid(cap, "Layer") || {tag: "", kids: [], text: "", attrs: {}}, new Set(), []);
  const svc = kid(root, "Service");
  return {kind: "wms", url, title: svc ? text(svc, "Title") : "", version, getmap: getmap || url, formats, layers};
}

function parseWmts(root, url) {
  const contents = kid(root, "Contents");
  if (!contents) throw new OgcError("Brak sekcji Contents w opisie WMTS.");
  let kvp = null;
  for (const op of findAll(root, "Operation")) {
    if (op.attrs.name === "GetTile") { const g = findAll(op, "Get")[0]; if (g) { kvp = href(g); break; } }
  }
  const sets = {};
  for (const ms of kids(contents, "TileMatrixSet")) {
    const matrices = kids(ms, "TileMatrix").map((tm) => {
      const top = text(tm, "TopLeftCorner").split(/\s+/).filter(Boolean);
      return {id: text(tm, "Identifier"), scale: parseFloat(text(tm, "ScaleDenominator", "0")) || 0,
        tw: parseInt(text(tm, "TileWidth", "256"), 10) || 256, th: parseInt(text(tm, "TileHeight", "256"), 10) || 256,
        top: top.length === 2 ? top.map(Number) : null};
    });
    sets[text(ms, "Identifier")] = {crs: epsg(text(ms, "SupportedCRS")), matrices};
  }
  const layers = kids(contents, "Layer").map((ly) => {
    const ident = text(ly, "Identifier");
    const styles = kids(ly, "Style");
    const def = styles.find((s) => s.attrs.isDefault === "true");
    const rest = {};
    for (const ru of kids(ly, "ResourceURL")) if ((ru.attrs.resourceType || "tile") === "tile") rest[ru.attrs.format || ""] = ru.attrs.template || "";
    const links = kids(ly, "TileMatrixSetLink").map((l) => text(l, "TileMatrixSet"));
    const crs = [...new Set(links.map((s) => sets[s] && sets[s].crs).filter(Boolean).map((c) => "EPSG:" + c))].sort();
    return {name: ident, title: text(ly, "Title") || ident, path: text(ly, "Title") || ident,
      formats: kids(ly, "Format").map((f) => f.text.trim()), style: def ? text(def, "Identifier") : (styles.length ? text(styles[0], "Identifier") : "default"),
      rest, sets: links, crs};
  });
  const si = kid(root, "ServiceIdentification");
  return {kind: "wmts", url, title: si ? text(si, "Title") : "", kvp: kvp || url, sets, layers};
}

// ---- wybór układu i opis warstwy ----
function pickFormat(formats, prefer) {
  for (const want of prefer || ["image/png", "image/jpeg"]) if (formats.includes(want)) return want;
  const images = formats.filter((f) => f.startsWith("image/"));
  return images[0] || formats[0] || "image/png";
}

function makeSpec(cap, layerName) {
  const layer = cap.layers.find((l) => l.name === layerName);
  if (!layer) throw new OgcError(msg("Usługa nie ma warstwy {layer_name}.", {layer_name: layerName}));
  if (cap.kind === "xyz") return {kind: "xyz", template: cap.template};
  if (cap.kind === "wms") {
    const web = layer.crs.find((c) => WEBMERC.has(epsg(c)));
    const spec = {kind: "wms", getmap: cap.getmap, version: cap.version, layer: layerName, format: pickFormat(cap.formats)};
    if (web) return Object.assign(spec, {crs: web, mode: "3857"});
    if (layer.crs.includes("CRS:84") || layer.crs.some((c) => epsg(c) === "4326")) {
      const lonlat = layer.crs.includes("CRS:84") && cap.version >= "1.3" ? "CRS:84" : "EPSG:4326";
      return Object.assign(spec, {crs: lonlat, mode: "4326"});
    }
    const other = layer.crs.find((c) => epsg(c));
    if (!other) throw new OgcError(msg("Warstwa nie podaje żadnego układu współrzędnych."));
    throw new OgcError(msg("Układ {crs} jest obsługiwany tylko w aplikacji.", {crs: other}));
  }
  let best = null;
  for (const id of layer.sets) {
    const tms = cap.sets[id];
    if (tms && WEBMERC.has(tms.crs) && tms.matrices.length && tms.matrices.every((m) => m.tw === 256 && m.th === 256)) { best = [id, tms]; break; }
  }
  if (!best) {
    const have = [...new Set(layer.sets.filter((s) => cap.sets[s]).map((s) => "EPSG:" + cap.sets[s].crs))].sort().join(", ") || "brak";
    throw new OgcError(msg("Warstwa WMTS nie ma zestawu kafelków w EPSG:3857 (256 px); ma: {have}.", {have}));
  }
  const [setId, tms] = best;
  const matrices = {};
  for (const m of tms.matrices) {
    if (m.scale > 0) {
      const z = Math.round(Math.log2(SCALE0 / m.scale));
      if (Math.abs(SCALE0 / 2 ** z - m.scale) / m.scale < 1e-3) matrices[z] = m.id;
    }
  }
  if (!Object.keys(matrices).length) throw new OgcError(msg("Zestaw kafelków WMTS nie ma skal zgodnych z siatką Web Mercator."));
  const fmt = pickFormat(layer.formats);
  const spec = {kind: "wmts", layer: layerName, style: layer.style, set: setId, format: fmt, matrices, kvp: cap.kvp};
  if (layer.rest[fmt]) spec.rest = layer.rest[fmt];
  return spec;
}

// ---- kafelki ----
function tileBbox3857(z, x, y) {
  const size = 2 * ORIGIN / 2 ** z;
  return [-ORIGIN + x * size, ORIGIN - (y + 1) * size, -ORIGIN + (x + 1) * size, ORIGIN - y * size];
}
const toLonLat = (mx, my) => [mx / ORIGIN * 180, (2 * Math.atan(Math.exp(my / ORIGIN * Math.PI)) - Math.PI / 2) * 180 / Math.PI];

function wmsTileUrl(spec, z, x, y) {
  const [minx, miny, maxx, maxy] = tileBbox3857(z, x, y);
  const v13 = spec.version >= "1.3";
  let bbox;
  if (spec.mode === "3857") bbox = [minx, miny, maxx, maxy];
  else if (spec.mode === "4326") {
    const [lon0, lat0] = toLonLat(minx, miny), [lon1, lat1] = toLonLat(maxx, maxy);
    bbox = v13 && spec.crs === "EPSG:4326" ? [lat0, lon0, lat1, lon1] : [lon0, lat0, lon1, lat1];
  } else throw new OgcError(msg("Układ {crs} jest obsługiwany tylko w aplikacji.", {crs: spec.crs}));
  return withQuery(spec.getmap, {
    SERVICE: "WMS", VERSION: spec.version, REQUEST: "GetMap", LAYERS: spec.layer, STYLES: "", FORMAT: spec.format, TRANSPARENT: "TRUE",
    WIDTH: 256, HEIGHT: 256, [v13 ? "CRS" : "SRS"]: spec.crs, BBOX: bbox.join(","),
  });
}

function wmtsTileUrl(spec, z, x, y) {
  const ident = spec.matrices[String(z)];
  if (ident === undefined) throw new OgcError(msg("Brak poziomu {z} w zestawie kafelków.", {z}));
  if (spec.rest) {
    let url = spec.rest;
    for (const [key, val] of [["TileMatrixSet", spec.set], ["TileMatrix", ident], ["TileRow", y], ["TileCol", x], ["Style", spec.style]]) {
      url = url.replace(new RegExp("\\{" + key + "\\}", "gi"), String(val));
    }
    return url;
  }
  return withQuery(spec.kvp, {SERVICE: "WMTS", REQUEST: "GetTile", VERSION: "1.0.0", LAYER: spec.layer, STYLE: spec.style,
    TILEMATRIXSET: spec.set, TILEMATRIX: ident, TILEROW: y, TILECOL: x, FORMAT: spec.format});
}

const xyzTileUrl = (template, z, x, y) =>
  template.replace("{s}", "a").replace("{-y}", String(2 ** z - 1 - y)).replace("{z}", String(z)).replace("{x}", String(x)).replace("{y}", String(y));

function tileUrl(spec, z, x, y) {
  if (spec.kind === "xyz") return xyzTileUrl(spec.template, z, x, y);
  return spec.kind === "wms" ? wmsTileUrl(spec, z, x, y) : wmtsTileUrl(spec, z, x, y);
}

// ---- odpowiednik Api.ogc_* z window.py (te same nazwy i kształty wyników), lista usług w localStorage ----
const STORE_KEY = "easyMatplayerServices";
function createStore(storage) {
  const read = () => { try { const v = JSON.parse(storage.getItem(STORE_KEY)); return Array.isArray(v) ? v : []; } catch (e) { return []; } };
  const write = (list) => { try { storage.setItem(STORE_KEY, JSON.stringify(list)); } catch (e) { /* bez zapisu: usługi tylko do odświeżenia strony */ } };
  return {read, write};
}

function createWebOgc(storage, deps) {
  deps = deps || {};
  const store = createStore(storage || {getItem() { return null; }, setItem() {}});
  const caps = {};
  let services = store.read();
  const saved = () => store.write(services);
  return {
    async ogc_connect(url) {
      let cap;
      try { cap = await capabilities(url, deps.fetchText); } catch (e) {
        if (e instanceof OgcError) return {status: "error", message: e.message};
        throw e;
      }
      caps[url.trim()] = cap;
      const layers = cap.layers.map((layer) => {
        const row = {name: layer.name, title: layer.title, path: layer.path};
        try {
          const spec = makeSpec(cap, layer.name);
          return Object.assign(row, {ok: true, note: (spec.crs || "EPSG:3857") + (spec.mode === "4326" ? " " + msg("(przeliczany ze stopni)") : "")});
        } catch (e) {
          if (!(e instanceof OgcError)) throw e;
          return Object.assign(row, {ok: false, note: e.message});
        }
      });
      return {status: "ok", kind: cap.kind, title: cap.title, layers};
    },
    async ogc_add(name, url, layer) {
      let spec;
      try {
        const cap = caps[url.trim()] || await capabilities(url, deps.fetchText);
        spec = makeSpec(cap, layer);
      } catch (e) {
        if (e instanceof OgcError) return {status: "error", message: e.message};
        throw e;
      }
      const id = (deps.newId || (() => Math.random().toString(16).slice(2, 10)))();
      const entry = {id, name: (name || "").trim() || layer, url: url.trim(), spec, on: true, opacity: 1.0};
      services.push(entry);
      saved();
      return {status: "ok", service: entry};
    },
    // kopie: pola tylko widokowe (err) nie wpadają do zapisu
    async ogc_list() { return services.map((v) => Object.assign({}, v)); },
    async ogc_remove(id) { services = services.filter((s) => s.id !== id); saved(); return true; },
    async ogc_set(id, on, opacity) {
      for (const s of services) if (s.id === id) { s.on = !!on; s.opacity = Math.min(1, Math.max(0, +opacity)); }
      saved();
      return true;
    },
    // {mime, data: ArrayBuffer} albo {error: zdanie}
    async ogc_tile(id, z, x, y) {
      const s = services.find((v) => v.id === id);
      if (!s) return {error: "nieznana usługa"};
      try {
        const r = await (deps.fetchBinary || ((u) => fetchOgc(u, "bin")))(tileUrl(s.spec, z, x, y));
        if (!r.ctype.toLowerCase().startsWith("image/")) {
          const body = new TextDecoder().decode(r.buf.slice(0, 400));
          return {error: msg("Usługa zwróciła nie obraz: {text}", {text: body.split(/\s+/).filter(Boolean).join(" ").slice(0, 160)})};
        }
        return {mime: r.ctype.split(";")[0].trim(), data: r.buf};
      } catch (e) {
        return {error: e instanceof OgcError ? e.message : String(e)};
      }
    },
  };
}

  return {OgcError, parseXml, epsg, withQuery, capabilities, makeSpec, tileUrl, wmsTileUrl, wmtsTileUrl, xyzTileUrl, tileBbox3857, createWebOgc};
})();
if (typeof module !== "undefined" && module.exports) module.exports = OgcWeb;
