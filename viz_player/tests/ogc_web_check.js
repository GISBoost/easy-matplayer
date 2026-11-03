// Usługi OGC w przeglądarce (viz_player/ogc_web.js) pod node na fixturach z test_ogc.py. Uruchamia test_ogc_web.py:
//   node ogc_web_check.js <fixtures.json>   ->  JSON z wynikami na stdout
const fs = require("fs");
const O = require("../ogc_web.js");

const fx = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const query = (url) => Object.fromEntries(new URL(url).searchParams);
const fail = async (fn) => { try { await fn(); return null; } catch (e) { return e instanceof O.OgcError ? e.message : "INNY: " + e; } };

(async () => {
  const out = {};
  const texts = {"GetCapabilities": null};
  const fetchText = async (url) => (url.includes("WMTS") ? fx.wmts : fx.wms);
  const wms = await O.capabilities("http://example.test/wms", fetchText);
  const wmts = await O.capabilities("http://example.test/wmts", fetchText);
  out.wms = {title: wms.title, getmap: wms.getmap, layers: wms.layers.map((l) => [l.name, l.crs])};
  const spec = (cap, name) => O.makeSpec(cap, name);
  out.orto = spec(wms, "orto");
  out.geo = spec(wms, "geo");
  out.dzialki = await fail(() => spec(wms, "dzialki"));
  wms.layers.push({name: "stopnie", title: "s", path: "s", crs: ["EPSG:4326"]});
  out.stopnie = spec(wms, "stopnie");
  out.urls = {
    orto000: query(O.tileUrl(out.orto, 0, 0, 0)), orto110: query(O.tileUrl(out.orto, 1, 1, 0)),
    stopnie110: query(O.tileUrl(out.stopnie, 1, 1, 0)), geo110: query(O.tileUrl(out.geo, 1, 1, 0)),
  };
  out.wmtsLayers = wmts.layers.map((l) => l.name);
  out.wmtsSpec = spec(wmts, "orto");
  out.wmtsRest = O.tileUrl(out.wmtsSpec, 2, 3, 1);
  const kvp = Object.assign({}, out.wmtsSpec);
  delete kvp.rest;
  out.wmtsKvp = query(O.tileUrl(kvp, 1, 1, 0));
  wmts.layers[0].sets = ["stary"];
  out.wmtsNoMerc = await fail(() => spec(wmts, "orto"));
  const xyz = await O.capabilities("https://t.example/{z}/{x}/{y}.png");
  out.xyz = {spec: spec(xyz, "xyz"), url: O.xyzTileUrl("https://{s}.t/{z}/{x}/{-y}.png", 3, 5, 2), fetched: O.tileUrl(spec(xyz, "xyz"), 4, 8, 6)};
  out.empty = await fail(() => O.capabilities("  "));
  out.scheme = await fail(() => O.capabilities("file:///c:/windows/win.ini"));
  out.notXml = await fail(() => O.capabilities("http://example.test/wms", async () => "<html><body>404"));
  out.errXml = await fail(() => O.capabilities("http://example.test/wms", async () => "<ServiceExceptionReport><ServiceException>zła warstwa</ServiceException></ServiceExceptionReport>"));
  out.entities = O.parseXml('<a x="&amp;1">&lt;b&gt; <![CDATA[<c>]]><!-- k --></a>');
  globalThis.location = {protocol: "https:"};
  out.mixed = await fail(() => O.capabilities("http://example.test/wms", fetchText));
  delete globalThis.location;
  out.epsg = ["urn:ogc:def:crs:EPSG::3857", "urn:ogc:def:crs:EPSG:6.18.3:3857", "EPSG:2180", "epsg:900913", "CRS:84"].map(O.epsg);

  // host web: te same wywołania co Api.ogc_* w window.py, lista w storage, błędy sieci jako zdanie
  const mem = {};
  const storage = {getItem: (k) => (k in mem ? mem[k] : null), setItem: (k, v) => { mem[k] = v; }};
  let png = true;
  const deps = {
    fetchText, newId: (() => { let n = 0; return () => "id" + ++n; })(),
    fetchBinary: async (url) => (url.includes("down") ? Promise.reject(new O.OgcError("sieć")) :
      png ? {ctype: "image/png", buf: new Uint8Array([137, 80, 78, 71]).buffer} : {ctype: "text/xml", buf: new TextEncoder().encode("<ServiceException>brak warstwy</ServiceException>").buffer}),
  };
  const host = O.createWebOgc(storage, deps);
  const conn = await host.ogc_connect("http://example.test/wms");
  out.connect = {status: conn.status, kind: conn.kind, layers: conn.layers.map((l) => [l.name, l.ok, l.note])};
  const added = await host.ogc_add("", "http://example.test/wms", "orto");
  await host.ogc_set("id1", false, 7);
  out.added = {name: added.service.name, id: added.service.id};
  out.listed = await host.ogc_list();
  out.reloaded = await O.createWebOgc(storage, deps).ogc_list();
  out.tileOk = await host.ogc_tile("id1", 3, 4, 2);
  out.tileOk = {mime: out.tileOk.mime, len: out.tileOk.data.byteLength};
  png = false;
  out.tileBad = await host.ogc_tile("id1", 3, 4, 2);
  out.tileUnknown = await host.ogc_tile("nie-ma", 3, 4, 2);
  out.addBadLayer = await host.ogc_add("x", "http://example.test/wms", "brak");
  await host.ogc_remove("id1");
  out.afterRemove = (await host.ogc_list()).length + "/" + JSON.parse(mem.easyMatplayerServices).length;
  const broken = O.createWebOgc({getItem: () => "to nie json", setItem: () => { throw new Error("pełny"); }}, deps);
  out.brokenStore = (await broken.ogc_list()).length + "/" + (await broken.ogc_add("a", "http://example.test/wms", "orto")).status;
  console.log(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
