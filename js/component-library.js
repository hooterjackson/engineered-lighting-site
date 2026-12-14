/* Component library demos.
 *
 * Fills the demo mounts of the component library pages
 * (<div class="cl-demo" data-demo="NAME">) with working examples, drawn in
 * the den app's own look (component-library-demos.css). Written against no
 * library and with no network: every write goes to a mock in this file that
 * answers after about 600 ms, or never answers when "Fail next send" is
 * pressed, so the fault arrives after 4 s exactly as it does in the app.
 * On a page without a mount it does nothing.
 *
 * Demos: slider, switch, segmented, button, choices, text-field, receipt
 * (the status line), pulse (a stills player) and markers (a sensor mark).
 *
 * The pulse player takes its stills from the mount's data attributes:
 *   data-frames  image paths, comma-separated, relative to the page
 *   data-times   when each frame shows, in ms from the start of the pulse,
 *                comma-separated, one per frame (default: 120 ms apart)
 *   data-end     when one pulse ends, in ms (default: the last time + 400)
 *   data-still   the one image shown under reduced motion
 *                (default: the middle frame)
 *   data-name    the sensor's name, shown above "Illustrative pulse"
 *   data-alt     what the stills show: the player's description, for
 *                assistive technology (each still has a short alt of its own)
 * Until a mount has data-frames it keeps its fallback sentence.
 * The markers demo draws an authored room; data-still swaps in an image.
 */
