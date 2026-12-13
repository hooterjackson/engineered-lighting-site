/* PCB Explorer (/pcb-explorer/).
 *
 * One page for every board in the fixture. The catalog and every board's data
 * come from docs/assets/pcb-explorer/manifest.json, written by
 * tools/pcb/pcbx_build.py. Two kinds of board data are read:
 *
 *   pcbx/1   boards drawn by the explorer's exporter from pinned CAD or CAM
 *   el-pcb/1 the main board's published Doc 9 data (board, teaching and BOM JSON),
 *            read in place through a small adapter so the explorer never copies it
 *
 * Coordinate contract, shared with docs/js/pcb-viewer.js:
 *   - world space is board millimetres, x right, y down, unmirrored
 *   - the root <svg> viewBox is the pan/zoom state, in world units
 *   - the back view is ONE transform, matrix(-1 0 0 1 M 0), on the group that
 *     holds every layer, highlight and hit shape; nothing else is mirrored
 *   - pointer positions come back through that group's getScreenCTM().inverse()
 *
 * The pan/zoom core and DOM helpers are borrowed from pcb-viewer.js through
 * window.elPcbKit, so the explorer and Doc 9 behave alike. Only the selected
 * board is ever loaded; switching boards drops the previous one's drawing.
 */
(function () {
  "use strict";

  var SVGNS = "http://www.w3.org/2000/svg";
  var KINDS = [["electrical", "Electrical"], ["mechanical", "Mechanical"], ["material", "Material and overlays"]];
  var KIND_WORD = { electrical: "Electrical", mechanical: "Mechanical", material: "Material" };
  var Z = { edge: 90, holes: 80, material: 70, silk: 60, fab: 55, mask: 50, copper: 40, courtyard: 30 };
  var LIST_LIMIT = 80;
  // A 1 × 1 transparent-film probe. Decoding it tests AVIF in the browser's image path.
  var AVIF_PROBE = "data:image/avif;base64,AAAAIGZ0eXBhdmlmAAAAAGF2aWZtaWYxbWlhZk1BMUIAAAGGbWV0YQAAAAAAAAAhaGRscgAAAAAAAAAAcGljdAAAAAAAAAAAAAAAAAAAAAAOcGl0bQAAAAAAAQAAACxpbG9jAAAAAEQAAAIAAQAAAAEAAAG/AAAAGgACAAAAAQAAAa4AAAARAAAAQmlpbmYAAAAAAAIAAAAaaW5mZQIAAAAAAQAAYXYwMUNvbG9yAAAAABppbmZlAgAAAAACAABhdjAxQWxwaGEAAAAAGmlyZWYAAAAAAAAADmF1eGwAAgABAAEAAADDaXBycAAAAJ1pcGNvAAAAFGlzcGUAAAAAAAAAAQAAAAEAAAAQcGl4aQAAAAADCAgIAAAADGF2MUOBAAwAAAAAE2NvbHJuY2x4AAEADQAGgAAAAA5waXhpAAAAAAEIAAAADGF2MUOBABwAAAAAOGF1eEMAAAAAdXJuOm1wZWc6bXBlZ0I6Y2ljcDpzeXN0ZW1zOmF1eGlsaWFyeTphbHBoYQAAAAAeaXBtYQAAAAAAAAACAAEEAQKDBAACBAEFhgcAAAAzbWRhdBIACgQYAAYVMgcUAAwxAAFIEgAKBRgABgQgMg8UAAMMMMQAAHlM0sFdOxA=";

  var root = document.getElementById("pcbx");
  if (!root) return;

  function q(name) { return root.querySelector('[data-pcbx="' + name + '"]'); }
  var kit = null, el = null;

  function svg(name, attrs, parent) {
    var node = document.createElementNS(SVGNS, name);
    if (attrs) Object.keys(attrs).forEach(function (k) { if (attrs[k] !== null && attrs[k] !== undefined) node.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(node);
    return node;
  }
  function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }
  function text(tag, cls, value, parent) { var n = el(tag, { class: cls, text: value }, parent); return n; }
  function fetchJSON(url) {
    return fetch(url).then(function (r) { if (!r.ok) throw new Error(url + " returned " + r.status); return r.json(); });
  }
  function refKey(ref) {
    var m = /^([A-Za-z_]+)(\d+)$/.exec(ref || "");
    return m ? [m[1], parseInt(m[2], 10)] : [ref || "", 0];
  }
  function byRef(a, b) {
    var ka = refKey(a.ref || a.id), kb = refKey(b.ref || b.id);
    if (ka[0] !== kb[0]) return ka[0] < kb[0] ? -1 : 1;
    return ka[1] - kb[1];
  }
  function fill(template, f) {
    return String(template || "").replace(/\{(\w+)\}/g, function (_, k) {
      if (k === "ref") return f.ref || f.id;
      return f.v && f.v[k] !== undefined ? f.v[k] : "";
    });
  }
  function firstSentences(s, n) {
    var parts = String(s || "").match(/[^.!?]+[.!?]+(\s|$)/g);
    return parts ? parts.slice(0, n).join("").trim() : String(s || "");
  }

  /* ------------------------------------------------------------------ state */
  var state = {
    manifest: null, manifestURL: null,
    board: null, rev: null, entry: null, data: null,
    face: "F", appearance: "drawing", preference: null, layers: {}, layerChoices: {},
    kinds: { electrical: true, mechanical: true, material: true },
    hover: null, pinned: null, setOn: null, query: "", group: null,
    reduced: false, loadToken: 0
  };
  var ui = {};
  var pz = null;
  var renderFrame = null, imageProbe = null, imageFormat = null;

  function boot() {
    kit = window.elPcbKit;
    if (!kit || !window.fetch || !window.DOMPoint) return fail("This browser cannot run the explorer.");
    el = kit.el;
    try { state.reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch (e) {}
    state.manifestURL = new URL(root.dataset.manifest, location.href).href;
    root.dataset.state = "loading";
    fetchJSON(state.manifestURL).then(function (m) {
      state.manifest = m;
      buildShell();
      var want = readHash();
      var linked = locateEntry(want.board, want.rev);
      var first = linked || defaultEntry();
      root.querySelector(".pcbx-app").hidden = false;
      q("static").hidden = true;
      return selectBoard(first.board.id, first.rev.id, want, linked ? "rendered" : "drawing");
    }).then(function () {
      root.dataset.state = "ready";
      window.addEventListener("hashchange", function () {
        var want = readHash();
        var linked = locateEntry(want.board, want.rev);
        var hit = linked || defaultEntry();
        var appearance = linked ? "rendered" : "drawing";
        if (!state.data || hit.board.id !== state.board.id || hit.rev.id !== state.rev.id) {
          selectBoard(hit.board.id, hit.rev.id, want, appearance);
        } else {
          chooseAppearance(want, appearance);
          if ((want.side || "F") !== state.face) setFace(want.side || "F", true);
          applyWant(want);
          if (state.appearance === "drawing") clearRender();
          syncAppearance();
          queueRender();
        }
      });
    }).catch(function (err) { fail("The explorer could not load its board list.", err); });
  }

  function fail(message, err) {
    root.dataset.state = "error";
    var app = root.querySelector(".pcbx-app");
    if (app) app.hidden = true;
    var stat = q("static");
    if (stat) {
      stat.hidden = false;
      var note = q("fallback-note");
      if (note) note.textContent = message + " Every board, revision and status is listed below, each with a still drawing from its native file.";
    }
    if (err && window.console && console.warn) console.warn("[pcbx] " + (err.message || err));
  }

  /* ---------------------------------------------------------------- catalog */
  function allEntries() {
    var out = [];
    state.manifest.families.forEach(function (fam) {
      fam.boards.forEach(function (b) { b.revisions.forEach(function (r) { out.push({ family: fam, board: b, rev: r }); }); });
    });
    return out;
  }
  function locateEntry(boardId, revId) {
    if (!boardId) return null;
    var list = allEntries().filter(function (e) { return e.board.id === boardId; });
    if (!list.length) return null;
    return list.filter(function (e) { return e.rev.id === revId; })[0] || list[0];
  }
  function defaultEntry() { return allEntries()[0]; }

  function buildShell() {
    ui.catalog = q("catalog");
    ui.canvas = q("canvas");
    ui.detail = q("detail");
    ui.list = q("list");
    ui.count = q("count");
    ui.search = q("search");
    ui.tip = q("tip");
    ui.live = q("live");
    ui.rev = q("rev");
    ui.sides = q("sides");
    ui.appearance = q("appearance");
    ui.renderCaption = q("render-caption");
    ui.renderNote = q("render-note");
    ui.renderSource = q("render-source");
    ui.renderFacts = q("render-facts");
    ui.layers = q("layers");
    ui.kinds = q("kinds");
    ui.groups = q("groups");
    ui.loading = q("loading");

    state.manifest.families.forEach(function (fam) {
      if (!fam.boards.length) return;
      var sec = el("section", { class: "pcbx-fam" }, ui.catalog);
      text("h2", "pcbx-fam__label", fam.label, sec);
      fam.boards.forEach(function (b) {
        var cur = b.revisions.filter(function (r) { return !r.archive; })[0] || b.revisions[0];
        var btn = el("button", { type: "button", class: "pcbx-board", "data-board": b.id, "aria-pressed": "false" }, sec);
        text("span", "pcbx-board__name", b.label, btn);
        text("span", "pcbx-board__rev", cur.short + (b.revisions.length > 1 ? " · " + b.revisions.length + " revisions" : ""), btn);
        var chip = text("span", "pcbx-status", cur.status.label, btn);
        chip.dataset.status = cur.status.code;
        btn.addEventListener("click", function () { selectBoard(b.id, cur.id, {}); pushHash(); });
      });
    });

    ui.rev.addEventListener("change", function () { selectBoard(state.board.id, ui.rev.value, {}); pushHash(); });
    ui.appearance.querySelectorAll("button").forEach(function (button) {
      button.addEventListener("click", function () { setAppearance(button.dataset.view); });
    });
    q("zoom-in").addEventListener("click", function () { pz && pz.zoomBy(1 / 1.3); });
    q("zoom-out").addEventListener("click", function () { pz && pz.zoomBy(1.3); });
    q("fit").addEventListener("click", function () { fit(); });
    ui.search.addEventListener("input", function () { state.query = ui.search.value; renderList(); });
    ui.search.addEventListener("keydown", function (e) {
      if (e.key === "Enter") { var b = ui.list.querySelector("button"); if (b) { b.click(); e.preventDefault(); } }
    });
    KINDS.forEach(function (k) {
      var lab = el("label", { class: "pcbx-check" }, ui.kinds);
      var input = el("input", { type: "checkbox", value: k[0] }, lab);
      input.checked = true;
      text("span", "", k[1], lab);
      input.addEventListener("change", function () {
        state.kinds[k[0]] = input.checked;
        if (state.hover && !visibleFeature(state.hover)) state.hover = null;
        drawHighlights(); renderList();
      });
    });
    // Close the other popover when one opens, and both on Escape.
    root.querySelectorAll(".pcbx-pop").forEach(function (pop) {
      pop.addEventListener("toggle", function () {
        if (!pop.open) return;
        root.querySelectorAll(".pcbx-pop").forEach(function (o) { if (o !== pop) o.open = false; });
      });
      pop.addEventListener("keydown", function (e) {
        if (e.key === "Escape") { pop.open = false; pop.querySelector("summary").focus(); }
      });
    });
    wireCanvas();
    window.addEventListener("resize", queueRender);
    if (window.ResizeObserver) new ResizeObserver(queueRender).observe(ui.canvas);
  }

  function markCatalog() {
    ui.catalog.querySelectorAll(".pcbx-board").forEach(function (b) {
      var on = b.dataset.board === state.board.id;
      b.setAttribute("aria-pressed", on ? "true" : "false");
      if (on) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current");
    });
  }

  /* ------------------------------------------------------------- loading */
  function selectBoard(boardId, revId, want, defaultAppearance) {
    var hit = locateEntry(boardId, revId);
    if (!hit) return Promise.resolve();
    var token = ++state.loadToken;
    chooseAppearance(want, defaultAppearance);
    state.board = hit.board; state.rev = hit.rev; state.entry = hit;
    state.face = want.side === "B" && hit.rev.sides.B ? "B" : "F";
    state.pinned = null; state.hover = null; state.setOn = null; state.group = null;
    state.query = ""; ui.search.value = "";
    markCatalog();
    renderBar();
    dropDrawing();
    ui.loading.hidden = false;
    ui.loading.textContent = "Loading " + hit.board.label + " · " + hit.rev.short + "…";
    renderBoardSummary(true);
    var loader = hit.rev.loader === "el-pcb" ? loadElPcb : loadPcbx;
    return loader(hit.rev).then(function (data) {
      if (token !== state.loadToken) return;
      state.data = data;
      ui.loading.hidden = true;
      say(hit.board.label + ", " + hit.rev.short + " loaded. " + data.features.length + " features.");
      draw(want || {});
    }).catch(function (err) {
      if (token !== state.loadToken) return;
      ui.loading.hidden = false;
      clear(ui.loading);
      text("span", "", "This board's drawing could not be loaded. ", ui.loading);
      if (hit.rev.preview) {
        var a = el("a", { href: new URL(hit.rev.preview, state.manifestURL).href, text: "Open its still drawing" }, ui.loading);
        a.setAttribute("rel", "noopener");
      }
      if (window.console && console.warn) console.warn("[pcbx] " + err.message);
    });
  }

  function loadPcbx(rev) {
    var url = new URL(rev.data, state.manifestURL).href;
    return fetchJSON(url).then(function (d) {
      if (d.schema !== "pcbx/1") throw new Error(url + " is not pcbx/1");
      var fams = d.families || {};
      var feats = d.features.map(function (f) {
        var fam = fams[f.family] || {};
        f.id = f.id || f.ref;
        f.kind = f.kind || fam.kind || "electrical";
        if (!f.title) f.title = fam.title_t ? fill(fam.title_t, f) : (f.ref ? f.ref + " · " + (fam.label || "") : fam.label);
        if (!f.value && fam.value) f.value = fam.value;
        normalisePads(f);
        return f;
      });
      return finishData({
        schema: d.schema, label: d.label, view: d.frame.view, boardBox: d.frame.board, mirror: d.frame.mirror,
        outline: d.frame.outline || null,
        sides: d.sides, families: fams, features: feats, groups: d.groups || [], notes: d.notes || [],
        source: d.source, kicad: d.kicad,
        layers: d.layers.map(function (l) { return { id: l.id, label: l.label, plain: l.plain, kind: l.kind, side: l.side, url: new URL(l.file, url).href }; }),
        defaults: d.default_layers
      });
    });
  }

  /* The main board's Doc 9 data, read in place. */
  function loadElPcb(rev) {
    var base = new URL(rev.data, state.manifestURL).href;
    return Promise.all([fetchJSON(base + "board.json"), fetchJSON(base + "teaching.json")]).then(function (res) {
      var board = res[0], teach = res[1];
      var mech = {};
      (board.features || []).forEach(function (r) { if (/^H\d/.test(r)) mech[r] = true; });
      var fams = {};
      Object.keys(teach.families || {}).forEach(function (k) {
        fams[k] = { label: teach.families[k].label, kind: k === "mounting_hole" ? "mechanical" : "electrical" };
      });
      var feats = board.components.map(function (c) {
        var t = (teach.components || {})[c.ref] || {};
        var fam = fams[t.family] || {};
        var circuit = t.circuit && teach.circuits ? teach.circuits[t.circuit] : null;
        var f = {
          id: c.ref, ref: c.ref, title: c.ref + " · " + (t.name || c.value || ""), family: t.family || "part",
          kind: mech[c.ref] || t.family === "mounting_hole" ? "mechanical" : "electrical",
          side: c.side, through: !!c.through, bbox: c.bbox,
          pads: c.pads.filter(function (p) { return !p.paste; }).map(function (p) {
            return { n: p.n, net: p.net, xy: p.xy, size: p.size, rot: p.rot, shape: p.shape, r: p.r, bbox: p.bbox, attr: p.attr };
          }),
          value: c.value, mpn: c.mpn, mfr: c.mfr, pkg: c.pkg,
          what: c.pkg ? c.pkg.charAt(0).toUpperCase() + c.pkg.slice(1) + "." : "",
          how: t.how || "",
          here: t.here || "",
          circuit: typeof circuit === "string" ? circuit : (circuit && circuit.label) || "",
          sheet: c.sheet, sheet_title: c.sheet_title,
          open: t.open || [], related: t.related || [],
          sources: (t.sources || []).filter(function (s) { return /^https:\/\//.test(s.url || ""); }),
          doc9: "../09-understand-the-pcb/#part=" + encodeURIComponent(c.ref)
        };
        normalisePads(f);
        return f;
      });
      var mirror = 200;
      var m = /(\d+(?:\.\d+)?)\s*-\s*x/.exec((board.frame && board.frame.mirror) || "");
      if (m) mirror = parseFloat(m[1]);
      var fit = board.frame.fit;
      var lay = board.layers.map(function (l) {
        return { id: l.id, label: l.label, plain: l.plain, kind: l.kind, side: l.side, url: base + l.file };
      });
      return finishData({
        schema: "el-pcb/1", label: rev.label, view: [fit[0] - 2, fit[1] - 2, fit[2] + 4, fit[3] + 4],
        boardBox: board.frame.outline, mirror: mirror, outline: board.frame.silhouette_path,
        sides: rev.sides, families: fams, features: feats, groups: [], notes: rev.notes || [],
        source: { path: rev.source.path, sha256: rev.source.sha256 },
        layers: lay,
        defaults: { F: ["Edge_Cuts", "F_Cu", "F_Silkscreen"], B: ["Edge_Cuts", "B_Cu", "B_Silkscreen"] }
      });
    });
  }

  function normalisePads(f) {
    (f.pads || []).forEach(function (p) {
      if (p.rot === undefined) p.rot = 0;
      if (p.shape === undefined) p.shape = 1;
      if (p.attr === undefined) p.attr = 1;
      p.through = p.attr === 0 || p.attr === 3 || !!p.through;
    });
    if (!f.side) f.side = "F";
  }

  function finishData(d) {
    d.byId = {};
    d.features.forEach(function (f) {
      d.byId[f.id] = f;
      if (!f.bbox) f.bbox = boxOfShapes(f);
    });
    d.sets = {};
    d.features.forEach(function (f) { if (f.set) (d.sets[f.set] = d.sets[f.set] || []).push(f.id); });
    d.nets = {};
    d.features.forEach(function (f) { (f.pads || []).forEach(function (p) { if (p.net) (d.nets[p.net] = d.nets[p.net] || []).push(f.id); }); });
    d.sorted = d.features.slice().sort(byRef);
    d.kindsPresent = {};
    d.features.forEach(function (f) { d.kindsPresent[f.kind] = true; });
    return d;
  }

  function boxOfShapes(f) {
    var x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    function add(x, y, r) { x0 = Math.min(x0, x - r); y0 = Math.min(y0, y - r); x1 = Math.max(x1, x + r); y1 = Math.max(y1, y + r); }
    (f.shapes || []).forEach(function (s) {
      if (s.pts) s.pts.forEach(function (p) { add(p[0], p[1], (s.w || 0) / 2); });
      if (s.c) add(s.c[0], s.c[1], s.r + (s.w || 0) / 2);
    });
    (f.pads || []).forEach(function (p) { var r = Math.max(p.size[0], p.size[1]) / 2; add(p.xy[0], p.xy[1], r); });
    return isFinite(x0) ? [x0, y0, x1 - x0, y1 - y0] : [0, 0, 0, 0];
  }

  /* ----------------------------------------------------------------- draw */
  function dropDrawing() {
    state.data = null;
    pz = null;
    clearRender();
    clear(ui.canvas);
    ui.photoRoot = null;
    state.layers = {};
    state.layerChoices = {};
    hideTip();
    syncAppearance();
    clear(ui.list); clear(ui.layers); ui.count.textContent = "";
  }

  function draw(want) {
    var d = state.data;
    ui.svg = svg("svg", { class: "pcbx-svg", role: "img", "aria-label": state.board.label + ", " + state.rev.short + ": layout drawn from the native board file", preserveAspectRatio: "xMidYMid meet" }, ui.canvas);
    ui.world = svg("g", { class: "pcbx-world" }, ui.svg);
    if (d.outline) svg("path", { class: "pcbx-substrate", d: d.outline, "fill-rule": "evenodd" }, ui.world);
    ui.photoRoot = svg("g", { class: "pcbx-render", "aria-hidden": "true" }, ui.world);
    ui.layerRoot = svg("g", { class: "pcbx-layers" }, ui.world);
    ui.hl = svg("g", { class: "pcbx-hl" }, ui.world);
    ui.layerGroups = {};
    d.layers.forEach(function (l) {
      var g = svg("g", { class: "pcbx-layer", "data-layer": l.id, "data-kind": l.kind }, ui.layerRoot);
      g.style.display = "none";
      ui.layerGroups[l.id] = { meta: l, node: g, loaded: false, pending: null };
    });
    pz = new kit.PanZoom(ui.svg, d.view.slice(), { reduced: state.reduced, minW: Math.max(1, d.view[2] / 400) });
    pz.frameNode = ui.world;
    pz.onApply = function () { positionTip(); queueRender(); };
    buildLayerMenu();
    buildKindMenu();
    buildGroups();
    state.face = want.side === "B" && d.sides.B ? "B" : "F";
    setFace(state.face, true);
    renderList();
    applyWant(want);
  }

  function applyWant(want) {
    if (!state.data) return;
    if (want.side && want.side !== state.face) setFace(want.side, true);
    if (want.part) {
      var f = state.data.byId[want.part] || state.data.features.filter(function (x) { return x.ref === want.part; })[0];
      if (f) { pin(f, { quiet: true }); fitBox(f.bbox, 2); }
      else say("There is no part or feature called " + want.part + " on " + state.rev.short + ".");
    } else if (state.pinned) {
      pin(null, { quiet: true });
    }
  }

  function setFace(face, applyDefaults) {
    var d = state.data;
    if (!d || !d.sides[face]) return;
    var prev = state.face;
    state.face = face;
    if (prev !== face) clearRender();
    root.dataset.face = face;
    ui.world.setAttribute("transform", face === "B" ? "matrix(-1 0 0 1 " + d.mirror + " 0)" : "");
    if (pz && prev !== face && pz.view) {
      var v = pz.view;
      pz.set({ x: d.mirror - v.x - v.w, y: v.y, w: v.w, h: v.h });
    }
    if (applyDefaults) applyLayers();
    orderLayers();
    renderSides();
    if (state.hover && !visibleFeature(state.hover)) state.hover = null;
    drawHighlights();
    say("Showing the " + (face === "F" ? "front" : "back") + ": " + d.sides[face] + (face === "B" ? ", mirrored as seen from behind." : "."));
    syncAppearance();
    queueRender();
  }

  function layerRank(l) {
    var base = Z[l.kind] || 20;
    if (l.side && l.side !== state.face) base -= 30;   // the far face sits underneath
    if (!l.side && l.kind === "copper") base -= 15;    // inner copper
    return base;
  }
  function orderLayers() {
    var ids = Object.keys(ui.layerGroups);
    ids.sort(function (a, b) { return layerRank(ui.layerGroups[a].meta) - layerRank(ui.layerGroups[b].meta); });
    ids.forEach(function (id) {
      var g = ui.layerGroups[id];
      ui.layerRoot.appendChild(g.node);
      g.node.classList.toggle("is-far", !!(g.meta.side && g.meta.side !== state.face));
    });
  }

  function setLayer(id, on) {
    var g = ui.layerGroups[id];
    if (!g) return;
    state.layers[id] = on;
    g.node.style.display = on ? "" : "none";
    var box = ui.layers.querySelector('input[value="' + id + '"]');
    if (box) box.checked = on;
    if (on && !g.loaded && !g.pending) {
      g.pending = fetch(g.meta.url).then(function (r) {
        if (!r.ok) throw new Error(g.meta.url + " returned " + r.status);
        return r.text();
      }).then(function (txt) {
        var doc = new DOMParser().parseFromString(txt, "image/svg+xml");
        if (doc.querySelector("parsererror")) throw new Error(g.meta.url + " is not SVG");
        var src = doc.documentElement;
        while (src.firstChild) g.node.appendChild(document.importNode(src.firstChild, true)), src.removeChild(src.firstChild);
        g.loaded = true; g.pending = null;
      }).catch(function (err) {
        g.pending = null;
        var row = box && box.closest("label");
        if (row) row.classList.add("is-error");
        say("The " + g.meta.label + " layer could not be loaded.");
        if (window.console && console.warn) console.warn("[pcbx] " + err.message);
      });
    }
  }

  function buildLayerMenu() {
    clear(ui.layers);
    var d = state.data;
    var order = d.layers.slice().sort(function (a, b) {
      var sa = a.side === "F" ? 0 : a.side === "B" ? 2 : 1, sb = b.side === "F" ? 0 : b.side === "B" ? 2 : 1;
      return sa - sb || (Z[b.kind] || 0) - (Z[a.kind] || 0);
    });
    order.forEach(function (l) {
      var lab = el("label", { class: "pcbx-check pcbx-check--layer", "data-layer": l.id, title: l.plain || "" }, ui.layers);
      var input = el("input", { type: "checkbox", value: l.id }, lab);
      el("span", { class: "pcbx-swatch", "data-layer": l.id, "data-kind": l.kind, "aria-hidden": "true" }, lab);
      text("span", "", l.label, lab);
      input.addEventListener("change", function () {
        var key = state.face + root.dataset.view;
        var choice = state.layerChoices[key] || (state.layerChoices[key] = {});
        choice[l.id] = input.checked;
        setLayer(l.id, input.checked);
      });
    });
  }

  function defaultLayers() { return (state.data.defaults && state.data.defaults[state.face]) || []; }
  function applyLayers() {
    if (!state.data) return;
    var appearance = root.dataset.view;
    var defaults = appearance === "rendered" ? [] : defaultLayers();
    var overrides = state.layerChoices[state.face + appearance] || {};
    Object.keys(ui.layerGroups).forEach(function (id) {
      setLayer(id, id in overrides ? overrides[id] : defaults.indexOf(id) >= 0);
    });
  }

  function buildKindMenu() {
    var present = state.data.kindsPresent;
    ui.kinds.querySelectorAll("label").forEach(function (lab) {
      var k = lab.querySelector("input").value;
      lab.hidden = !present[k];
    });
  }

  function buildGroups() {
    clear(ui.groups);
    var gs = state.data.groups || [];
    ui.groups.hidden = !gs.length;
    if (!gs.length) return;
    text("span", "label label--meta pcbx-groups__label", "Zoom to", ui.groups);
    var all = el("button", { type: "button", class: "pcbx-chip", "aria-pressed": "true", text: "Whole board" }, ui.groups);
    all.addEventListener("click", function () { state.group = null; markGroups(); fit(); renderList(); });
    gs.forEach(function (g) {
      var b = el("button", { type: "button", class: "pcbx-chip", "data-group": g.id, "aria-pressed": "false", text: g.label }, ui.groups);
      b.addEventListener("click", function () {
        state.group = g.id; markGroups(); fitBox(g.bbox, 0.06); renderList();
        say("Zoomed to " + g.label + ". The parts list now shows " + g.label + " only.");
      });
    });
  }
  function markGroups() {
    ui.groups.querySelectorAll(".pcbx-chip").forEach(function (b) {
      b.setAttribute("aria-pressed", (b.dataset.group || null) === state.group ? "true" : "false");
    });
  }

  function fit() { if (pz) { pz.bounds = state.data.view.slice(); pz.fit(); } }
  function fitBox(box, margin) {
    if (!pz || !box) return;
    var d = state.data;
    var m = Math.max(box[2], box[3]) * (margin || 0.25) + 0.5;
    var x = box[0] - m, y = box[1] - m, w = box[2] + 2 * m, h = box[3] + 2 * m;
    if (state.face === "B") x = d.mirror - x - w;
    var rect = ui.svg.getBoundingClientRect();
    var aspect = rect.width && rect.height ? rect.width / rect.height : w / h;
    if (w / h < aspect) { var nw = h * aspect; x -= (nw - w) / 2; w = nw; } else { var nh = w / aspect; y -= (nh - h) / 2; h = nh; }
    pz.set({ x: x, y: y, w: w, h: h });
  }
  function ensureVisible(f) {
    if (!pz || !pz.view) return;
    var d = state.data, b = f.bbox, v = pz.view;
    var cx = b[0] + b[2] / 2, cy = b[1] + b[3] / 2;
    if (state.face === "B") cx = d.mirror - cx;
    var tooSmall = Math.max(b[2], b[3]) < v.w / 25;
    if (cx < v.x || cx > v.x + v.w || cy < v.y || cy > v.y + v.h || tooSmall) {
      var span = Math.max(b[2], b[3]);
      var want = Math.min(v.w, Math.max(span * 8, d.view[2] / 12));
      fitBox([b[0] + b[2] / 2 - want / 2, b[1] + b[3] / 2 - want / 2, want, want], 0);
    }
  }

  /* ------------------------------------------------------------- CAD render */
  function chooseAppearance(want, implicit) {
    if (want.view || implicit) state.preference = want.view || null;
    state.appearance = state.preference || implicit || "rendered";
  }

  function setAppearance(appearance) {
    state.preference = appearance;
    state.appearance = appearance;
    if (appearance === "drawing" || (ui.photo && ui.photo.failed)) clearRender();
    syncAppearance();
    replaceHash();
    queueRender();
    if (appearance === "drawing") say("Showing the CAD drawing.");
  }

  function renderEntry() {
    var renders = state.data && state.rev.render;
    return renders && renders[state.face === "F" ? "front" : "back"];
  }

  function syncAppearance() {
    var render = renderEntry();
    var requested = state.appearance === "rendered" && render && !(ui.photo && ui.photo.failed);
    var photo = requested && ui.photo && ui.photo.shown;
    var appearance = photo ? "rendered" : "drawing";
    var changed = root.dataset.view !== appearance;
    root.dataset.view = appearance;
    var renderedButton = ui.appearance.querySelector('[data-view="rendered"]');
    renderedButton.disabled = !render;
    renderedButton.setAttribute("aria-pressed", requested ? "true" : "false");
    ui.appearance.querySelector('[data-view="drawing"]').setAttribute("aria-pressed", requested ? "false" : "true");
    ui.renderCaption.hidden = !photo;
    ui.renderSource.hidden = !photo;
    if (photo && changed) renderProvenance(render.provenance);
    if (changed) applyLayers();
  }

  function renderProvenance(provenance) {
    var p = provenance || {};
    clear(ui.renderFacts);
    var material = (p.materials || []).map(String);
    var unknown = material.some(function (line) { return /mask colour not recorded/i.test(line); });
    ui.renderNote.textContent = unknown ? " · Mask colour not recorded" : "";
    receiptRow(ui.renderFacts, "Renderer", p.blender && "Blender " + String(p.blender).replace(/^Blender\s+/i, "") + " · Cycles");
    receiptRow(ui.renderFacts, "Samples", p.samples);
    receiptRow(ui.renderFacts, "Denoiser", typeof p.denoiser === "boolean" ? (p.denoiser ? "Enabled" : "Off") : p.denoiser);
    receiptRow(ui.renderFacts, "View transform", p.viewTransform);
    receiptRow(ui.renderFacts, "Materials", material.join(" · "));
    receiptRow(ui.renderFacts, "Part models", (p.models || []).join(" · "));
    receiptRow(ui.renderFacts, "Licences", (p.licenses || []).join(" · "));
    (p.sourceFiles || []).forEach(function (source) {
      receiptRow(ui.renderFacts, "Source file", source.file, true);
      receiptRow(ui.renderFacts, "SHA-256", source.sha256, true);
    });
  }

  function queueRender() {
    if (!pz || renderFrame !== null) return;
    renderFrame = requestAnimationFrame(function () {
      renderFrame = null;
      refreshRender();
    });
  }

  function clearRender() {
    ui.photo = null;
    if (ui.photoRoot) clear(ui.photoRoot);
    syncAppearance();
  }

  function detectImageFormat() {
    if (imageProbe) return;
    imageProbe = new Image();
    imageProbe.onload = function () { imageFormat = "avif"; queueRender(); };
    imageProbe.onerror = function () { imageFormat = "webp"; queueRender(); };
    imageProbe.src = AVIF_PROBE;
  }

  function refreshRender() {
    var render = renderEntry();
    if (!pz || state.appearance !== "rendered" || !render) return;
    if (!imageFormat) { detectImageFormat(); return; }
    var box = ui.svg.getBoundingClientRect();
    var view = pz.view;
    if (!box.width || !box.height || !view) return;
    var scale = Math.min(box.width / view.w, box.height / view.h);
    var desiredWidth = scale * render.box[2] * (window.devicePixelRatio || 1);
    var isPhone = window.matchMedia("(max-width: 759px)").matches;
    var tier = isPhone || desiredWidth <= render.fit.phone.width ? "phone" : "desktop";
    if (!ui.photo) {
      ui.photo = {
        baseRoot: svg("g", {}, ui.photoRoot), tileRoot: svg("g", {}, ui.photoRoot),
        clip: svg("clipPath", { id: "pcbx-render-clip" }, ui.photoRoot), tiles: new Map(),
        failedTiles: new Set(), shown: null, pending: null, failed: false
      };
    }
    var photo = ui.photo;
    if (photo.failed) return;
    var oldTier = photo.shown && photo.shown.dataset.tier;
    if (!photo.pending && (!oldTier || (oldTier === "phone" && tier === "desktop"))) loadFit(photo, render, tier);
    var fit = state.data.view;
    var fitScale = Math.min(box.width / fit[2], box.height / fit[3]);
    var wantTiles = render.zoom && photo.shown && scale > fitScale * 1.05 && desiredWidth > render.fit[tier].width;
    syncTiles(photo, render, wantTiles ? box : null);
  }

  function renderImage(parent, box, kind, tier, asset, loaded, failed) {
    var image = svg("image", {
      class: "pcbx-render__image", x: box[0], y: box[1], width: box[2], height: box[3],
      preserveAspectRatio: "none", "data-kind": kind, "data-tier": tier, "data-face": state.face,
      visibility: "hidden"
    }, parent);
    image.addEventListener("load", function () { loaded(image); }, { once: true });
    image.addEventListener("error", failed, { once: true });
    image.setAttribute("href", new URL(asset.path, state.manifestURL).href);
    return image;
  }

  function loadFit(photo, render, tier) {
    var asset = render.fit[tier][imageFormat];
    photo.pending = renderImage(photo.baseRoot, render.box, "fit", tier, asset, function (image) {
      if (ui.photo !== photo) return;
      if (photo.shown) photo.shown.remove();
      photo.pending = null;
      photo.shown = image;
      image.removeAttribute("visibility");
      syncAppearance();
      queueRender();
    }, function () {
      if (ui.photo !== photo) return;
      photo.failed = true;
      clear(ui.photoRoot);
      syncAppearance();
      say("The CAD render could not be loaded. Showing the drawing.");
    });
  }

  function intersectBoxes(a, b) {
    return a[0] < b[0] + b[2] && a[0] + a[2] > b[0] && a[1] < b[1] + b[3] && a[1] + a[3] > b[1];
  }

  function syncTiles(photo, render, screenBox) {
    if (!render.zoom) return;
    var visible = [];
    if (screenBox) {
      var a = pz.toWorld(screenBox.left, screenBox.top), b = pz.toWorld(screenBox.right, screenBox.bottom);
      if (a && b) {
        var worldBox = [Math.min(a.x, b.x), a.y, Math.abs(b.x - a.x), b.y - a.y];
        visible = render.zoom.tiles.filter(function (tile) { return intersectBoxes(tile.box, worldBox); });
      }
    }
    var inView = new Set(visible);
    var removed = false;
    photo.tiles.forEach(function (image, tile) {
      if (!inView.has(tile)) {
        image.remove();
        photo.tiles.delete(tile);
        removed = true;
      }
    });
    if (removed) clipBase(photo, render);
    visible.forEach(function (tile) {
      if (photo.tiles.has(tile) || photo.failedTiles.has(tile)) return;
      var image = renderImage(photo.tileRoot, tile.box, "tile", "zoom", tile[imageFormat], function (node) {
        if (ui.photo !== photo || photo.tiles.get(tile) !== node) return;
        node.removeAttribute("visibility");
        clipBase(photo, render);
      }, function () {
        if (ui.photo !== photo || photo.tiles.get(tile) !== image) return;
        photo.failedTiles.add(tile);
        photo.tiles.delete(tile);
        image.remove();
      });
      photo.tiles.set(tile, image);
    });
  }

  // Remove the fit image under loaded detail tiles so antialiased alpha is blended once.
  function clipBase(photo, render) {
    function path(box) { return "M" + box[0] + " " + box[1] + "h" + box[2] + "v" + box[3] + "h-" + box[2] + "Z"; }
    var cutouts = [];
    photo.tiles.forEach(function (image, tile) { if (!image.hasAttribute("visibility")) cutouts.push(path(tile.box)); });
    clear(photo.clip);
    if (cutouts.length) {
      svg("path", { d: path(render.box) + cutouts.join(""), "clip-rule": "evenodd" }, photo.clip);
      photo.baseRoot.setAttribute("clip-path", "url(#pcbx-render-clip)");
    } else photo.baseRoot.removeAttribute("clip-path");
  }

  /* -------------------------------------------------------------- hit test */
  function faceOK(f, pad) {
    if (pad && pad.through) return true;
    if (pad && pad.side) return pad.side === "FB" || pad.side === state.face;
    if (f.side === "FB") return true;
    if (!pad && f.through) return true;
    return f.side === state.face;
  }
  function visibleFeature(f) { return !!state.kinds[f.kind]; }
  function layerOn(id) {
    if (id === "*" || state.layers[id]) return true;
    var layer = ui.layerGroups[id];
    if (!layer || root.dataset.view !== "rendered") return false;
    var meta = layer.meta;
    // Geometry on a visible physical layer still answers with its overlay off.
    if (meta.side) return meta.side === state.face && (meta.kind === "copper" || meta.kind === "mask" || meta.kind === "silk" || meta.kind === "material");
    return defaultLayers().indexOf(id) >= 0 || meta.kind === "material" || meta.kind === "holes";
  }

  function inPad(p, x, y, slop) {
    var dx = x - p.xy[0], dy = y - p.xy[1];
    if (p.shape === 6 && p.bbox) {
      return x >= p.bbox[0] - slop && x <= p.bbox[0] + p.bbox[2] + slop && y >= p.bbox[1] - slop && y <= p.bbox[1] + p.bbox[3] + slop;
    }
    var a = (p.rot || 0) * Math.PI / 180, c = Math.cos(a), s = Math.sin(a);
    var lx = c * dx - s * dy, ly = s * dx + c * dy;
    if (p.shape === 0) return Math.hypot(lx, ly) <= p.size[0] / 2 + slop;
    return Math.abs(lx) <= p.size[0] / 2 + slop && Math.abs(ly) <= p.size[1] / 2 + slop;
  }
  function segDist(px, py, a, b) {
    var vx = b[0] - a[0], vy = b[1] - a[1], wx = px - a[0], wy = py - a[1];
    var l2 = vx * vx + vy * vy, t = l2 ? Math.max(0, Math.min(1, (wx * vx + wy * vy) / l2)) : 0;
    return Math.hypot(px - (a[0] + t * vx), py - (a[1] + t * vy));
  }
  function inPoly(pts, x, y) {
    var inside = false;
    for (var i = 0, j = pts.length - 1; i < pts.length; j = i++) {
      var xi = pts[i][0], yi = pts[i][1], xj = pts[j][0], yj = pts[j][1];
      if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside;
    }
    return inside;
  }

  /* Rank: pads first (smallest wins), then traces and rings, then areas. */
  function hitTest(x, y, slop) {
    var best = null;
    function offer(f, rank, size) {
      if (!best || rank < best.rank || (rank === best.rank && size < best.size)) best = { f: f, rank: rank, size: size };
    }
    state.data.features.forEach(function (f) {
      if (!visibleFeature(f)) return;
      var b = f.bbox, m = slop + 0.5;
      if (b && (x < b[0] - m || x > b[0] + b[2] + m || y < b[1] - m || y > b[1] + b[3] + m)) return;
      (f.pads || []).forEach(function (p) {
        if (!faceOK(f, p)) return;
        if (inPad(p, x, y, slop)) offer(f, 0, p.size[0] * p.size[1]);
      });
      (f.shapes || []).forEach(function (s) {
        if (!layerOn(s.l) || (s.l === "*" && f.side !== "FB" && !faceOK(f))) return;
        if (s.t === "line") {
          for (var i = 1; i < s.pts.length; i++) {
            if (segDist(x, y, s.pts[i - 1], s.pts[i]) <= s.w / 2 + slop) { offer(f, 1, s.w); return; }
          }
        } else if (s.t === "circle") {
          if (Math.hypot(x - s.c[0], y - s.c[1]) <= s.r + slop) offer(f, 1, s.r * s.r);
        } else if (s.t === "ring") {
          if (Math.abs(Math.hypot(x - s.c[0], y - s.c[1]) - s.r) <= s.w / 2 + slop) {
            offer(f, f.kind === "electrical" ? 2 : 3, 2 * Math.PI * s.r * s.w);
          }
        } else if (s.t === "poly") {
          if (inPoly(s.pts, x, y)) offer(f, 3, b ? b[2] * b[3] : 1e9);
        }
      });
    });
    if (best) return best.f;
    // Fall back to the smallest part body under the pointer on this face.
    var body = null;
    state.data.features.forEach(function (f) {
      if (!visibleFeature(f) || !f.pads || !f.pads.length || !faceOK(f)) return;
      var b = f.bbox;
      if (x >= b[0] && x <= b[0] + b[2] && y >= b[1] && y <= b[1] + b[3]) {
        if (!body || b[2] * b[3] < body.bbox[2] * body.bbox[3]) body = f;
      }
    });
    return body;
  }

  function worldAt(clientX, clientY) { return pz ? pz.toWorld(clientX, clientY) : null; }
  function pxToWorld(px) {
    if (!pz || !pz.view) return 0;
    var rect = ui.svg.getBoundingClientRect();
    var scale = Math.max(pz.view.w / rect.width, pz.view.h / rect.height);
    return px * scale;
  }

  /* ------------------------------------------------------------ pointer */
  function wireCanvas() {
    var c = ui.canvas;
    var pointers = {}, drag = null, pinch = null, moved = false;
    c.addEventListener("pointerdown", function (e) {
      if (!pz) return;
      c.setPointerCapture && c.setPointerCapture(e.pointerId);
      pointers[e.pointerId] = { x: e.clientX, y: e.clientY, type: e.pointerType };
      var ids = Object.keys(pointers);
      if (ids.length === 1) { drag = { x: e.clientX, y: e.clientY, sx: e.clientX, sy: e.clientY }; moved = false; }
      if (ids.length === 2) { pinch = pinchState(pointers); drag = null; moved = true; }
    });
    c.addEventListener("pointermove", function (e) {
      if (!pz) return;
      if (pointers[e.pointerId]) { pointers[e.pointerId].x = e.clientX; pointers[e.pointerId].y = e.clientY; }
      if (pinch && Object.keys(pointers).length === 2) {
        var now = pinchState(pointers);
        if (now.d > 0 && pinch.d > 0) pz.zoomAt(pinch.d / now.d, now.cx, now.cy);
        var w0 = worldAt(pinch.cx, pinch.cy), w1 = worldAt(now.cx, now.cy);
        if (w0 && w1) pz.panBy(state.face === "B" ? w1.x - w0.x : w0.x - w1.x, w0.y - w1.y);
        pinch = now;
        return;
      }
      if (drag) {
        var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
        if (!moved && Math.hypot(e.clientX - drag.sx, e.clientY - drag.sy) > 5) moved = true;
        if (moved) {
          pz.panBy(-pxToWorld(dx), -pxToWorld(dy));
          drag.x = e.clientX; drag.y = e.clientY;
          c.classList.add("is-panning");
          hideTip();
          return;
        }
      }
      if (e.pointerType === "mouse" || e.pointerType === "pen") {
        var w = worldAt(e.clientX, e.clientY);
        if (!w) return;
        var f = hitTest(w.x, w.y, pxToWorld(3));
        setHover(f, { x: e.clientX, y: e.clientY });
      }
    });
    function end(e) {
      var wasTap = drag && !moved && Object.keys(pointers).length === 1;
      delete pointers[e.pointerId];
      c.classList.remove("is-panning");
      if (Object.keys(pointers).length < 2) pinch = null;
      if (wasTap && e.type === "pointerup") {
        var w = worldAt(e.clientX, e.clientY);
        var slop = pxToWorld(e.pointerType === "touch" ? 14 : 3);
        var f = w ? hitTest(w.x, w.y, slop) : null;
        pin(f && state.pinned === f && e.pointerType !== "touch" ? null : f, { from: "pointer" });
      }
      if (!Object.keys(pointers).length) drag = null;
    }
    c.addEventListener("pointerup", end);
    c.addEventListener("pointercancel", end);
    c.addEventListener("pointerleave", function (e) {
      if (e.pointerType === "mouse") setHover(null);
    });
    c.addEventListener("wheel", function (e) {
      if (!pz) return;
      e.preventDefault();
      var factor = Math.exp((e.deltaMode === 1 ? e.deltaY * 16 : e.deltaY) / 500);
      pz.zoomAt(factor, e.clientX, e.clientY);
    }, { passive: false });
    c.addEventListener("dblclick", function (e) { if (pz) pz.zoomAt(0.5, e.clientX, e.clientY); });
    c.addEventListener("keydown", function (e) {
      if (!pz || e.altKey || e.ctrlKey || e.metaKey) return;
      var k = e.key, done = true;
      if (k === "ArrowLeft") pz.panFraction(-0.1, 0);
      else if (k === "ArrowRight") pz.panFraction(0.1, 0);
      else if (k === "ArrowUp") pz.panFraction(0, -0.1);
      else if (k === "ArrowDown") pz.panFraction(0, 0.1);
      else if (k === "+" || k === "=") pz.zoomBy(1 / 1.3);
      else if (k === "-" || k === "_") pz.zoomBy(1.3);
      else if (k === "0") fit();
      else if (k === "f" || k === "F") { if (state.data.sides.B && state.data.sides.F) { setFace(state.face === "F" ? "B" : "F", true); replaceHash(); } }
      else if (k === "Escape") { if (state.pinned) pin(null); else done = false; }
      else done = false;
      if (done) e.preventDefault();
    });
  }
  function pinchState(pointers) {
    var p = Object.keys(pointers).map(function (k) { return pointers[k]; });
    return { d: Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y), cx: (p[0].x + p[1].x) / 2, cy: (p[0].y + p[1].y) / 2 };
  }

  /* ---------------------------------------------------------- highlights */
  function padNode(p, parent, cls) {
    if (p.shape === 6 && p.bbox) {
      return svg("rect", { class: cls, x: p.bbox[0], y: p.bbox[1], width: p.bbox[2], height: p.bbox[3] }, parent);
    }
    if (p.shape === 0) return svg("circle", { class: cls, cx: p.xy[0], cy: p.xy[1], r: p.size[0] / 2 }, parent);
    var w = p.size[0], h = p.size[1];
    var r = p.shape === 2 ? Math.min(w, h) / 2 : p.shape === 4 ? (p.r !== undefined ? p.r : Math.min(w, h) * 0.25) : 0;
    return svg("rect", {
      class: cls, x: -w / 2, y: -h / 2, width: w, height: h, rx: r, ry: r,
      transform: "translate(" + p.xy[0] + " " + p.xy[1] + ") rotate(" + (-(p.rot || 0)) + ")"
    }, parent);
  }
  function shapeNode(s, parent, cls) {
    if (s.t === "line") return svg("polyline", { class: cls + " is-line", points: s.pts.map(function (p) { return p.join(","); }).join(" "), "stroke-width": s.w }, parent);
    if (s.t === "poly") return svg("polygon", { class: cls + " is-area", points: s.pts.map(function (p) { return p.join(","); }).join(" ") }, parent);
    if (s.t === "circle") return svg("circle", { class: cls, cx: s.c[0], cy: s.c[1], r: s.r }, parent);
    if (s.t === "ring") {
      function ringCircle(r) {
        if (r <= 0) return "";
        return "M" + (s.c[0] - r) + " " + s.c[1] + "a" + r + " " + r + " 0 1 0 " + (r * 2) + " 0a" + r + " " + r + " 0 1 0 " + (-r * 2) + " 0Z";
      }
      return svg("path", { class: cls + " is-annulus", d: ringCircle(s.r + s.w / 2) + ringCircle(s.r - s.w / 2), "fill-rule": "evenodd" }, parent);
    }
    return null;
  }
  function drawFeature(f, kind, parent) {
    var g = svg("g", { class: "pcbx-mark is-" + kind, "data-id": f.id }, parent);
    (f.shapes || []).forEach(function (s) { shapeNode(s, g, "pcbx-mark__shape"); });
    (f.pads || []).forEach(function (p) { padNode(p, g, "pcbx-mark__pad" + (faceOK(f, p) ? "" : " is-far")); });
    if (f.pads && f.pads.length && kind !== "set") {
      var b = f.bbox, m = Math.max(0.3, Math.min(b[2], b[3]) * 0.15);
      svg("rect", { class: "pcbx-mark__box", x: b[0] - m, y: b[1] - m, width: b[2] + 2 * m, height: b[3] + 2 * m }, g);
    }
    return g;
  }
  function drawHighlights() {
    if (!ui.hl) return;
    clear(ui.hl);
    var d = state.data;
    if (!d) return;
    if (state.setOn && d.sets[state.setOn]) {
      d.sets[state.setOn].forEach(function (id) { var f = d.byId[id]; if (f !== state.pinned) drawFeature(f, "set", ui.hl); });
    }
    if (state.netOn && d.nets[state.netOn]) {
      d.nets[state.netOn].forEach(function (id) {
        var f = d.byId[id];
        var pads = f.pads.filter(function (p) { return p.net === state.netOn; });
        var g = svg("g", { class: "pcbx-mark is-set" }, ui.hl);
        pads.forEach(function (p) { padNode(p, g, "pcbx-mark__pad"); });
      });
    }
    if (state.pinned) drawFeature(state.pinned, "pinned", ui.hl);
    if (state.hover && state.hover !== state.pinned) drawFeature(state.hover, "hover", ui.hl);
  }

  /* ------------------------------------------------------- hover and pin */
  function setHover(f, point) {
    if (f === state.hover) { if (f && point) placeTip(point); return; }
    state.hover = f;
    drawHighlights();
    if (f) {
      showTip(f, point);
      renderDetail(f, "preview");
    } else {
      hideTip();
      renderDetail(state.pinned, state.pinned ? "pinned" : null);
    }
    markListHover();
  }
  function pin(f, opts) {
    opts = opts || {};
    state.pinned = f || null;
    state.setOn = null; state.netOn = null;
    state.hover = null;
    hideTip();
    drawHighlights();
    renderDetail(state.pinned, state.pinned ? "pinned" : null);
    markListPinned();
    if (f && opts.locate) ensureVisible(f);
    if (!opts.quiet) replaceHash();
    if (f && !opts.quiet) say("Pinned " + f.title + ".");
  }

  function showTip(f, point) {
    clear(ui.tip);
    text("strong", "", f.title, ui.tip);
    var fam = state.data.families[f.family] || {};
    var line = fam.label || KIND_WORD[f.kind];
    if (line) text("span", "pcbx-tip__meta", line, ui.tip);
    ui.tip.hidden = false;
    placeTip(point);
  }
  function hideTip() { ui.tip.hidden = true; ui.tipPoint = null; }
  function placeTip(point) {
    if (!point) return;
    ui.tipPoint = point;
    var host = ui.canvas.getBoundingClientRect();
    var x = point.x - host.left + 16, y = point.y - host.top + 16;
    var w = ui.tip.offsetWidth, h = ui.tip.offsetHeight;
    if (x + w > host.width - 8) x = point.x - host.left - w - 16;
    if (y + h > host.height - 8) y = point.y - host.top - h - 16;
    ui.tip.style.left = Math.max(8, x) + "px";
    ui.tip.style.top = Math.max(8, y) + "px";
  }
  function positionTip() { if (!ui.tip.hidden && ui.tipPoint) placeTip(ui.tipPoint); }

  /* ------------------------------------------------------------ inspector */
  function section(parent, label) {
    var s = el("div", { class: "pcbx-sec" }, parent);
    text("h3", "pcbx-sec__label", label, s);
    return s;
  }
  function para(parent, value, cls) { if (value) text("p", cls || "pcbx-p", value, parent); }

  function renderDetail(f, mode) {
    if (!state.entry) return;
    if (!f) return renderBoardSummary(false);
    var d = state.data, fam = d.families[f.family] || {};
    var box = ui.detail;
    clear(box);
    box.dataset.mode = mode;
    var eyebrow = el("div", { class: "pcbx-eyebrow" }, box);
    el("span", { class: "pcbx-dot", "aria-hidden": "true" }, eyebrow);
    text("span", "", (mode === "pinned" ? "Pinned" : "Preview") + " · " + KIND_WORD[f.kind] + (f.ref ? " · " + f.ref : ""), eyebrow);
    text("h2", "pcbx-title", f.title, box);
    var what = [fam.what, f.what].filter(Boolean).join(" ");
    if (!what && fam.label) what = fam.label + ".";
    var s1 = section(box, "What it is");
    para(s1, what);
    var here = f.here || (fam.here_t ? fill(fam.here_t, f) : "") || fam.here;
    if (here) { var s2 = section(box, "What it does here"); para(s2, here); }
    if (mode !== "pinned") {
      text("p", "pcbx-hintline", "Click or tap to pin these details.", box);
      return;
    }
    if (f.how) { var sh = section(box, "How it works"); para(sh, f.how); }
    var facts = el("dl", { class: "pcbx-facts" }, box);
    function fact(k, v) { if (v === undefined || v === null || v === "") return null; text("dt", "", k, facts); var dd = el("dd", {}, facts); if (typeof v === "string") dd.textContent = v; else dd.appendChild(v); return dd; }
    if (f.ref) fact("Reference", f.ref);
    if (f.value && f.value !== f.mpn) fact("Value", f.value);
    if (f.mpn) fact("Part number", (f.mfr ? f.mfr + " " : "") + f.mpn);
    if (f.pkg) fact("Package", f.pkg);
    if (f.fp) fact("Footprint", f.fp);
    if (f.circuit) fact("Circuit", f.circuit);
    fact("Face", f.side === "FB" ? "Both faces" : (f.through ? "Through the board" : (d.sides[f.side] || f.side)));
    (f.facts || []).forEach(function (kv) { fact(kv[0], kv[1]); });
    if (f.pads && f.pads.length) {
      var list = el("ul", { class: "pcbx-pads" });
      // One row per pad number and net: a plated slot and its two anchors share both.
      var rows = [], seen = {};
      f.pads.forEach(function (p) {
        var k = p.n + "\u0000" + p.net;
        if (seen[k]) { seen[k].count++; return; }
        seen[k] = { p: p, count: 1 };
        rows.push(seen[k]);
      });
      var shown = rows.slice(0, 40).map(function (r) { r.p._count = r.count; return r.p; });
      shown.forEach(function (p) {
        var li = el("li", {}, list);
        text("span", "pcbx-pads__n", (p.n || "·") + (p._count > 1 ? " ×" + p._count : ""), li);
        if (p.net && !/^unconnected/.test(p.net)) {
          var nb = el("button", { type: "button", class: "pcbx-link pcbx-net", text: p.net, title: "Show every pad on " + p.net }, li);
          nb.addEventListener("click", function () { state.netOn = state.netOn === p.net ? null : p.net; state.setOn = null; drawHighlights(); say(state.netOn ? "Showing every pad on " + p.net + "." : "Net highlight cleared."); });
        } else text("span", "pcbx-pads__none", "no net", li);
      });
      if (rows.length > shown.length) text("li", "pcbx-pads__more", "… and " + (rows.length - shown.length) + " more", list);
      fact("Pads · nets", list);
    }
    if (f.net) {
      var count = (d.nets[f.net] || []).length;
      var nb2 = el("button", { type: "button", class: "pcbx-link", text: "Show the " + count + " parts on " + f.net });
      nb2.addEventListener("click", function () { state.netOn = state.netOn === f.net ? null : f.net; drawHighlights(); });
      fact("Net", nb2);
    }
    if (f.set && d.sets[f.set] && d.sets[f.set].length > 1) {
      var sb = el("button", { type: "button", class: "pcbx-link", text: "Show all " + d.sets[f.set].length + " parts of " + f.set });
      sb.addEventListener("click", function () { state.setOn = state.setOn === f.set ? null : f.set; state.netOn = null; drawHighlights(); say(state.setOn ? "Showing string " + f.set + "." : "String highlight cleared."); });
      fact("String", sb);
    }
    var rel = (f.related || []).filter(function (r) { return d.byId[r]; });
    if (rel.length) {
      var wrap = el("span", { class: "pcbx-refs" });
      rel.slice(0, 16).forEach(function (r) { refButton(r, wrap); });
      fact("Works with", wrap);
    }
    var links = crossLinks(f);
    if (links.length) {
      var lw = el("span", { class: "pcbx-refs" });
      links.forEach(function (lk) {
        if (!lk.to) { text("span", "", lk.label, lw); return; }
        var b = el("button", { type: "button", class: "pcbx-link", text: lk.label + " →" }, lw);
        b.addEventListener("click", function () { goTo(lk.to[0], lk.toRev, lk.to[1]); });
      });
      fact("Connects to", lw);
    }
    if (f.open && f.open.length) {
      var s3 = section(box, "Still open");
      var ul = el("ul", { class: "pcbx-ul" }, s3);
      f.open.slice(0, 4).forEach(function (o) { text("li", "", o, ul); });
    }
    var actions = el("div", { class: "pcbx-actions" }, box);
    var loc = el("button", { type: "button", class: "pcbx-btn", text: "Locate" }, actions);
    loc.addEventListener("click", function () { fitBox(f.bbox, 1.5); });
    if (f.doc9) el("a", { class: "pcbx-btn", href: f.doc9, text: "Open in Doc 9" }, actions);
    (f.sources || []).slice(0, 1).forEach(function (s) { el("a", { class: "pcbx-btn", href: s.url, rel: "noopener", text: "Datasheet" }, actions); });
    var clr = el("button", { type: "button", class: "pcbx-btn pcbx-btn--quiet", text: "Clear" }, actions);
    clr.addEventListener("click", function () { pin(null); ui.canvas.focus(); });
  }

  function refButton(ref, parent) {
    var b = el("button", { type: "button", class: "pcbx-link pcbx-ref", text: ref }, parent);
    b.addEventListener("click", function () { var f = state.data.byId[ref]; if (f) pin(f, { locate: true }); });
    b.addEventListener("mouseenter", function () { var f = state.data.byId[ref]; if (f) { state.hover = f; drawHighlights(); } });
    b.addEventListener("mouseleave", function () { state.hover = null; drawHighlights(); });
    return b;
  }

  function crossLinks(f) {
    return (state.manifest.links || []).filter(function (l) {
      return l.from[0] === state.board.id && (l.from[1] === f.ref || l.from[1] === f.id) && (!l.fromRev || l.fromRev === state.rev.id);
    });
  }
  function goTo(boardId, revId, part) {
    var hit = locateEntry(boardId, revId);
    if (!hit) return;
    var cur = hit.board.revisions.filter(function (r) { return !r.archive; })[0] || hit.rev;
    selectBoard(boardId, revId || cur.id, { part: part }).then(function () { pushHash(); });
  }

  function receiptRow(list, label, value, mono) {
    if (value === undefined || value === null || value === "") return;
    text("dt", "", label, list);
    text("dd", mono ? "pcbx-mono" : "", String(value), list);
  }

  function renderBoardSummary(loading) {
    var e = state.entry, b = e.board, r = e.rev;
    var box = ui.detail;
    clear(box);
    box.dataset.mode = "board";
    var eyebrow = el("div", { class: "pcbx-eyebrow" }, box);
    text("span", "", e.family.label + (r.archive ? " · archive" : ""), eyebrow);
    text("h2", "pcbx-title", b.label, box);
    var st = el("p", { class: "pcbx-revline" }, box);
    text("span", "pcbx-revline__rev", r.label, st);
    var chip = text("span", "pcbx-status", r.status.label, st);
    chip.dataset.status = r.status.code;
    para(box, b.purpose, "pcbx-p pcbx-lead");
    var s1 = section(box, "Status");
    para(s1, r.status.detail);
    if (r.concept) para(s1, r.concept, "pcbx-p pcbx-note");
    if (r.changed) { var s2 = section(box, r.archive ? "What this revision changed" : "This revision"); para(s2, r.changed); }
    var connects = r.connects || b.connects || [];
    if (connects.length) {
      var s3 = section(box, "How it connects");
      var ul = el("ul", { class: "pcbx-ul" }, s3);
      connects.forEach(function (c) {
        var li = el("li", {}, ul);
        text("span", "", c.label, li);
        var targets = (c.to || []).map(function (id) { return locateEntry(id, c.toRev); }).filter(Boolean);
        if (targets.length) {
          var go = el("span", { class: "pcbx-refs pcbx-refs--to" }, li);
          targets.forEach(function (target) {
            var a = el("button", { type: "button", class: "pcbx-link", text: target.board.label }, go);
            a.addEventListener("click", function () { goTo(target.board.id, c.toRev); });
          });
        }
      });
    }
    if (r.open && r.open.length) {
      var open = section(box, "Still open");
      var ol = el("ul", { class: "pcbx-ul" }, open);
      r.open.forEach(function (item) { text("li", "", item, ol); });
    }
    if (!loading && state.data) {
      var d = state.data;
      var hint = section(box, "Explore");
      para(hint, "Hover over the board to preview a part, or click to pin it. " +
        (d.groups && d.groups.length ? "Use the zone buttons above the board to zoom in. " : "") +
        "Every part and feature is also in the list below.");
      if (d.notes && d.notes.length) {
        var s4 = section(box, "Notes");
        var nl = el("ul", { class: "pcbx-ul" }, s4);
        d.notes.forEach(function (n) { text("li", "", n, nl); });
      }
    }
    var s5 = section(box, "Source receipt");
    var dl = el("dl", { class: "pcbx-facts pcbx-facts--receipt" }, s5);
    receiptRow(dl, "Native board", r.source.path, true);
    receiptRow(dl, "SHA-256", r.source.sha256, true);
    receiptRow(dl, "Pinned bundle", r.source.bundle, true);
    receiptRow(dl, "Format", r.source.format);
    (r.source.files || []).forEach(function (source) {
      receiptRow(dl, "Source file", source.file, true);
      receiptRow(dl, "SHA-256", source.sha256, true);
    });
    if (r.size_mm) receiptRow(dl, "Size", r.size_mm[0] + " × " + r.size_mm[1] + " mm");
    if (state.data && state.data.kicad) receiptRow(dl, "Copper layers", state.data.kicad.copper_layers);
    (r.status.evidence || []).forEach(function (ev, i) { receiptRow(dl, i ? "" : "Status from", ev); });
    if (b.chapters && b.chapters.length) {
      var s6 = el("p", { class: "pcbx-actions" }, box);
      b.chapters.forEach(function (c) { el("a", { class: "pcbx-btn", href: c.href, text: c.label }, s6); });
    }
    if (r.preview) {
      var s7 = el("p", { class: "pcbx-p pcbx-small" }, box);
      el("a", { href: new URL(r.preview, state.manifestURL).href, text: "Still drawing of this revision (SVG)" }, s7);
    }
  }

  /* ----------------------------------------------------------------- list */
  function matches(f, terms) {
    if (!terms.length) return true;
    var fam = state.data.families[f.family] || {};
    var hay = [f.ref, f.id, f.title, f.value, f.mpn, fam.label, f.set, f.net, f.circuit]
      .concat((f.pads || []).map(function (p) { return p.net; })).join(" ").toLowerCase();
    return terms.every(function (t) { return hay.indexOf(t) >= 0; });
  }
  function renderList() {
    if (!state.data) return;
    clear(ui.list);
    var terms = state.query.toLowerCase().split(/\s+/).filter(Boolean);
    var all = state.data.sorted.filter(function (f) {
      return visibleFeature(f) && (!state.group || f.group === state.group) && matches(f, terms);
    });
    var shown = all.slice(0, LIST_LIMIT);
    shown.forEach(function (f) {
      var li = el("li", {}, ui.list);
      var b = el("button", { type: "button", class: "pcbx-item", "data-id": f.id }, li);
      text("span", "pcbx-item__ref", f.ref || KIND_WORD[f.kind].slice(0, 4), b);
      text("span", "pcbx-item__title", f.ref && f.title.indexOf(f.ref + " · ") === 0 ? f.title.slice(f.ref.length + 3) : f.title, b);
      b.addEventListener("click", function () { pin(f, { locate: true }); });
      b.addEventListener("mouseenter", function () { state.hover = f; drawHighlights(); });
      b.addEventListener("mouseleave", function () { state.hover = null; drawHighlights(); });
      b.addEventListener("focus", function () { state.hover = f; drawHighlights(); });
      b.addEventListener("blur", function () { state.hover = null; drawHighlights(); });
    });
    var total = all.length;
    ui.count.textContent = total > shown.length
      ? "Showing " + shown.length + " of " + total.toLocaleString("en") + " · type to narrow"
      : total.toLocaleString("en") + (total === 1 ? " match" : " parts and features");
    markListPinned();
  }
  function markListPinned() {
    ui.list.querySelectorAll(".pcbx-item").forEach(function (b) {
      var on = state.pinned && b.dataset.id === state.pinned.id;
      if (on) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current");
    });
  }
  function markListHover() {}

  /* ------------------------------------------------------------- top bar */
  function renderBar() {
    q("board-title").textContent = state.board.label;
    clear(ui.rev);
    var groups = { cur: null, arc: null };
    state.board.revisions.forEach(function (r) {
      var parent = ui.rev;
      if (state.board.revisions.length > 1) {
        var key = r.archive ? "arc" : "cur";
        if (!groups[key]) groups[key] = el("optgroup", { label: r.archive ? "Archive" : "Current and proposed" }, ui.rev);
        parent = groups[key];
      }
      var o = el("option", { value: r.id, text: r.short + " · " + r.status.label }, parent);
      if (r.id === state.rev.id) o.selected = true;
    });
    ui.rev.disabled = state.board.revisions.length < 2;
    var st = q("status");
    st.textContent = state.rev.status.label;
    st.dataset.status = state.rev.status.code;
    st.hidden = state.board.revisions.length > 1;   // the revision menu already says it
  }
  function renderSides() {
    clear(ui.sides);
    var d = state.data;
    ["F", "B"].forEach(function (s) {
      if (!d.sides[s]) return;
      var b = el("button", { type: "button", class: "pcbx-seg__btn", "aria-pressed": s === state.face ? "true" : "false", title: d.sides[s] }, ui.sides);
      text("span", "", s === "F" ? "Front" : "Back", b);
      b.addEventListener("click", function () { if (state.face !== s) { setFace(s, true); replaceHash(); } });
    });
  }

  /* --------------------------------------------------------------- hash */
  function readHash() {
    var out = {};
    location.hash.replace(/^#/, "").split("&").forEach(function (kv) {
      var i = kv.indexOf("=");
      if (i > 0) out[decodeURIComponent(kv.slice(0, i))] = decodeURIComponent(kv.slice(i + 1));
    });
    if (out.side) out.side = /^b/i.test(out.side) ? "B" : "F";
    if (out.view !== "rendered" && out.view !== "drawing") delete out.view;
    return out;
  }
  function hashNow() {
    if (!state.board) return "";
    var parts = ["board=" + encodeURIComponent(state.board.id), "rev=" + encodeURIComponent(state.rev.id)];
    if (state.face === "B") parts.push("side=back");
    if (state.pinned) parts.push("part=" + encodeURIComponent(state.pinned.id));
    if (state.appearance === "drawing" || state.preference === "rendered") parts.push("view=" + state.appearance);
    return "#" + parts.join("&");
  }
  function replaceHash() { var h = hashNow(); if (h !== location.hash) history.replaceState(null, "", h); }
  function pushHash() { var h = hashNow(); if (h !== location.hash) history.pushState(null, "", h); }

  function say(msg) { if (ui.live) ui.live.textContent = msg; }

  window.elPcbExplorer = {
    state: function () {
      return {
        board: state.board && state.board.id, rev: state.rev && state.rev.id, face: state.face,
        pinned: state.pinned && state.pinned.id, hover: state.hover && state.hover.id,
        view: pz && pz.view, layers: Object.keys(state.layers).filter(function (k) { return state.layers[k]; }).sort(),
        appearance: root.dataset.view, requestedAppearance: state.appearance,
        features: state.data ? state.data.features.length : 0, mirror: state.data && state.data.mirror,
        loaded: !!state.data
      };
    },
    toScreen: function (x, y) { return pz ? pz.toScreen(x, y) : null; },
    toWorld: function (x, y) { return pz ? pz.toWorld(x, y) : null; },
    hitTest: function (x, y, slop) { var f = state.data && hitTest(x, y, slop || 0); return f ? f.id : null; },
    feature: function (id) { var f = state.data && state.data.byId[id]; return f ? JSON.parse(JSON.stringify(f)) : null; },
    select: function (boardId, revId, want) { return selectBoard(boardId, revId, want || {}); },
    pin: function (id) { var f = state.data && state.data.byId[id]; pin(f || null, { locate: true }); return !!f; },
    setFace: function (s) { setFace(s, true); replaceHash(); },
    fit: function (box) { if (box) fitBox(box, 0.1); else fit(); },
    detailMode: function () { return ui.detail ? ui.detail.dataset.mode : null; },
    layerLoaded: function (id) { var g = ui.layerGroups && ui.layerGroups[id]; return !!(g && g.loaded); }
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