(function () {
  "use strict";

  var mounts = Array.prototype.slice.call(document.querySelectorAll(".cl-demo[data-demo]"));
  if (!mounts.length) return;

  // ------------------------------------------------------------ tokens

  var T = {
    quick: 120, base: 200, control: 279, confirm: 368,
    busy: 200, holdBusy: 500, receipt: 8000, note: 4000, fail: 4000,
    dwell: 200, arm: 420
  };
  var ANSWER = 600;   // the mock's round trip
  var SVGNS = "http://www.w3.org/2000/svg";
  var ICON = {
    check: [["M3 8.5 6.5 12 13 4.5"]],
    alert: [["M2 8a6 6 0 1 0 12 0a6 6 0 1 0-12 0"], ["M8 4.75v3.75M8 11.25v.01"]],
    offline: [["M2 8a6 6 0 1 0 12 0a6 6 0 1 0-12 0"], ["M3.75 3.75l8.5 8.5"]],
    busy: [["M2 8a6 6 0 1 0 12 0a6 6 0 1 0-12 0", "0.30"], ["M8 2a6 6 0 0 1 6 6"]],
    close: [["M4 4 12 12M12 4 4 12"]],
    chevron: [["M6 3.5 10.5 8 6 12.5"]],
    mic: [["M6 4a2 2 0 0 1 4 0v3.5a2 2 0 0 1-4 0z"], ["M3.75 7.75a4.25 4.25 0 0 0 8.5 0M8 12v2"]],
    send: [["M8 13V3.5M4 7.5 8 3.5l4 4"]]
  };

  var rootStyle = getComputedStyle(document.documentElement);
  function token(name, fallback) {
    var v = rootStyle.getPropertyValue(name).trim();
    return v && (!window.CSS || !CSS.supports || CSS.supports("transition-timing-function", v)) ? v : fallback;
  }
  var SPRING = token("--den-motion-spring-control-easing", "cubic-bezier(0.2, 0.8, 0.2, 1)");

  var mqReduce = matchMedia("(prefers-reduced-motion: reduce)");
  var mqPhone = matchMedia("(max-width: 759px)");
  var mqTouchOnly = matchMedia("(hover: none) and (pointer: coarse)");
  function reduced() { return mqReduce.matches; }
  function phone() { return mqPhone.matches; }
  function listen(mq, fn) { if (mq.addEventListener) mq.addEventListener("change", fn); else if (mq.addListener) mq.addListener(fn); }

  // ------------------------------------------------------------ helpers

  var uidN = 0;
  function uid(p) { uidN += 1; return "dl-" + p + "-" + uidN; }
  function now() { return performance.now(); }
  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function two(n) { return (n < 10 ? "0" : "") + n; }
  function hhmm() { var d = new Date(); return two(d.getHours()) + ":" + two(d.getMinutes()); }

  function h(tag, attrs, kids) {
    var n = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (k) {
        var v = attrs[k];
        if (v === null || v === undefined || v === false) return;
        if (k === "class") n.className = v;
        else if (k === "text") n.textContent = v;
        else if (k.slice(0, 2) === "on" && typeof v === "function") n.addEventListener(k.slice(2), v);
        else n.setAttribute(k, v === true ? "" : String(v));
      });
    }
    (kids || []).forEach(function (c) {
      if (c === null || c === undefined) return;
      n.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
    });
    return n;
  }
  function svg(tag, attrs) {
    var n = document.createElementNS(SVGNS, tag);
    Object.keys(attrs || {}).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    return n;
  }
  function icon(name, small, extra) {
    var s = svg("svg", { viewBox: "0 0 16 16", "aria-hidden": "true", focusable: "false",
      "class": "dl-icon" + (small ? " dl-icon--12" : "") + (extra ? " " + extra : "") });
    ICON[name].forEach(function (p) {
      var a = { d: p[0] };
      if (p[1]) a["stroke-opacity"] = p[1];
      s.appendChild(svg("path", a));
    });
    if (name === "busy") s.setAttribute("class", s.getAttribute("class") + " dl-busy");
    return s;
  }
  function isTextField(t) { return t && (t.tagName === "TEXTAREA" || (t.tagName === "INPUT" && t.type !== "range") || t.isContentEditable); }

  // One visually hidden polite region (and one assertive) per demo. Each
  // outcome empties both and fills one 60 ms later, so a repeat is read again.
  function Announcer(stage) {
    this.polite = h("div", { "class": "dl-vh", "aria-live": "polite", "aria-atomic": "true", "data-announcer": "polite" });
    this.urgent = h("div", { "class": "dl-vh", "aria-live": "assertive", "aria-atomic": "true", "data-announcer": "assertive" });
    stage.appendChild(this.polite);
    stage.appendChild(this.urgent);
    this.n = 0;
  }
  Announcer.prototype.say = function (text, urgent) {
    var me = this, n = ++this.n, region = urgent ? this.urgent : this.polite;
    this.polite.textContent = "";
    this.urgent.textContent = "";
    setTimeout(function () { if (n === me.n) region.textContent = text; }, 60);
  };

  // The mock. No request leaves the page: it is a timer.
  function mock(answerIn, done) {
    var t = setTimeout(function () { done(answerIn !== null); }, answerIn === null ? T.fail : answerIn);
    return function cancel() { clearTimeout(t); };
  }

  // The busy glyph: it waits delay.busy, and once shown stays hold.busy.
  function Busy(show, hide) { this.show = show; this.hide = hide; this.t = 0; this.on = false; this.at = 0; }
  Busy.prototype.start = function () {
    var me = this;
    this.stop();
    this.t = setTimeout(function () { me.on = true; me.at = now(); me.show(); }, T.busy);
  };
  Busy.prototype.end = function (then, noHold) {
    var me = this;
    clearTimeout(this.t);
    if (!this.on) { if (then) then(); return; }
    var wait = noHold ? 0 : Math.max(0, this.at + T.holdBusy - now());
    this.t = setTimeout(function () { me.on = false; me.hide(); if (then) then(); }, wait);
  };
  Busy.prototype.stop = function () { clearTimeout(this.t); if (this.on) { this.on = false; this.hide(); } };

  // A hold that counts time left: it stops while held (pointer on the line,
  // focus in it, the tab hidden). "fresh" restarts the full time on release.
  function Hold(ms, held, done, fresh) {
    var left = ms, last = now();
    var id = setInterval(function () {
      var t = now();
      if (held()) { if (fresh) left = ms; last = t; return; }
      left -= t - last;
      last = t;
      if (left <= 0) { clearInterval(id); done(); }
    }, 100);
    return function cancel() { clearInterval(id); };
  }

  // ------------------------------------------------------------ the status line

  // One line: a 12 px glyph slot, the words, at most one action. A change
  // fades the old words out over fade.quick, then the new in over fade.base.
  function Line(opts) {
    this.opts = opts || {};
    this.el = h("span", { "class": "dl-line", id: uid("line") });
    this.seq = 0;
    this.spec = null;
    this.cancelHold = null;
  }
  Line.prototype.held = function () {
    return document.hidden || this.el.matches(":hover") || this.el.contains(document.activeElement) ||
      (this.opts.holdWhile ? this.opts.holdWhile() : false);
  };
  // While open, the line describes its control; closed, the control drops the reference
  // (and keeps any description of its own).
  Line.prototype.describe = function (on) {
    var me = this;
    (this.opts.describes ? this.opts.describes() : []).forEach(function (c) {
      var ids = (c.getAttribute("aria-describedby") || "").split(/\s+/).filter(function (x) { return x && x !== me.el.id; });
      if (on) ids.push(me.el.id);
      if (ids.length) c.setAttribute("aria-describedby", ids.join(" ")); else c.removeAttribute("aria-describedby");
    });
  };
  Line.prototype.set = function (spec, instant) {
    var me = this, n = ++this.seq;
    var old = this.el.querySelector(".dl-line__in:not(.dl-out)");
    if (this.cancelHold) { this.cancelHold(); this.cancelHold = null; }
    this.spec = spec || null;
    if (old) {
      if (old.contains(document.activeElement) && this.opts.focusBack) this.opts.focusBack();
      old.classList.remove("dl-in");
      old.classList.add("dl-out");
      old.setAttribute("aria-hidden", "true");
      old.querySelectorAll("button").forEach(function (b) { b.tabIndex = -1; });
    }
    if (spec) this.describe(true);
    if (this.opts.onOpen && spec) this.opts.onOpen(true);
    function put() {
      if (n !== me.seq) return;
      while (me.el.firstChild) me.el.removeChild(me.el.firstChild);
      if (!spec) {
        me.describe(false);
        if (me.opts.onOpen) me.opts.onOpen(false);
        return;
      }
      me.el.appendChild(me.build(spec));
      if (spec.hold) {
        me.cancelHold = Hold(spec.hold, function () { return me.held(); }, function () {
          me.cancelHold = null;
          me.set(null);
          if (spec.onExpire) spec.onExpire();
        }, spec.fresh);
      }
    }
    if (old && !instant) setTimeout(put, T.quick); else put();
  };
  Line.prototype.build = function (s) {
    var me = this;
    var wrap = h("span", { "class": "dl-line__in dl-in dl-tone-" + (s.tone || "default") });
    var slot = h("span", { "class": "dl-line__slot" });
    if (s.glyph) slot.appendChild(icon(s.glyph, true, s.glyph === "check" ? "dl-check-draw" : ""));
    wrap.appendChild(slot);
    wrap.appendChild(h("span", { "class": "dl-line__words" + (s.question ? " is-question" : ""), text: s.words }));
    if (s.action) {
      var b = h("button", { type: "button", "class": "dl-inline dl-inline--" + (s.action.red ? "red" : "ghost"),
        "aria-label": s.action.label || null, "aria-keyshortcuts": s.action.keys || null }, [s.action.text]);
      b.addEventListener("click", function () {
        if (b.closest(".dl-out")) return;
        if (document.activeElement === b && me.opts.focusBack) me.opts.focusBack();
        s.action.run();
      });
      wrap.appendChild(b);
    }
    return wrap;
  };
  // The busy glyph in the line's own slot (a slider; Undo and Try again).
  Line.prototype.glyph = function (name) {
    var slot = this.el.querySelector(".dl-line__in:not(.dl-out) .dl-line__slot");
    if (!slot) return;
    while (slot.firstChild) slot.removeChild(slot.firstChild);
    if (name) slot.appendChild(icon(name, true, "dl-glyph-in"));
  };
  Line.prototype.offers = function (kind) {
    return !!(this.spec && this.spec.action && this.spec.action.kind === kind);
  };
  Line.prototype.run = function (kind) {
    if (!this.offers(kind)) return false;
    var b = this.el.querySelector(".dl-line__in:not(.dl-out) .dl-inline");
    if (b && document.activeElement === b && this.opts.focusBack) this.opts.focusBack();
    this.spec.action.run();
    return true;
  };

  // ------------------------------------------------------------ shared parts

  function mountStage(mount) {
    var stage = h("div", { "class": "dl-stage" });
    var note = mount.querySelector(".cl-demo__note");
    mount.insertBefore(stage, note);
    mount.setAttribute("data-state", "ready");
    return { stage: stage, say: new Announcer(stage) };
  }

  function button(kind, text, opts) {
    opts = opts || {};
    var label = h("span", { "class": "dl-btn__label" }, [opts.icon ? icon(opts.icon) : null, opts.iconOnly ? null : text]);
    var b = h("button", { type: "button", "class": "dl-btn dl-btn--" + kind + (opts.iconOnly ? " dl-btn--icon" : ""),
      "aria-label": opts.iconOnly ? text : (opts.label || null), title: opts.iconOnly ? text : null }, [label]);
    if (opts.glyph !== false) b.appendChild(h("span", { "class": "dl-btn__glyph", "aria-hidden": "true" }, [icon("busy", !opts.iconOnly)]));
    return b;
  }

  // The demo's own controls: Secondary toggle buttons.
  function toggle(text) {
    var b = button("secondary", text, { glyph: false });
    b.classList.add("dl-btn--toggle");
    b.setAttribute("aria-pressed", "false");
    b.isOn = function () { return b.getAttribute("aria-pressed") === "true"; };
    b.setOn = function (on) { b.setAttribute("aria-pressed", on ? "true" : "false"); };
    b.addEventListener("click", function () { b.setOn(!b.isOn()); if (b.onToggle) b.onToggle(b.isOn()); });
    return b;
  }
  // "Fail next send": the next send gets no answer, so it fails at 4 s. One use.
  function failToggle(text) {
    var b = toggle(text || "Fail next send");
    b.take = function () { var on = b.isOn(); b.setOn(false); return on; };
    return b;
  }
  function tools(kids) { return h("div", { "class": "dl-tools", role: "group", "aria-label": "Demo controls" }, kids); }

  // Ctrl + Z or Cmd + Z inside a demo, outside a text field.
  function onUndoKeys(stage, fn) {
    stage.addEventListener("keydown", function (e) {
      if (!(e.ctrlKey || e.metaKey) || e.shiftKey || e.altKey || (e.key !== "z" && e.key !== "Z")) return;
      if (isTextField(e.target)) return;
      if (fn()) e.preventDefault();
    });
  }

  // A segmented control: equal options, one pill that only slides.
  function segmented(o) {
    var n = o.options.length;
    var group = h("div", { "class": "dl-seg" + (o.fill ? " dl-seg--fill" : "") + (o.virtual ? " dl-seg--virtual" : ""),
      role: "group", "aria-label": o.label || null, "aria-labelledby": o.labelledby || null });
    var pill = h("span", { "class": "dl-seg__pill", "aria-hidden": "true" });
    var ghost = h("span", { "class": "dl-seg__pill dl-seg__pill--ghost", "aria-hidden": "true" });
    var buttons = o.options.map(function (text, i) {
      var b = h("button", { type: "button", "class": "dl-seg__opt", "aria-pressed": "false", tabindex: "-1" },
        [h("span", { "class": "dl-seg__label", text: text })]);
      b.addEventListener("click", function () { choose(i); });
      b.addEventListener("keydown", function (e) {
        if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
        var to = -1;
        if (e.key === "ArrowRight") to = (i + 1) % n;
        else if (e.key === "ArrowLeft") to = (i - 1 + n) % n;
        else if (e.key === "Home") to = 0;
        else if (e.key === "End") to = n - 1;
        if (to < 0) return;
        e.preventDefault();
        buttons[to].focus();   // arrows move focus only; they never choose
      });
      return b;
    });
    group.appendChild(ghost);
    group.appendChild(pill);
    buttons.forEach(function (b) { group.appendChild(b); });
    var at = -1;
    function place(el, i) { el.style.left = "calc(1px + " + i + " * 100% / " + n + ")"; el.style.width = "calc(100% / " + n + " - 2px)"; }
    function choose(i, quiet) {
      if (i === at) return;        // the selected option is inert
      var from = at;
      at = i;
      buttons.forEach(function (b, j) { b.setAttribute("aria-pressed", j === i ? "true" : "false"); b.tabIndex = j === i ? 0 : -1; });
      place(pill, i);
      if (from >= 0 && !quiet) {
        var back = "translateX(calc(" + (from - i) + " * (100% + 2px)))";
        if (reduced()) {
          place(ghost, from);
          pill.animate([{ opacity: 0 }, { opacity: 1 }], { duration: T.quick, easing: "ease-out" });
          ghost.animate([{ opacity: 1 }, { opacity: 0 }], { duration: T.quick, easing: "ease-out" });
        } else {
          // spring.control, additive: this step adds to any step still in flight,
          // so a new choice mid-slide turns the pill round with its velocity.
          try {
            pill.animate([{ transform: back }, { transform: "translateX(0)" }], { duration: T.control, easing: SPRING, composite: "add" });
          } catch (err) {
            pill.animate([{ transform: back }, { transform: "translateX(0)" }], { duration: T.control, easing: "ease-out" });
          }
        }
      }
      if (o.onChoose && !quiet) o.onChoose(i, from);
    }
    choose(o.value || 0, true);
    return { el: group, choose: choose, value: function () { return at; }, buttons: buttons };
  }

  // ------------------------------------------------------------ slider

  // Level (1-100 %) and Warmth (2200-6500 K, laid out in mireds). The fill is
  // what the room confirmed; your change is a brighter bar that always ends at
  // your value. Preview while you move; send when you let go.
  var RAMP = [[2200, [254, 207, 144]], [2700, [255, 221, 176]], [3000, [255, 227, 190]], [3500, [255, 234, 207]],
    [4000, [255, 240, 220]], [5000, [255, 248, 238]], [6500, [255, 255, 255]]];

  function sliderFixture(m, cfg) {
    var stage = m.stage, say = m.say;
    var fx = { inflight: null, waiting: [], before: null };
    var sliders = [];
    var line = new Line({
      describes: function () { return sliders.map(function (s) { return s.input; }); },
      focusBack: function () { var s = fx.lastSlider || sliders[0]; s.input.focus({ preventScroll: true }); }
    });
    var busy = new Busy(function () { line.glyph("busy"); }, function () { line.glyph(null); });
    var group = h("div", { "class": "dl-slgroup", role: "group", "aria-label": cfg.fixture },
      [h("div", { "class": "dl-slhead" }, [h("span", { "class": "dl-name" }, [h("span", { "class": "dl-name__id", text: cfg.id }), cfg.name]), line.el])]);
    var rows = h("div", { "class": "dl-slrows" });
    group.appendChild(rows);

    function fmtSay(s, v) { return s.kind === "warmth" ? v + " K" : v + "%"; }
    function frac(s, v) {
      if (s.kind === "warmth") return clamp((1e6 / s.min - 1e6 / v) / (1e6 / s.min - 1e6 / s.max), 0, 1);
      return clamp((v - s.min) / (s.max - s.min), 0, 1);
    }
    function snap(s, v) { return clamp(s.min + Math.round((v - s.min) / s.step) * s.step, s.min, s.max); }
    function valueAt(s, f, touch) {
      if (s.kind === "warmth") return snap(s, 1e6 / (1e6 / s.min - f * (1e6 / s.min - 1e6 / s.max)));
      var raw = s.min + f * (s.max - s.min);
      if (touch) return clamp(Math.round(raw / 5) * 5, s.min, s.max);   // 5 % under a finger
      return snap(s, raw);
    }
    function rampCss(s) {
      function at(k) {
        for (var i = 0; i < RAMP.length - 1; i++) {
          var a = RAMP[i], b = RAMP[i + 1];
          if (k >= a[0] && k <= b[0]) {
            var t = (1e6 / a[0] - 1e6 / k) / (1e6 / a[0] - 1e6 / b[0]);
            return a[1].map(function (c, j) { return Math.round(c + t * (b[1][j] - c)); });
          }
        }
        return RAMP[RAMP.length - 1][1];
      }
      var stops = [[s.min, at(s.min)]].concat(RAMP.filter(function (e) { return e[0] > s.min && e[0] < s.max; })).concat([[s.max, at(s.max)]]);
      var parts = stops.map(function (e) { return "rgba(" + e[1].join(",") + ",0.60) calc(2px + (100% - 4px) * " + frac(s, e[0]).toFixed(4) + ")"; });
      return "linear-gradient(to right, " + parts.join(", ") + ")";
    }

    function make(o) {
      var s = { kind: o.kind, label: o.label, min: o.min, max: o.max, step: o.step, big: o.big,
        c: o.value, r: null, p: null, raw: null, ptr: null, keyHeld: false };
      var id = uid("sl");
      s.input = h("input", { "class": "dl-sl__input", type: "range", id: id, min: o.min, max: o.max, step: o.step, value: o.value });
      s.fill = h("span", { "class": "dl-sl__fill" });
      s.ghost = h("span", { "class": "dl-sl__ghost" });
      s.band = h("span", { "class": "dl-sl__band" });
      s.grip = h("span", { "class": "dl-sl__grip" });
      var inner = h("span", { "class": "dl-sl__in", "aria-hidden": "true" }, [s.fill, s.ghost, s.band]);
      if (o.kind === "warmth") {
        s.rail = h("span", { "class": "dl-sl__rail" });
        s.rail.style.backgroundImage = rampCss(s);
        inner.appendChild(s.rail);
      }
      inner.appendChild(s.grip);
      s.track = h("div", { "class": "dl-sl dl-sl--" + o.kind }, [inner, s.input]);
      s.cols = Math.max(String(o.max).length, String(o.min).length);
      s.reels = [];
      var val = h("span", { "class": "dl-sl__val", "aria-hidden": "true" });
      for (var i = 0; i < s.cols; i++) {
        var strip = h("span", { "class": "dl-reel__strip" });
        for (var d = 0; d < 10; d++) strip.appendChild(h("span", { text: String(d) }));
        var reel = h("span", { "class": "dl-reel" }, [strip]);
        s.reels.push({ reel: reel, strip: strip });
        val.appendChild(reel);
      }
      val.appendChild(h("span", { text: o.kind === "warmth" ? "\u00a0K" : "%" }));
      s.val = val;
      rows.appendChild(h("div", { "class": "dl-slrow" }, [h("label", { "class": "dl-sl__label", "for": id, text: o.label }), s.track, val]));
      wire(s);
      return s;
    }

    function shown(s) { return s.p !== null ? s.p : s.r !== null ? s.r : s.c; }

    function render(s, roll) {
      var E = phone() ? 20 : 16;
      var y = shown(s), mine = y !== s.c;
      var fc = frac(s, s.c), fy = s.raw !== null ? s.raw : frac(s, y);
      function X(f) { return "calc(" + E + "px + (100% - " + E + "px) * " + f.toFixed(4) + ")"; }
      function Xm(f) { return "calc((100% - " + E + "px) * " + f.toFixed(4) + ")"; }
      function Xg(f) { return "calc(" + (E - 6) + "px + (100% - " + E + "px) * " + f.toFixed(4) + ")"; }
      var st = { fillW: X(fc), fillR: "6px", fillO: 1, bandL: Xm(fc), bandW: E + "px", bandO: 0, ghostL: Xg(fc), ghostW: "6px", ghostO: 0 };
      if (s.kind === "warmth") {
        st.fillO = 0;
        if (mine) {
          var lo = Math.min(fc, fy), hi = Math.max(fc, fy);
          st.bandL = Xm(lo);
          st.bandW = "calc(" + E + "px + (100% - " + E + "px) * " + (hi - lo).toFixed(4) + ")";
          st.bandO = 1;
        } else st.bandL = Xm(fc);
      } else if (mine) {
        // The bar always ends at your value: the fill stops where your change begins.
        var left = "min(" + X(fc) + ", " + Xm(fy) + ")";
        st.fillW = left; st.fillR = "6px 0 0 6px";
        st.bandL = left; st.bandW = "calc(" + X(fy) + " - " + left + ")"; st.bandO = 1;
        if (fy < fc) { st.ghostL = Xg(fy); st.ghostW = "calc(6px + (100% - " + E + "px) * " + (fc - fy).toFixed(4) + ")"; st.ghostO = 1; }
        else st.ghostL = Xg(fy);
      }
      s.fill.style.width = st.fillW; s.fill.style.borderRadius = st.fillR; s.fill.style.opacity = st.fillO;
      s.band.style.left = st.bandL; s.band.style.width = st.bandW; s.band.style.opacity = st.bandO;
      s.ghost.style.left = st.ghostL; s.ghost.style.width = st.ghostW; s.ghost.style.opacity = st.ghostO;
      s.grip.style.left = "calc(" + (E / 2 - 2) + "px + (100% - " + E + "px) * " + fy.toFixed(4) + ")";
      // The readout: a reel per digit; it rolls only when a value arrives, never under the hand.
      s.val.classList.toggle("is-roll", !!roll);
      s.val.classList.toggle("is-yours", mine);
      var str = String(y);
      while (str.length < s.cols) str = " " + str;
      s.reels.forEach(function (r, i) {
        var ch = str.charAt(i);
        r.reel.style.display = ch === " " ? "none" : "inline-block";
        if (ch !== " ") r.strip.style.transform = "translateY(" + (-16 * Number(ch)) + "px)";
      });
      s.input.value = String(y);
      s.input.setAttribute("aria-valuetext", fmtSay(s, y));
    }

    // The first preview on any slider of the fixture retires a receipt, a fault or a note.
    function retireLine() {
      if (line.spec && line.spec.retire) line.set(null);
    }
    function preview(s, v, o) {
      o = o || {};
      if (s.p === null) retireLine();
      s.p = v;
      s.raw = o.raw === undefined ? null : o.raw;
      s.track.classList.toggle("is-follow", !!o.follow);
      render(s, false);
    }
    function settle(s) { s.p = null; s.raw = null; s.track.classList.remove("is-follow", "is-drag"); }
    function cancel(s) {
      settle(s);
      render(s, true);
      say.say("Cancelled, nothing sent");
    }
    function commit(s, v) {
      settle(s);
      var standing = s.r !== null ? s.r : s.c;
      if (v === standing) { render(s, false); return; }   // unchanged: nothing is sent
      send(s, v, "change");
    }

    // ---- the send lifecycle: one send in flight per fixture; a newer value waits
    function send(s, v, how) {
      fx.lastSlider = s;
      if (!fx.inflight && !(line.spec && line.spec.sending)) fx.before = { s: s, v: s.c };
      if (how === "change" && fx.before && fx.before.s !== s) fx.before = { s: s, v: s.c };
      s.r = v;
      render(s, false);
      if (fx.inflight) {
        fx.waiting = fx.waiting.filter(function (w) { return w.s !== s; });
        if (!(fx.inflight.s === s && fx.inflight.v === v)) fx.waiting.push({ s: s, v: v, how: how });
        return;
      }
      start(s, v, how, false);
    }
    function start(s, v, how, keepLine) {
      var answerIn = cfg.answer ? cfg.answer() : ANSWER;
      if (cfg.fail && cfg.fail.take()) answerIn = null;
      var req = { s: s, v: v, how: how };
      fx.inflight = req;
      if (!keepLine) { line.set({ words: "Sending\u2026", sending: true }); busy.start(); }
      else if (line.spec && line.spec.sending && !busy.on) busy.start();
      req.cancel = mock(answerIn, function (ok) { answer(req, ok); });
    }
    function answer(req, ok) {
      var s = req.s;
      fx.inflight = null;
      if (ok) { s.c = req.v; if (s.r === req.v) s.r = null; }
      var next = fx.waiting.shift();
      var superseded = !!next && next.s === s;
      // A failure glides the grip back, unless a newer value for this slider waits.
      if (!ok && !superseded) s.r = null;
      render(s, true);
      if (next) {
        // Only the newest request is confirmed or failed in the line. A newer value
        // for the same slider supersedes this one silently; an answer for the other
        // slider is announced, not shown; a failure is shown and the queued send keeps it.
        if (!superseded && ok) say.say((req.how === "undo" ? "Restored " : "Confirmed ") + fmtSay(s, req.v));
        if (!superseded && !ok) { busy.stop(); fault(req); }
        start(next.s, next.v, next.how, true);
        return;
      }
      busy.end(function () {
        if (!ok) { fault(req); return; }
        if (req.how === "undo") {
          line.set({ words: "Restored " + hhmm(), retire: true, hold: T.note });
          say.say("Restored " + fmtSay(s, req.v));
          return;
        }
        var before = fx.before;
        line.set({ tone: "you", glyph: "check", words: "Confirmed " + hhmm(), retire: true, hold: T.receipt,
          action: { kind: "undo", text: "Undo", keys: "Control+Z Meta+Z",
            label: before ? "Undo: set " + cfg.fixture + " back to " + fmtSay(before.s, before.v) : null,
            run: function () { if (before) { fx.before = null; send(before.s, before.v, "undo"); } } } });
        say.say("Confirmed " + fmtSay(s, req.v));
      });
    }
    function fault(req) {
      var s = req.s, v = req.v;
      line.set({ tone: "wrong", glyph: "alert", words: "Couldn't confirm " + fmtSay(s, v), retire: true,
        action: { kind: "retry", text: "Try again", red: true,
          label: "Try again: send " + fmtSay(s, v) + " to " + cfg.fixture + ". Last confirmed " + fmtSay(s, s.c),
          run: function () { send(s, v, req.how === "undo" ? "undo" : "retry"); } } });
      say.say(cfg.fixture.replace(/^\d+ /, "") + " couldn't confirm " + fmtSay(s, v) + ". " + s.label + " is " + fmtSay(s, s.c) + ".");
    }

    // ---- pointer, touch, keys and assistive tech
    function wire(s) {
      var E = function () { return phone() ? 20 : 16; };
      function fracAt(r, x) { return clamp((x - r.left - 2 - E() / 2) / Math.max(1, r.width - 4 - E()), 0, 1); }
      function focusIn() { if (document.activeElement !== s.input) s.input.focus({ preventScroll: true }); }
      s.track.addEventListener("pointerdown", function (e) {
        if (e.pointerType === "mouse" && e.button !== 0) return;
        var touch = e.pointerType === "touch";
        if (!touch) { e.preventDefault(); focusIn(); }
        s.track.classList.remove("is-kb");
        s.track.classList.add("is-ptr");   // focus by a press wears no ring
        try { s.track.setPointerCapture(e.pointerId); } catch (err) { /* optional */ }
        var r = s.track.getBoundingClientRect();
        s.ptr = { id: e.pointerId, x0: e.clientX, y0: e.clientY, r: r, touch: touch, mode: touch ? "wait" : "drag", cancelled: false };
        // Mouse and pen: the grip is under the pointer on the first frame; the only press motion is its stretch.
        if (!touch) { s.track.classList.add("is-drag"); var f = fracAt(r, e.clientX); preview(s, valueAt(s, f, false), { follow: true, raw: f }); }
      });
      s.track.addEventListener("pointermove", function (e) {
        var pt = s.ptr;
        if (!pt || pt.id !== e.pointerId || pt.cancelled) return;
        if (pt.mode === "wait") {
          // Touch: the first 8 px decide. Sideways drags; up or down leaves the gesture to the page's scroll.
          var dx = e.clientX - pt.x0, dy = e.clientY - pt.y0;
          if (Math.abs(dx) >= 8 && Math.abs(dx) > Math.abs(dy)) {
            pt.mode = "drag"; focusIn(); s.track.classList.add("is-drag");
            var f0 = fracAt(pt.r, e.clientX); preview(s, valueAt(s, f0, true), { follow: true, raw: f0 });
          } else if (Math.abs(dy) >= 8) pt.mode = "scroll";
          return;
        }
        if (pt.mode === "drag") { var f = fracAt(pt.r, e.clientX); preview(s, valueAt(s, f, pt.touch), { follow: true, raw: f }); }
      });
      s.track.addEventListener("pointerup", function (e) {
        var pt = s.ptr;
        if (!pt || pt.id !== e.pointerId) return;
        s.ptr = null;
        if (pt.cancelled || pt.mode === "scroll") { settle(s); render(s, false); return; }
        if (pt.mode === "wait") {   // a tap sets and sends the tapped value
          focusIn();
          var v = valueAt(s, fracAt(pt.r, e.clientX), true);
          preview(s, v, {}); commit(s, v); return;
        }
        commit(s, shown(s));
      });
      function lost(e) {
        var pt = s.ptr;
        if (!pt || pt.id !== e.pointerId) return;
        s.ptr = null;
        if (pt.mode === "drag" && !pt.cancelled) cancel(s); else { settle(s); render(s, false); }
      }
      s.track.addEventListener("pointercancel", lost);
      s.track.addEventListener("lostpointercapture", lost);
      s.input.addEventListener("keydown", function (e) {
        var k = e.key;
        if (k === "Escape") {
          if (s.ptr && s.ptr.mode === "drag" && !s.ptr.cancelled) { s.ptr.cancelled = true; e.preventDefault(); e.stopPropagation(); cancel(s); }
          return;
        }
        var keys = ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "PageUp", "PageDown", "Home", "End"];
        if (keys.indexOf(k) < 0 || e.altKey || e.ctrlKey || e.metaKey) return;
        e.preventDefault();
        if (s.ptr) return;   // keys while the pointer holds the slider are ignored
        s.track.classList.add("is-kb");
        var v = shown(s), big = s.big, nv;
        if (k === "ArrowRight" || k === "ArrowUp") nv = v + (e.shiftKey ? big : s.step);
        else if (k === "ArrowLeft" || k === "ArrowDown") nv = v - (e.shiftKey ? big : s.step);
        else if (k === "PageUp") nv = v + big;
        else if (k === "PageDown") nv = v - big;
        else if (k === "Home") nv = s.min;
        else nv = s.max;
        nv = snap(s, nv);
        if (nv === v) return;
        s.keyHeld = true;
        // A single key glides on the spring; a held key follows 1:1.
        preview(s, nv, { follow: !!e.repeat });
      });
      s.input.addEventListener("keyup", function (e) {
        var keys = ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "PageUp", "PageDown", "Home", "End"];
        if (keys.indexOf(e.key) < 0 || !s.keyHeld) return;
        s.keyHeld = false;
        if (!s.ptr) commit(s, shown(s));   // a key previews at once; its release sends
      });
      // A value set with no key or pointer (a screen reader's swipe): preview and send at once.
      s.input.addEventListener("input", function () {
        if (s.ptr || s.keyHeld) return;
        var v = snap(s, Number(s.input.value));
        if (!isFinite(v) || v === shown(s)) return;
        preview(s, v, {});
        commit(s, v);
      });
      s.input.addEventListener("blur", function () {
        s.track.classList.remove("is-kb", "is-ptr");
        if (s.ptr) { var pt = s.ptr; s.ptr = null; if (pt.mode === "drag" && !pt.cancelled) cancel(s); else { settle(s); render(s, false); } }
        if (s.keyHeld) { s.keyHeld = false; commit(s, shown(s)); }
      });
    }

    cfg.sliders.forEach(function (o) { sliders.push(make(o)); });
    sliders.forEach(function (s) { render(s, false); });
    listen(mqPhone, function () { sliders.forEach(function (s) { render(s, false); }); });
    onUndoKeys(stage, function () { return line.run("undo"); });
    return { el: group, line: line, sliders: sliders };
  }

  function demoSlider(mount) {
    var m = mountStage(mount);
    var fail = failToggle();
    m.stage.appendChild(tools([fail]));
    var fx = sliderFixture(m, {
      fixture: "03 Rear right", id: "03", name: "Rear right", fail: fail,
      sliders: [
        { kind: "level", label: "Brightness", min: 1, max: 100, step: 1, big: 10, value: 40 },
        { kind: "warmth", label: "Warmth", min: 2200, max: 6500, step: 100, big: 1000, value: 2700 }
      ]
    });
    m.stage.appendChild(fx.el);
    m.stage.appendChild(h("p", { "class": "dl-meta", text: "The mock answers in 600 ms. With Fail next send it never answers, so the fault comes at 4 s." }));
  }

  // The status line on its own: a Brightness row whose answer time you choose.
  function demoReceipt(mount) {
    var m = mountStage(mount);
    var times = [150, 350, 1200, null];
    var capId = uid("cap");
    var chooser = segmented({ options: ["150 ms", "350 ms", "1.2 s", "None"], labelledby: capId, value: 1, fill: true });
    m.stage.appendChild(h("div", { "class": "dl-segwrap dl-segwrap--fill" }, [h("span", { "class": "dl-meta", id: capId, text: "The room answers after" }), chooser.el]));
    var fx = sliderFixture(m, {
      fixture: "03 Rear right", id: "03", name: "Rear right",
      answer: function () { return times[chooser.value()]; },
      sliders: [{ kind: "level", label: "Brightness", min: 1, max: 100, step: 1, big: 10, value: 40 }]
    });
    m.stage.appendChild(fx.el);
    m.stage.appendChild(h("p", { "class": "dl-meta", text: "Move the slider and let go. With no answer the fault comes at 4 s." }));
  }

  // ------------------------------------------------------------ switch

  function demoSwitch(mount) {
    var m = mountStage(mount), say = m.say;
    var fail = failToggle();
    m.stage.appendChild(tools([fail]));
    var rows = h("div", { "class": "dl-rows" });
    m.stage.appendChild(rows);

    function row(o) {
      var lineWrap = h("div", { "class": "dl-swrow__line" });
      var sw = h("button", { type: "button", role: "switch", "aria-checked": "false", "class": "dl-switch" + (o.virtual ? " dl-switch--virtual" : ""),
        "aria-label": o.name + " power", "data-confirmed": "off" },
        [h("span", { "class": "dl-switch__track", "aria-hidden": "true" }, [h("span", { "class": "dl-switch__knob" }, [h("span", { "class": "dl-switch__glyph" }, [icon("busy", true)])])])]);
      var text = h("div", { "class": "dl-swrow__text" }, [h("span", { "class": "dl-name" }, [h("span", { "class": "dl-name__id", text: o.id }), o.name]), lineWrap]);
      rows.appendChild(h("div", { "class": "dl-swrow", role: o.virtual ? "group" : null, "aria-label": o.virtual ? o.id + " " + o.name + ", modeled" : null }, [text, sw]));
      return { sw: sw, lineWrap: lineWrap, name: o.name };
    }

    // An installed light: the knob is the request, the track the confirmation.
    var a = row({ id: "03", name: "Rear right" });
    var st = { conf: false, ask: false, latest: null, receipt: null };
    var line = new Line({
      describes: function () { return [a.sw]; },
      holdWhile: function () { return a.sw.matches(":focus-visible"); },
      onOpen: function (open) { a.lineWrap.classList.toggle("is-open", open); }
    });
    a.lineWrap.appendChild(line.el);
    var glyph = new Busy(function () { a.sw.setAttribute("data-glyph", ""); }, function () { a.sw.removeAttribute("data-glyph"); });
    function draw() {
      a.sw.setAttribute("aria-checked", st.ask ? "true" : "false");
      a.sw.setAttribute("data-confirmed", st.conf ? "on" : "off");
    }
    function onOff(v) { return v ? "on" : "off"; }
    function request(v, how) {
      st.ask = v;
      draw();
      var req = { v: v, how: how };
      st.latest = req;
      line.set({ words: "Turning " + onOff(v) + "\u2026" });
      glyph.start();
      req.cancel = mock(fail.take() ? null : ANSWER, function (ok) {
        if (st.latest !== req) {   // superseded: its readback still moves the track, silently
          if (ok) { st.conf = v; draw(); }
          return;
        }
        st.latest = null;
        glyph.end(null, true);     // the glyph is not held: the filled track says more
        if (ok) {
          var before = !v;
          st.conf = v; draw();
          if (how === "undo") {
            line.set({ words: "Restored " + hhmm(), hold: T.note });
            say.say("Restored, rear right " + onOff(v) + ".");
            st.receipt = null;
            return;
          }
          var t = hhmm();
          st.receipt = { before: before };
          line.set({ tone: "you", glyph: "check", words: "Confirmed " + t, hold: T.receipt, onExpire: function () { st.receipt = null; } });
          say.say("Rear right " + onOff(v) + ", confirmed " + t + ".");
        } else {
          st.ask = st.conf; draw();   // the knob starts back at once
          var same = st.conf === v;
          line.set({ tone: "wrong", glyph: "alert", words: (same ? "Couldn't confirm " : "Couldn't turn ") + onOff(v) });
          say.say((same ? "Couldn't confirm rear right " : "Couldn't turn rear right ") + onOff(v) + ".");
          st.receipt = null;
        }
      });
    }
    a.sw.addEventListener("click", function () { st.receipt = null; request(!st.ask, "change"); });
    // Ctrl or Cmd + Z within the receipt's 8 s: the receipt leaves at once and the switch goes back.
    onUndoKeys(m.stage, function () {
      if (!st.receipt) return false;
      var back = st.receipt.before;
      st.receipt = null;
      request(back, "undo");
      return true;
    });

    // A modeled fixture: one step in the model, nothing sent, no words.
    var b = row({ id: "02", name: "Front right", virtual: true });
    b.sw.addEventListener("click", function () {
      var on = b.sw.getAttribute("aria-checked") !== "true";
      b.sw.setAttribute("aria-checked", on ? "true" : "false");
      b.sw.setAttribute("data-confirmed", on ? "on" : "off");
    });
    m.stage.appendChild(h("p", { "class": "dl-meta", text: "02 is modeled: it changes at once and sends nothing. Ctrl + Z undoes a confirmed change for 8 s." }));
  }

  // ------------------------------------------------------------ segmented

  function demoSegmented(mount) {
    var m = mountStage(mount);
    var capA = uid("cap"), capB = uid("cap");
    var look = segmented({ options: ["Cloud", "Photo", "Mesh"], labelledby: capA, value: 0 });
    m.stage.appendChild(h("div", { "class": "dl-segwrap" }, [h("span", { "class": "dl-meta", id: capA, text: "Scan look" }), look.el]));
    var aim = segmented({ options: ["Sofa", "Table", "Desk", "Floor"], labelledby: capB, value: 0, fill: true, virtual: true });
    m.stage.appendChild(h("div", { "class": "dl-segwrap dl-segwrap--fill" }, [h("span", { "class": "dl-meta", id: capB, text: "Aim, modeled" }), aim.el]));
    m.stage.appendChild(h("p", { "class": "dl-meta", text: "Tap Floor, then Sofa before the pill lands: it turns round. Arrows move focus; Space or Enter chooses." }));
  }

  // ------------------------------------------------------------ button

  function demoButton(mount) {
    var m = mountStage(mount), say = m.say;
    var off = toggle("Disabled");
    var fail = failToggle();
    m.stage.appendChild(tools([off, fail]));
    var primary = button("primary", "Identify socket 04");
    var allOn = button("secondary", "All on");
    var red = button("red", "Try again");
    var ghost = button("ghost", "Close controls", { icon: "close", iconOnly: true });
    var link = h("a", { "class": "dl-link", href: "#behaviour" }, ["Why", h("span", { "class": "dl-link__chev", "aria-hidden": "true" }, [icon("chevron", true)])]);
    var kinds = h("div", { "class": "dl-tools" }, [primary, allOn, red, ghost, link]);
    var line = new Line({ describes: function () { return [allOn]; }, focusBack: function () { allOn.focus(); } });
    var last = h("p", { "class": "dl-meta", "aria-hidden": "true", text: "Press any of the five. All on sends to a mock." });
    m.stage.appendChild(kinds);
    m.stage.appendChild(line.el);
    m.stage.appendChild(last);

    // The kinds that do not send say only how they were pressed.
    var how = "pointer";
    m.stage.addEventListener("keydown", function (e) { if (e.key === "Enter") how = "Enter"; else if (e.key === " ") how = "Space"; }, true);
    m.stage.addEventListener("pointerdown", function (e) { how = e.pointerType === "touch" ? "touch" : e.pointerType || "pointer"; }, true);
    function note(name) { last.textContent = name + ": pressed with " + how + ". Mocked: nothing happens."; how = "pointer"; }
    primary.addEventListener("click", function () { note("Identify socket 04"); });
    red.addEventListener("click", function () { note("Try again"); });
    ghost.addEventListener("click", function () { note("Close controls"); });
    link.addEventListener("click", function (e) { e.preventDefault(); note("Why"); });   // a link: Enter follows it

    off.onToggle = function (on) {
      [primary, allOn, red, ghost].forEach(function (b) { b.disabled = on; });
      link.hidden = on;   // a Link with nowhere to go is not shown
    };

    // All on: busy at once, the glyph after 200 ms, the line speaks once the room answers.
    var glyph = new Busy(function () { allOn.setAttribute("data-glyph", ""); }, function () { allOn.removeAttribute("data-glyph"); });
    var undoOffered = false, current = null;
    function run(kind) {
      if (allOn.getAttribute("aria-busy") === "true") return;   // the same command again is ignored
      var undo = kind === "undo";
      var mine = {};
      if (current && current.g) current.g.stop();
      current = mine;   // the latest command wins; an earlier one ends without a word
      if (kind === "change") {
        allOn.setAttribute("aria-busy", "true");   // busy at once: input is ignored
        line.set(null);
        say.say("Sending All on to 4 lights");
      } else {
        // Undo and Try again leave when pressed; the line carries the send in #ededed.
        line.set({ words: undo ? "Undoing All on\u2026" : "Sending All on\u2026" });
      }
      undoOffered = false;
      var g = kind === "change" ? glyph : new Busy(function () { line.glyph("busy"); }, function () { line.glyph(null); });
      mine.g = g;
      g.start();
      mock(fail.take() ? null : ANSWER, function (ok) {
        if (current !== mine) return;
        g.end(function () {
          if (current !== mine) return;
          current = null;
          allOn.removeAttribute("aria-busy");
          if (ok && undo) {
            line.set({ words: "Restored " + hhmm(), hold: T.note });
            say.say("Restored " + hhmm() + ".");
          } else if (ok) {
            var t = hhmm();
            undoOffered = true;
            line.set({ tone: "you", glyph: "check", words: "All on \u00b7 Confirmed " + t, hold: T.receipt,
              onExpire: function () { undoOffered = false; },
              action: { kind: "undo", text: "Undo", keys: "Control+Z Meta+Z", label: "Undo: All on", run: function () { run("undo"); } } });
            say.say("All on. Confirmed " + t);
          } else {
            line.set({ tone: "wrong", glyph: "alert", words: undo ? "Couldn't restore" : "Couldn't confirm All on",
              action: { kind: "retry", text: "Try again", red: true, label: undo ? "Try again: restore" : "Try again: All on",
                run: function () { run(undo ? "undo" : "retry"); } } });
            say.say(undo ? "Couldn't restore" : "Couldn't confirm All on");
          }
        });
      });
    }
    allOn.addEventListener("click", function () { run("change"); });
    onUndoKeys(m.stage, function () { return undoOffered && line.run("undo"); });
  }

  // ------------------------------------------------------------ choices

  function demoChoices(mount) {
    var m = mountStage(mount), say = m.say;
    var fail = failToggle("Fail next save");
    m.stage.appendChild(tools([fail]));
    var answers = ["Not reading", "Wrong lamp", "Too dim"];
    var st = { saved: -1, chosen: -1, latest: null, undoable: false, about: -1 };
    var chips = [];
    // Undo and Try again hand focus to the chip their line is about before they leave.
    var line = new Line({ focusBack: function () { (chips[st.about] || chips[st.chosen] || chips[0]).focus(); } });
    var question = { tone: "muted", words: "Not right?", question: true };
    var group = h("div", { "class": "dl-chips", role: "group", "aria-label": "Not right?" });
    var busyChip = null;
    var glyph = new Busy(function () { if (busyChip) busyChip.setAttribute("data-glyph", ""); },
      function () { chips.forEach(function (c) { c.removeAttribute("data-glyph"); }); });
    answers.forEach(function (text, i) {
      var c = button("secondary", text, { glyph: false });
      c.classList.add("dl-chip");
      c.setAttribute("aria-pressed", "false");
      c.tabIndex = i === 0 ? 0 : -1;
      var label = c.querySelector(".dl-btn__label");
      label.classList.add("dl-chip__in");
      label.insertBefore(h("span", { "class": "dl-chip__glyph", "aria-hidden": "true" }, [icon("busy", true)]), label.firstChild);
      c.addEventListener("click", function () { pick(i); });
      c.addEventListener("keydown", function (e) {
        if ((e.key === "Enter" || e.key === " ") && e.repeat) { e.preventDefault(); return; }   // a held key acts once
        if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
        var n = chips.length, to = -1;
        if (e.key === "ArrowRight" || e.key === "ArrowDown") to = (i + 1) % n;
        else if (e.key === "ArrowLeft" || e.key === "ArrowUp") to = (i - 1 + n) % n;
        else if (e.key === "Home") to = 0;
        else if (e.key === "End") to = n - 1;
        if (to < 0) return;
        e.preventDefault();
        chips[to].focus();   // focus only: nothing is sent
      });
      chips.push(c);
      group.appendChild(c);
    });
    function draw() {
      chips.forEach(function (c, j) {
        c.setAttribute("aria-pressed", j === st.chosen ? "true" : "false");
        c.tabIndex = (st.chosen >= 0 ? j === st.chosen : j === 0) ? 0 : -1;
      });
    }
    function lower(i) { return answers[i].toLowerCase(); }
    function save(to, kind) {
      var from = st.saved;
      st.chosen = to;
      draw();
      var req = { to: to, from: from, kind: kind };
      st.latest = req;
      st.undoable = false;
      if (kind === "undo" || kind === "retry") {
        line.set({ words: kind === "undo" ? "Undoing\u2026" : "Saving\u2026" }, !line.spec);
        var lg = new Busy(function () { line.glyph("busy"); }, function () { line.glyph(null); });
        req.glyph = lg;
      } else {
        if (line.spec && !line.spec.question) line.set(question);
        busyChip = to >= 0 ? chips[to] : null;
        req.glyph = to >= 0 ? glyph : new Busy(function () {}, function () {});
        group.setAttribute("aria-busy", "true");
        if (!busyChip) glyph.stop();
        if (glyph.on && busyChip) {
          // A second answer while one saves: the glyph moves to it without blinking off.
          chips.forEach(function (c) { c.removeAttribute("data-glyph"); });
          busyChip.setAttribute("data-glyph", "");
          return finish(req);
        }
      }
      req.glyph.start();
      return finish(req);
    }
    function finish(req) {
      var to = req.to, from = req.from, kind = req.kind;
      mock(fail.take() ? null : ANSWER, function (ok) {
        if (st.latest !== req) { if (ok) st.saved = to; return; }   // latest wins: an earlier answer says nothing
        req.glyph.end(function () {
          group.removeAttribute("aria-busy");
          st.latest = null;
          if (!ok) {
            st.chosen = st.saved; draw();   // the chip goes back at once
            var removing = to < 0;
            var target = removing ? from : to;
            st.about = target;
            line.set({ tone: "wrong", glyph: "alert", words: removing ? "Couldn't remove" : "Couldn't save",
              action: { kind: "retry", text: "Try again", red: true,
                label: removing ? "Try again: remove " + lower(target) : "Try again: " + lower(target),
                run: function () { save(to, "retry"); } } });
            say.say((removing ? "Couldn't remove: " : "Couldn't save: ") + lower(target) + ".", true);
            return;
          }
          st.saved = to;
          if (kind === "undo") {
            var restored = to >= 0;
            line.set({ words: restored ? "Restored" : "Removed", hold: T.note, fresh: true, onExpire: function () { line.set(question); } });
            say.say(restored ? "Restored: " + lower(to) + "." : "Removed: " + lower(req.undid) + ".");
            return;
          }
          if (to < 0) {
            line.set({ words: "Removed", hold: T.note, fresh: true, onExpire: function () { line.set(question); } });
            say.say("Removed: " + lower(from) + ".");
            return;
          }
          st.undoable = true;
          st.about = to;
          line.set({ tone: "you", glyph: "check", words: "Noted", hold: T.receipt, fresh: true,
            onExpire: function () { st.undoable = false; line.set(question); },
            action: { kind: "undo", text: "Undo", keys: "Control+Z Meta+Z", label: "Undo: " + lower(to),
              run: function () { st.undoable = false; var u = { undid: to }; undo(from, u); } } });
          say.say("Noted: " + lower(to) + ".");
        });
      });
      return req;
    }
    function undo(back, u) {
      var req = save(back, "undo");
      req.undid = u.undid;
    }
    function pick(i) {
      save(st.chosen === i ? -1 : i, "change");   // the chosen chip again withdraws the answer
    }
    line.set(question, true);
    var strip = h("div", { "class": "dl-chipstrip" }, [line.el, group]);
    onUndoKeys(m.stage, function () { return st.undoable && line.run("undo"); });

    // Layers: checkbox rows on glass. They change this screen only: never pending, never orange.
    var layersId = uid("cap");
    var menu = h("div", { "class": "dl-menu", role: "group", "aria-labelledby": layersId });
    [["Inference graph", true], ["Lighting", true], ["Body", true], ["Labelled surfaces", false]].forEach(function (row) {
      var r = h("button", { type: "button", role: "checkbox", "aria-checked": row[1] ? "true" : "false", "class": "dl-check" },
        [h("span", { text: row[0] }), h("span", { "class": "dl-check__box", "aria-hidden": "true" }, [icon("check", true)])]);
      r.addEventListener("click", function () { r.setAttribute("aria-checked", r.getAttribute("aria-checked") === "true" ? "false" : "true"); });
      menu.appendChild(r);
    });
    var layers = h("div", { "class": "dl-chipstrip" }, [h("span", { "class": "dl-meta", id: layersId, text: "Layers" }), menu]);
    m.stage.appendChild(h("div", { "class": "dl-choices" }, [strip, layers]));
  }

  // ------------------------------------------------------------ text field

  // The settled everyday commands. The sixth, /why, is left out while its words are still open.
  var COMMANDS = [
    ["/recap", "What happened lately"], ["/cameras", "A snapshot from each camera"],
    ["/mute", "Quiet for a while"], ["/clear", "Clear the conversation"], ["/help", "Every command"]
  ];

  function demoTextField(mount) {
    var m = mountStage(mount), say = m.say;
    var fail = failToggle();
    m.stage.appendChild(tools([fail]));
    var chat = h("div", { "class": "dl-chat" });
    var log = h("div", { "class": "dl-log", role: "log", "aria-live": "off", "aria-label": "Conversation" },
      [h("p", { "class": "dl-log__empty", text: "Your messages land here. Nothing is sent anywhere." })]);
    var taId = uid("ta"), listId = uid("cmds"), hintId = uid("hint");
    var ta = h("textarea", { "class": "dl-ta", id: taId, rows: "1", placeholder: "Ask your home", autocomplete: "off",
      autocapitalize: "sentences", spellcheck: "true", enterkeyhint: "enter", name: "message", "aria-describedby": hintId });
    var hint = h("span", { "class": "dl-vh", id: hintId, text: "Type / for commands" });
    var kcap = h("span", { "class": "dl-kcap", "aria-hidden": "true" }, [h("span", { "class": "dl-kcap__ghost", text: "Ask your home" }), h("kbd", { text: "/" })]);
    var voice = button("ghost", "Voice input", { icon: "mic", iconOnly: true, glyph: false });
    voice.setAttribute("aria-pressed", "false");
    var send = button("primary", "Send message", { icon: "send", iconOnly: true });
    send.setAttribute("aria-disabled", "true");
    var text = h("div", { "class": "dl-box__text" }, [h("label", { "class": "dl-vh", "for": taId, text: "Message" }), ta, kcap]);
    var box = h("div", { "class": "dl-box" }, [text, voice, send]);
    var line = new Line({ describes: function () { return [ta]; } });
    var composer = h("div", { "class": "dl-composer" }, [line.el, box, hint]);
    chat.appendChild(log);
    chat.appendChild(composer);
    m.stage.appendChild(chat);

    var st = { sending: false, list: null, chosen: 0, items: [], closedAt: null, listening: null, cleared: null };

    // Focus by key wears the ring; focus by pointer leaves the caret as the cue.
    var pressedAt = -1e9;
    box.addEventListener("pointerdown", function (e) {
      pressedAt = now();
      box.removeAttribute("data-kbd-focus");
      if (e.target === box || e.target === text) { e.preventDefault(); ta.focus(); }
    });
    ta.addEventListener("focus", function () { if (now() - pressedAt > 150) box.setAttribute("data-kbd-focus", ""); });
    ta.addEventListener("blur", function () { box.removeAttribute("data-kbd-focus"); closeList(); });
    // Voice and Send never take focus from the field on a pointer press.
    [voice, send].forEach(function (b) { b.addEventListener("mousedown", function (e) { if (document.activeElement === ta) e.preventDefault(); }); });

    function lines() { return phone() ? 4 : 6; }
    function grow() {
      var max = lines() * 18 + (phone() ? 26 : 14);
      var was = ta.style.height;
      ta.style.transition = "none";
      ta.style.height = "0px";
      var want = ta.scrollHeight;
      ta.style.height = was;
      void ta.offsetHeight;
      ta.style.transition = "";
      var hgt = Math.min(Math.max(want, phone() ? 44 : 32), max);
      ta.style.height = hgt + "px";
      ta.classList.toggle("is-scroll", want > max);
    }
    function words() { return ta.value.trim(); }
    function sync() {
      send.setAttribute("aria-disabled", words() && !st.sending ? "false" : "true");
      if (st.sending) send.setAttribute("aria-disabled", "false");
    }

    // ---- the command list: "/" as the first character, before any space
    function matches() {
      var v = ta.value;
      if (v.charAt(0) !== "/" || /\s/.test(v)) return null;
      var q = v.toLowerCase();
      return COMMANDS.filter(function (c) { return c[0].indexOf(q) === 0; });
    }
    function renderList() {
      var found = matches();
      if (!found || st.closedAt === ta.value) { closeList(); return; }
      if (!st.list) {
        st.list = h("div", { "class": "dl-cmds", id: listId, role: "listbox", "aria-label": "Commands" });
        box.appendChild(st.list);
        ta.setAttribute("aria-autocomplete", "list");
      }
      while (st.list.firstChild) st.list.removeChild(st.list.firstChild);
      st.items = found;
      st.chosen = 0;
      if (!found.length) {
        st.list.appendChild(h("div", { "class": "dl-cmd dl-cmd--none", role: "option", "aria-disabled": "true", text: "No matching command" }));
        ta.removeAttribute("aria-controls");
        ta.removeAttribute("aria-activedescendant");
        say.say("No matching command");
        return;
      }
      found.forEach(function (c, i) {
        var row = h("div", { "class": "dl-cmd", role: "option", id: listId + "-" + i, "aria-selected": i === 0 ? "true" : "false" },
          [h("span", { "class": "dl-cmd__name", text: c[0] }), h("span", { "class": "dl-cmd__desc", text: c[1] })]);
        row.addEventListener("mousedown", function (e) { e.preventDefault(); });
        row.addEventListener("click", function () { complete(i); });
        st.list.appendChild(row);
      });
      ta.setAttribute("aria-controls", listId);
      mark();
      say.say(found.length + (found.length === 1 ? " command" : " commands"));
    }
    var moveTimer = 0;
    function mark(spoken) {
      if (!st.list) return;
      st.list.querySelectorAll(".dl-cmd[id]").forEach(function (r, i) {
        r.setAttribute("aria-selected", i === st.chosen ? "true" : "false");
        if (i === st.chosen) {
          ta.setAttribute("aria-activedescendant", r.id);
          var top = r.offsetTop, bottom = top + r.offsetHeight, view = st.list;
          if (top < view.scrollTop) view.scrollTop = top - 3;
          else if (bottom > view.scrollTop + view.clientHeight) view.scrollTop = bottom - view.clientHeight + 3;
        }
      });
      if (spoken) {
        clearTimeout(moveTimer);
        moveTimer = setTimeout(function () {
          var c = st.items[st.chosen];
          if (c) say.say(c[0] + ", " + c[1] + ", " + (st.chosen + 1) + " of " + st.items.length);
        }, 150);
      }
    }
    function closeList() {
      if (!st.list) return;
      var gone = st.list;
      st.list = null;
      gone.classList.add("is-leaving");
      gone.setAttribute("aria-hidden", "true");
      setTimeout(function () { if (gone.parentNode) gone.parentNode.removeChild(gone); }, T.quick);
      ta.removeAttribute("aria-autocomplete");
      ta.removeAttribute("aria-controls");
      ta.removeAttribute("aria-activedescendant");
    }
    function complete(i) {
      var c = st.items[i];
      if (!c) return;
      ta.value = c[0] + " ";
      closeList();
      grow(); sync();
      ta.focus();
      ta.setSelectionRange(ta.value.length, ta.value.length);
    }

    // ---- sending: the words wait in the field, read-only, until they land
    var glyph = new Busy(function () { send.setAttribute("data-glyph", ""); }, function () { send.removeAttribute("data-glyph"); });
    function land(textSent) {
      var empty = log.querySelector(".dl-log__empty");
      if (empty) log.removeChild(empty);
      var msg = h("p", { "class": "dl-msg is-new", text: textSent });
      log.appendChild(msg);
      while (log.children.length > 6) log.removeChild(log.firstChild);
    }
    function doSend() {
      if (st.sending) return;
      var w = words();
      if (!w) return;
      stopListening(true);
      closeList();
      st.sending = true;
      ta.readOnly = true;
      send.setAttribute("aria-busy", "true");
      sync();
      if (line.spec && line.spec.tone === "wrong") line.set(null);
      glyph.start();
      mock(fail.take() ? null : ANSWER, function (ok) {
        glyph.end(function () {
          st.sending = false;
          send.removeAttribute("aria-busy");
          ta.readOnly = false;
          if (!ok) {
            line.set({ tone: "wrong", glyph: "alert", words: "Couldn't send" });
            say.say("Couldn't send. Message kept.");
            ta.setSelectionRange(ta.value.length, ta.value.length);
            sync();
            return;
          }
          var cmd = w.split(/\s/)[0].toLowerCase();
          if (cmd === "/clear") clearLog();
          else if (cmd !== "/help") land(w);
          // The words leave as the message lands: they fade over 120 ms while the box
          // shrinks on the spring, and the field takes input at once.
          var leaving = h("div", { "class": "dl-ta-leaving", "aria-hidden": "true", text: ta.value });
          leaving.scrollTop = ta.scrollTop;
          text.appendChild(leaving);
          setTimeout(function () { if (leaving.parentNode) leaving.parentNode.removeChild(leaving); }, T.quick);
          ta.value = "";
          grow(); sync();
          if (cmd !== "/clear") say.say("Sent");
        });
      });
    }
    function clearLog() {
      var kept = Array.prototype.slice.call(log.querySelectorAll(".dl-msg")).map(function (n) { return n.textContent; });
      Array.prototype.slice.call(log.children).forEach(function (n) { log.removeChild(n); });
      st.cleared = kept;
      line.set({ words: "Conversation cleared", hold: T.receipt, fresh: true, onExpire: function () { st.cleared = null; },
        action: { kind: "undo", text: "Undo", label: "Undo: restore the conversation", run: function () {
          var back = st.cleared || [];
          st.cleared = null;
          back.forEach(function (t) { log.appendChild(h("p", { "class": "dl-msg", text: t })); });
          line.set(null);
          ta.focus();
          say.say("Conversation restored");
        } } });
      say.say("Conversation cleared");
    }

    ta.addEventListener("input", function () {
      if (st.closedAt !== null && ta.value !== st.closedAt) st.closedAt = null;
      if (st.listening) stopListening(false);
      grow(); sync(); renderList();
    });
    ta.addEventListener("keydown", function (e) {
      if (box.hasAttribute("data-kbd-focus") === false && e.key === "Tab") { /* leaving by Tab */ }
      if (st.list && st.items.length) {
        if (e.key === "ArrowDown" || e.key === "ArrowUp") {
          e.preventDefault();
          st.chosen = clamp(st.chosen + (e.key === "ArrowDown" ? 1 : -1), 0, st.items.length - 1);
          mark(true); return;
        }
        if ((e.key === "Enter" && !e.shiftKey && !e.ctrlKey && !e.metaKey) || (e.key === "Tab" && !e.shiftKey)) {
          e.preventDefault(); complete(st.chosen); return;
        }
      }
      if (e.key === "Escape") {
        if (st.list) { e.preventDefault(); e.stopPropagation(); st.closedAt = ta.value; closeList(); return; }
        if (st.listening) { e.preventDefault(); stopListening(false); return; }
        return;
      }
      if (e.key === "Enter") {
        if (e.isComposing || e.keyCode === 229) return;
        if (e.ctrlKey || e.metaKey) { e.preventDefault(); if (!e.repeat) doSend(); return; }
        if (e.shiftKey) return;   // Shift + Enter adds a line
        if (mqTouchOnly.matches) return;   // on the phone, return adds a line and Send sends
        e.preventDefault();
        if (!e.repeat) doSend();
      }
    });
    send.addEventListener("click", function () {
      if (send.getAttribute("aria-disabled") === "true" || st.sending) return;
      doSend();
    });

    // Voice: a stand-in. Nothing listens; the words arrive one by one and it stops after a pause.
    function stopListening(quiet) {
      if (!st.listening) return;
      st.listening.forEach(clearTimeout);
      st.listening = null;
      voice.setAttribute("aria-pressed", "false");
      if (!quiet) say.say("Stopped listening");
    }
    voice.addEventListener("click", function () {
      if (st.listening) { stopListening(false); return; }
      var spoken = "Dim the den to 40%".split(" ");
      voice.setAttribute("aria-pressed", "true");
      say.say("Listening");
      st.listening = spoken.map(function (wd, i) {
        return setTimeout(function () {
          ta.value = (ta.value && !/\s$/.test(ta.value) ? ta.value + " " : ta.value) + wd;
          grow(); sync();
        }, 300 + i * 300);
      });
      st.listening.push(setTimeout(function () { stopListening(false); }, 3000));
    });

    listen(mqPhone, grow);
    grow();
    m.stage.appendChild(h("p", { "class": "dl-meta", text: "Enter sends to a mock; Shift + Enter adds a line. Type / for the command list." }));
  }

  // ------------------------------------------------------------ sensing: the mark

  // An authored room: a box drawn in white at the ladder's alphas, nothing more.
  function roomDrawing() {
    var s = svg("svg", { "class": "dl-scene__room", viewBox: "0 0 160 100", preserveAspectRatio: "xMidYMid slice", "aria-hidden": "true" });
    var dot = { fill: "none", stroke: "rgba(255,255,255,0.20)", "stroke-width": "0.35", "stroke-dasharray": "0.4 1.2", "stroke-linecap": "round" };
    function ln(d, a) { var p = svg("path", Object.assign({ d: d }, dot, a || {})); s.appendChild(p); }
    ln("M0 92 L40 64 L120 64 L160 92");
    ln("M40 64 L40 10 L120 10 L120 64");
    ln("M40 10 L18 0 M120 10 L142 0");
    ln("M52 64 L52 44 L84 44 L84 64", { stroke: "rgba(255,255,255,0.10)" });
    ln("M58 78 L102 78 L110 92 L50 92 Z", { stroke: "rgba(255,255,255,0.10)" });
    return s;
  }

  function demoMarkers(mount) {
    var m = mountStage(mount), say = m.say;
    var scene = h("div", { "class": "dl-scene" });
    var stillSrc = mount.getAttribute("data-still");
    if (stillSrc && sameOrigin(stillSrc)) scene.appendChild(h("img", { "class": "dl-scene__still", src: stillSrc, alt: "" }));
    else scene.appendChild(roomDrawing());
    m.stage.appendChild(scene);

    // The Presence Pro: a four-cornered hull (21 x 28) with a facing chevron. On the phone every
    // sensor is drawn as a 12 px square, and its button is 44 x 44.
    var W = 21, H = 28;
    var mark = h("button", { type: "button", "class": "dl-mark", "aria-label": "Presence Pro", "data-look": "rest" });
    var descId = uid("desc");
    mark.setAttribute("aria-describedby", descId);
    var pic = svg("svg", { width: "60", height: "70", viewBox: "-30 -35 60 70", "aria-hidden": "true" });
    var under = svg("path", { "class": "dl-mark__under" });
    var stroke = svg("path", { "class": "dl-mark__line" });
    var fullG = svg("g", { "class": "dl-mark__full" });
    var fullU = svg("path", { "class": "dl-mark__under" }), fullL = svg("path", { "class": "dl-mark__line" });
    fullG.appendChild(fullU); fullG.appendChild(fullL);
    var chevG = svg("g", { "class": "dl-mark__chev" });
    var chevU = svg("path", { "class": "dl-mark__under" }), chevL = svg("path", { "class": "dl-mark__line" });
    chevG.appendChild(chevU); chevG.appendChild(chevL);
    pic.appendChild(fullG); pic.appendChild(under); pic.appendChild(stroke); pic.appendChild(chevG);
    mark.appendChild(pic);
    mark.style.left = "50%"; mark.style.top = "46%";
    function geometry() {
      var small = phone();
      W = small ? 12 : 21; H = small ? 12 : 28;
      var hull = "M" + (-W / 2) + " " + (-H / 2) + " L" + (W / 2) + " " + (-H / 2) + " L" + (W / 2) + " " + (H / 2) + " L" + (-W / 2) + " " + (H / 2) + " Z";
      var chev = "M0 " + (H / 2 + 4) + " L0 " + (H / 2 + 16) + " M-3.5 " + (H / 2 + 12) + " L0 " + (H / 2 + 16) + " L3.5 " + (H / 2 + 12);
      [under, stroke, fullU, fullL].forEach(function (p) { p.setAttribute("d", hull); });
      [chevU, chevL].forEach(function (p) { p.setAttribute("d", chev); });
      // The button holds the hull and its chevron plus 4 px (44 x 44 on the phone).
      var bw = small ? 44 : W + 8, bh = small ? 44 : H + 16 + 8;
      var lift = 8;   // the hull's centre sits 8 above the button's, so the chevron fits below
      mark.style.width = bw + "px"; mark.style.height = bh + "px";
      pic.style.marginLeft = "-30px"; pic.style.marginTop = (-35 - lift) + "px";
    }
    geometry();
    var tag = h("div", { "class": "dl-tag", "aria-hidden": "true" }, [h("span", { "class": "dl-tag__name", text: "Presence Pro" }), h("span", { "class": "dl-tag__two", text: "Illustrative pulse" })]);
    var state = h("span", { "class": "dl-scene__state", "aria-hidden": "true", text: "Rest" });
    var sweep = h("div", { "class": "dl-sweep", "aria-hidden": "true" });
    scene.appendChild(sweep);
    scene.appendChild(mark);
    scene.appendChild(tag);
    scene.appendChild(state);
    scene.appendChild(h("span", { "class": "dl-vh", id: descId, text: "Plays an illustrative pulse" }));

    // Brackets at rest: each arm a quarter of its edge, 3 to 6 px; one dash pattern round the hull.
    function arms(full) {
      var e = [W, H, W, H];
      var a = e.map(function (l) { return full ? l / 2 : clamp(l / 4, 3, 6); });
      return [a[0], e[0] - 2 * a[0], a[0] + a[1], e[1] - 2 * a[1], a[1] + a[2], e[2] - 2 * a[2], a[2] + a[3], e[3] - 2 * a[3], a[3], 0]
        .map(function (n) { return Math.max(0, n).toFixed(2); }).join(" ");
    }
    function outline(full) {
      if (reduced()) {
        // Nothing grows: the brackets and the whole outline cross-fade.
        [under, stroke].forEach(function (p) { p.style.strokeDasharray = arms(false); p.style.opacity = full ? "0" : "1"; });
        fullG.style.opacity = full ? "1" : "0";
        return;
      }
      fullG.style.opacity = "0";
      [under, stroke].forEach(function (p) { p.style.strokeDasharray = arms(full); p.style.opacity = "1"; });
    }
    var LABEL = { rest: "Rest", hover: "Hover", pressed: "Pressed", focus: "Keyboard focus", playing: "Playing" };
    var st = { hover: false, focus: false, pressed: false, playing: false, nameUntil: 0 };
    var playTimer = 0, noteTimer = 0, armTimer = 0, dwellTimer = 0;
    function look() {
      var l = st.pressed && !st.playing ? "pressed" : st.playing ? "playing" : st.focus ? "focus" : st.hover ? "hover" : "rest";
      mark.setAttribute("data-look", l);
      outline(l !== "rest" || st.armed);
      var named = l !== "rest" || now() < st.nameUntil;
      tag.classList.toggle("is-shown", named);
      tag.classList.toggle("has-two", st.playing);
      state.textContent = LABEL[l];
      placeTag();
    }
    function placeTag() {
      var r = mark.getBoundingClientRect(), sr = scene.getBoundingClientRect();
      var cx = r.left + r.width / 2 - sr.left;
      var top = r.top - sr.top - 4 - 8;          // 8 above the button's focus ring
      if (st.pressed && st.touchY !== undefined) top = Math.min(top, st.touchY - sr.top - 46);   // lifted above the finger
      // Where the name would leave the room, it takes the next place: below the mark.
      var below = top - tag.offsetHeight < 4;
      tag.classList.toggle("is-below", below);
      if (below) top = r.bottom - sr.top + 4 + 8;
      tag.style.left = clamp(cx, tag.offsetWidth / 2 + 4, sr.width - tag.offsetWidth / 2 - 4) + "px";
      tag.style.top = top + "px";
    }
    // The pulse, drawn plainly so "Illustrative pulse" never shows over nothing: one band of the
    // sweep's blue spreading from the mark, added as light. Its clock is the library's: r(t) =
    // 1.28 t + 0.49 t² / (t + 0.62) m; while looping a wave every 1200 ms, each living 4750 ms (in
    // over 120, out over the last 580), the first at full strength and the later ones at 45%, as
    // no one is measured in this room. A stop fades everything drawn over 200 ms, ease-out, and a
    // new pulse starts a new first wave while the old ones fade. Under reduced motion nothing
    // travels: one still band, in and out on fade.base.
    var waves = [], sweepRaf = 0, sweepLoop = false, nextWave = 0;
    function radiusM(t) { return 1.28 * t + 0.49 * t * t / (t + 0.62); }
    function sweepGeometry() {
      var r = mark.getBoundingClientRect(), sr = scene.getBoundingClientRect();
      var cx = r.left + r.width / 2 - sr.left, cy = r.top + r.height / 2 - sr.top - 8;   // the hull's centre
      var far = Math.max(Math.hypot(cx, cy), Math.hypot(sr.width - cx, cy), Math.hypot(cx, sr.height - cy), Math.hypot(sr.width - cx, sr.height - cy));
      return { cx: cx, cy: cy, k: far / radiusM(3.27) };   // the wave leaves the room as Once ends
    }
    function addWave(strength) {
      var el = h("div", { "class": "dl-sweep__wave" });
      sweep.appendChild(el);
      waves.push({ el: el, t0: now(), strength: strength, fadeAt: 0, still: reduced() });
    }
    function fadeWaves() { var t = now(); waves.forEach(function (w) { if (!w.fadeAt) w.fadeAt = t; }); }
    function sweepFrame() {
      var t = now(), g = sweepGeometry();
      if (sweepLoop && !reduced() && t >= nextWave) { addWave(0.45); nextWave += 1200; }
      waves = waves.filter(function (w) {
        var age = t - w.t0, a, rPx;
        if (w.still) { a = Math.min(1, age / T.base); rPx = radiusM(2) * g.k; }
        else {
          if (age >= 4750) { w.el.parentNode.removeChild(w.el); return false; }
          a = Math.min(1, age / 120, (4750 - age) / 580);
          rPx = radiusM(age / 1000) * g.k;
        }
        if (w.fadeAt) {
          var p = Math.min(1, (t - w.fadeAt) / (w.still ? T.base : 200));
          a *= Math.pow(1 - p, 2);   // ease-out
          if (p >= 1) { w.el.parentNode.removeChild(w.el); return false; }
        }
        w.el.style.left = g.cx + "px"; w.el.style.top = g.cy + "px";
        w.el.style.width = w.el.style.height = (2 * rPx).toFixed(1) + "px";
        w.el.style.opacity = (a * w.strength).toFixed(3);
        return true;
      });
      sweepRaf = waves.length || sweepLoop ? requestAnimationFrame(sweepFrame) : 0;
    }
    function sweepStart(loop) {
      fadeWaves();
      sweepLoop = loop;
      addWave(1);
      nextWave = now() + 1200;
      if (!sweepRaf) sweepRaf = requestAnimationFrame(sweepFrame);
    }
    function sweepStop() { sweepLoop = false; fadeWaves(); if (!sweepRaf && waves.length) sweepRaf = requestAnimationFrame(sweepFrame); }

    // Hover and touch announce nothing; a key's pulse is announced once. This room has no one in it.
    function play(loop, announce) {
      st.playing = true; look();
      sweepStart(loop);
      if (announce) say.say("Presence Pro pulse, illustrative. Occupancy: clear.");
      clearTimeout(playTimer);
      // Once: one pulse from the Presence Pro, 3.47 s, then everything fades over 200 ms.
      if (!loop) playTimer = setTimeout(function () {
        sweepStop();
        playTimer = setTimeout(function () { st.playing = false; look(); }, 200);
      }, 3470);
    }
    function stop(announce) {
      if (!st.playing) return false;
      clearTimeout(playTimer);
      sweepStop();
      st.playing = false; look();
      if (announce) say.say("Pulse stopped.");
      return true;
    }
    // Mouse and pen: the outline and name at once; after 200 ms inside, the pulse loops until you leave.
    mark.addEventListener("pointerenter", function (e) {
      if (e.pointerType === "touch") return;
      st.hover = true; look();
      clearTimeout(dwellTimer);
      dwellTimer = setTimeout(function () { if (st.hover) play(true, false); }, T.dwell);
    });
    mark.addEventListener("pointerleave", function (e) {
      if (e.pointerType === "touch") return;
      clearTimeout(dwellTimer);
      st.hover = false;
      stop(false);
      look();
    });
    mark.addEventListener("pointerdown", function (e) {
      if (e.pointerType === "mouse") { e.preventDefault(); return; }   // a mouse never moves focus here: hovering is the action
      if (e.pointerType !== "touch") return;
      e.preventDefault();
      st.pressed = true; st.armed = true; st.touchY = e.clientY; st.downAt = now();
      mark.classList.add("is-arming");
      look();
      clearTimeout(armTimer);
      // Held to 420 ms: the pulse loops while the finger stays down.
      armTimer = setTimeout(function () { mark.classList.remove("is-arming"); if (st.pressed) play(true, false); }, T.arm);
    });
    function lift(tapped) {
      if (!st.pressed) return;
      var held = now() - st.downAt;
      st.pressed = false; st.armed = false;
      mark.classList.remove("is-arming");
      clearTimeout(armTimer);
      if (tapped && held < T.arm) {
        st.nameUntil = now() + T.note;   // a tap: one pulse, and the name stays 4 s
        clearTimeout(noteTimer);
        noteTimer = setTimeout(look, T.note + 20);
        play(false, false);
      } else { stop(false); look(); }   // lifted after the hold, or cancelled: the pulse stops
    }
    mark.addEventListener("pointerup", function (e) { if (e.pointerType === "touch") lift(true); });
    mark.addEventListener("pointercancel", function () { lift(false); });
    mark.addEventListener("contextmenu", function (e) { e.preventDefault(); });
    mark.addEventListener("focus", function () { st.focus = mark.matches(":focus-visible"); look(); });
    mark.addEventListener("blur", function () { st.focus = false; look(); });
    mark.addEventListener("keydown", function (e) {
      if (e.key === "Escape") {
        // Esc stops a playing pulse and is consumed; focus stays on the mark. With nothing
        // playing it is not handled here and goes on down the page's Escape ladder.
        if (stop(true)) e.preventDefault();
        return;
      }
      if ((e.key === "Enter" || e.key === " ") && !e.repeat) { e.preventDefault(); st.focus = true; play(false, true); }
    });
    window.addEventListener("resize", placeTag);
    listen(mqPhone, function () { geometry(); look(); });
    look();
  }

  function sameOrigin(src) {
    try { return new URL(src, location.href).origin === location.origin; } catch (err) { return false; }
  }

  // ------------------------------------------------------------ sensing: the pulse stills

  function demoPulse(mount) {
    var frames = (mount.getAttribute("data-frames") || "").split(",").map(function (s) { return s.trim(); }).filter(Boolean);
    if (!frames.length || !frames.every(sameOrigin)) return;   // no stills yet: the fallback stays
    var times = (mount.getAttribute("data-times") || "").split(",").map(function (s) { return Number(s.trim()); });
    if (times.length !== frames.length || times.some(function (t) { return !isFinite(t); })) times = frames.map(function (f, i) { return i * 120; });
    var end = Number(mount.getAttribute("data-end")) || times[times.length - 1] + 400;
    var still = mount.getAttribute("data-still");
    if (!still || !sameOrigin(still)) still = frames[Math.floor(frames.length / 2)];
    var name = mount.getAttribute("data-name");
    var alt = mount.getAttribute("data-alt") || "Stills of an illustrative radar pulse.";

    var m = mountStage(mount), say = m.say, descId = uid("desc");
    // The button's label names it and data-alt describes the stills once (aria-describedby);
    // each still keeps a short alt of its own, so no image on the page is without one.
    var player = h("button", { type: "button", "class": "dl-player", "aria-label": (name ? name + ": " : "") + "play the illustrative pulse once",
      "aria-describedby": descId });
    var imgs = frames.map(function (src, k) {
      return h("img", { src: src, alt: "Illustrative pulse, still " + (k + 1) + " of " + frames.length, decoding: "async" });
    });
    var stillImg = h("img", { src: still, alt: "Illustrative pulse, the still shown under reduced motion", decoding: "async" });
    imgs.forEach(function (i) { player.appendChild(i); });
    player.appendChild(stillImg);
    var tag = h("div", { "class": "dl-tag is-shown has-two", "aria-hidden": "true" },
      [name ? h("span", { "class": "dl-tag__name", text: name }) : null, h("span", { "class": "dl-tag__two", text: "Illustrative pulse" })]);
    player.appendChild(tag);
    player.appendChild(h("span", { "class": "dl-vh", id: descId, text: alt }));
    m.stage.appendChild(player);

    var shownImg = null, raf = 0, t0 = 0, loop = false, dwell = 0;
    function show(img) {
      if (shownImg === img) return;
      if (shownImg) shownImg.classList.remove("is-shown");
      shownImg = img;
      if (img) { img.classList.remove("is-leaving"); img.classList.add("is-shown"); }
    }
    function rest() { show(reduced() ? stillImg : imgs[0]); }
    // The pulse ends, or is stopped: back to the first frame, the last one fading out.
    function finish() {
      cancelAnimationFrame(raf); raf = 0; loop = false;
      var last = shownImg;
      rest();
      if (last && last !== shownImg) { last.classList.add("is-leaving"); setTimeout(function () { last.classList.remove("is-leaving"); }, T.base); }
    }
    function tick() {
      var t = now() - t0;
      if (t >= end) {
        if (loop) { t0 = now(); t = 0; }
        else { finish(); return; }
      }
      var i = 0;
      while (i + 1 < times.length && times[i + 1] <= t) i += 1;
      show(imgs[i]);
      raf = requestAnimationFrame(tick);
    }
    function start(looping) {
      loop = looping;
      if (reduced()) { show(stillImg); say.say((name ? name + " pulse" : "Pulse") + ", illustrative."); return; }   // nothing travels: one still
      t0 = now();
      if (!raf) raf = requestAnimationFrame(tick);
      say.say((name ? name + " pulse" : "Pulse") + ", illustrative.");
    }
    function stopLoop() { loop = false; }
    player.addEventListener("pointerenter", function (e) {
      if (e.pointerType === "touch") return;
      clearTimeout(dwell);
      dwell = setTimeout(function () { start(true); }, T.dwell);   // hover for 200 ms: loop
    });
    player.addEventListener("pointerleave", function (e) { if (e.pointerType !== "touch") { clearTimeout(dwell); stopLoop(); } });
    player.addEventListener("click", function (e) {
      if (e.pointerType === "mouse" && loop) { start(true); return; }   // a click while looping restarts it
      start(false);   // tap, Enter or Space: once
    });
    // Esc stops a playing pulse and is consumed; focus stays on the player. With nothing
    // playing it is not handled here and goes on down the page's Escape ladder.
    player.addEventListener("keydown", function (e) {
      if (e.key !== "Escape" || !raf) return;
      e.preventDefault();
      finish();
      say.say("Pulse stopped.");
    });
    listen(mqReduce, rest);
    rest();
  }

  // ------------------------------------------------------------ mount

  var DEMOS = {
    slider: demoSlider, "switch": demoSwitch, segmented: demoSegmented, button: demoButton, choices: demoChoices,
    "text-field": demoTextField, receipt: demoReceipt, pulse: demoPulse, markers: demoMarkers
  };
  mounts.forEach(function (mount) {
    var fn = DEMOS[mount.getAttribute("data-demo")];
    if (!fn) return;
    try { fn(mount); } catch (err) {
      // A demo that cannot start leaves its fallback sentence in place.
      mount.removeAttribute("data-state");
      var stage = mount.querySelector(".dl-stage");
      if (stage) stage.parentNode.removeChild(stage);
      if (window.console && console.warn) console.warn("component-library demo " + mount.getAttribute("data-demo") + ": " + err.message);
    }
  });
})();
