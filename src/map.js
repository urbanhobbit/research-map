// research-map: draws the map that build.py lays out. build.py puts the data and the styles into this
// file (the two placeholders below) and writes the result to site/research-map.js.
// Each theme is a bubble and each paper a dot (filled: published; hollow: working paper). Pointing at a
// dot shows its title and the papers it is linked to; clicking it opens a card. Clicking a bubble or a
// theme name shows only that theme. Map / Timeline switches the view. On phones the map becomes a list.
(function () {
  var D = /*DATA*/null, CSS = /*CSS*/"";
  if (!D) return;
  var script = document.currentScript;
  // images sit next to this file, wherever the page that shows the map is
  var here = script && script.src ? script.src.replace(/[^\/]*([?#].*)?$/, "") : "";

  // the map goes into the first empty <div data-research-map></div> on the page; without one, where
  // this script sits in the page, or at the end of the page if the script sits in <head>
  var draw = function (box) {
    box.dataset.rmapDone = "1";
    box.classList.add("rmap");
    if (!document.getElementById("rmap-style")) {
      var st = document.createElement("style");
      st.id = "rmap-style"; st.textContent = CSS;
      document.head.appendChild(st);
    }

    var T = D.themes, W = D.W, H = D.H, R = 8, NS = "http://www.w3.org/2000/svg";
    var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
    var safeUrl = function (u) {  // only web, mail and same-site addresses
      if (!u) return "";
      try { var p = new URL(u, location.href).protocol; } catch (e) { return ""; }
      return p === "http:" || p === "https:" || p === "mailto:" ? u : "";
    };
    var el = function (tag, attrs, parent) {
      var e = document.createElementNS(NS, tag);
      for (var k in attrs) e.setAttribute(k, attrs[k]);
      if (parent) parent.appendChild(e);
      return e;
    };
    var short = function (t) { return t.split(/[:?]/)[0]; };

    var count = T.map(function () { return 0; });
    var P = D.papers.map(function (f) {
      count[f.th]++;
      return { f: f, theme: f.th, m: f.m, tm: f.tm, x: f.m[0], y: f.m[1], nb: {} };
    });

    box.innerHTML =
      '<div class="rmap-wrap"><svg class="rmap-svg" viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="Map of ' + P.length + ' papers, grouped by theme"></svg>' +
      '<div class="rmap-pop" role="dialog" aria-label="Paper details" hidden></div></div>' +
      '<p class="rmap-key"><span class="rmap-k"><i class="rmap-dot"></i>Published <i class="rmap-dot rmap-hollow"></i>Working paper</span>' +
      '<span class="rmap-views"><a href="#" data-mv="map" class="rmap-on">Map</a> \u00b7 <a href="#" data-mv="time">Timeline</a></span></p>' +
      '<div class="rmap-grid"></div><div class="rmap-list"></div>';
    var svg = box.querySelector("svg"), pop = box.querySelector(".rmap-pop"), wrap = box.querySelector(".rmap-wrap");
    svg.style.maxWidth = Math.round(W * 1.3) + "px";  // a small map is not blown up past 1.3 times its size

    var byLine = function (f) {
      return f.a.map(function (a) { return a === D.owner ? "<b>" + esc(a) + "</b>" : esc(a); }).join(", ");
    };
    var yearOf = function (f) { return f.y && f.v.toLowerCase().indexOf(String(f.y).toLowerCase()) < 0 ? (f.v ? ", " : "") + esc(f.y) : ""; };

    // phones: one bubble per theme, sized by its number of papers; a tap lists that theme's papers below
    var grid = box.querySelector(".rmap-grid"), list = box.querySelector(".rmap-list"), big = Math.max.apply(null, count), shown = null;
    T.forEach(function (t, k) {
      var d = Math.round(78 * Math.sqrt(count[k] / big));
      var b = document.createElement("button");
      b.type = "button";
      b.style.setProperty("--c", t.color);
      b.innerHTML = '<span class="rmap-b" style="width:' + d + "px;height:" + d + 'px"><b>' + count[k] + "</b></span>" +
                    '<span class="rmap-nm">' + esc(t.name) + "</span>";
      b.addEventListener("click", function () {
        shown = shown === k ? null : k;
        grid.querySelectorAll("button").forEach(function (x, j) { x.classList.toggle("rmap-on", j === shown); });
        list.innerHTML = shown === null ? "" : '<h3 style="color:' + esc(t.color) + '">' + esc(t.name) + "</h3>" +
          P.filter(function (p) { return p.theme === k; }).map(function (p) {
            var f = p.f, u = safeUrl(f.u);
            return '<p class="rmap-item">' + (u ? '<a href="' + esc(u) + '">' + esc(f.t) + "</a>" : "<b>" + esc(f.t) + "</b>") +
                   '<br><span class="rmap-au">' + byLine(f) + '</span><br><span class="rmap-ve"><em>' + esc(f.v) + "</em>" + yearOf(f) +
                   (f.w && !/working/i.test(f.v) ? " \u00b7 working paper" : "") + "</span></p>";
          }).join("");
      });
      grid.appendChild(b);
    });

    // timeline scaffolding: a lane per theme, names in the left margin, years along the bottom
    var A = D.axis, span = Math.max(A.y1 - A.y0, 1);
    var xOf = function (y) { return A.y1 > A.y0 ? A.left + (y - A.y0) / span * (W - A.left - A.right) : (A.left + W - A.right) / 2; };
    var axis = el("g", { class: "rmap-axis" }, svg);
    T.forEach(function (t, i) {
      el("line", { x1: 8, x2: W - 8, y1: A.top + i * A.lane, y2: A.top + i * A.lane }, axis);
      el("text", { x: A.left - 30, y: A.top + (i + .5) * A.lane + 8, style: "fill:" + t.color, class: "rmap-lane" }, axis).textContent = t.name;
    });
    el("line", { x1: 8, x2: W - 8, y1: A.top + T.length * A.lane, y2: A.top + T.length * A.lane }, axis);
    var every = span > 12 ? 2 : 1;
    for (var y = A.y0; y <= A.y1; y++) if ((y - A.y0) % every === 0 || y === A.y1) el("text", { x: xOf(y), y: H - 18, class: "rmap-year" }, axis).textContent = y;

    var haloG = el("g", { class: "rmap-halos" }, svg), bandG = el("g", { class: "rmap-bands" }, svg);
    var linkG = el("g", {}, svg), labelG = el("g", {}, svg), nodeG = el("g", {}, svg), hoverG = el("g", {}, svg);

    // touch screens: a dot is smaller than a fingertip, so a tap opens the nearest dot within reach, and
    // the fake hover a browser sends after a tap is ignored
    var lastTouch = 0, touchy = navigator.maxTouchPoints > 0;
    document.addEventListener("touchstart", function () { lastTouch = Date.now(); }, { passive: true, capture: true });
    var fromTouch = function () { return Date.now() - lastTouch < 900; };
    var tapNearest = function (ev) {
      var m = svg.getScreenCTM(); if (!m) return false;
      var pt = new DOMPoint(ev.clientX, ev.clientY).matrixTransform(m.inverse());
      var best = -1, bd = (R * 3.2) * (R * 3.2);
      P.forEach(function (p, j) { var dx = p.x - pt.x, dy = p.y - pt.y, d = dx * dx + dy * dy; if (d < bd) { bd = d; best = j; } });
      if (best < 0) return false;
      if (pinned === best) closePop(); else openPop(best);
      return true;
    };

    // a click on a bubble or a theme name shows only that theme; a second click shows all again
    var themeOn = null;
    var showTheme = function (k) {
      closePop();
      themeOn = themeOn === k ? null : k;
      svg.classList.toggle("rmap-dim", themeOn !== null);
      P.forEach(function (p) { p.g.classList.toggle("rmap-on", p.theme === themeOn); });
      labels.forEach(function (e, j) { e.classList.toggle("rmap-on", j === themeOn); });
    };
    D.halos.forEach(function (h, k) {
      var c = el("circle", { class: "rmap-halo", cx: h.x, cy: h.y, r: h.r, style: "fill:" + T[k].color }, haloG);
      el("title", {}, c).textContent = T[k].name + ": " + count[k] + (count[k] === 1 ? " paper" : " papers");
      c.addEventListener("click", function (ev) {
        ev.stopPropagation();
        if (touchy && fromTouch() && tapNearest(ev)) return;
        showTheme(k);
      });
    });
    // one soft band per pair of linked themes, thicker for more links; paper-to-paper lines show only for
    // the paper you point at
    var pair = {};
    D.links.forEach(function (l) {
      var a = P[l[0]], b = P[l[1]];
      if (a.theme === b.theme) return;
      var k = Math.min(a.theme, b.theme) + "-" + Math.max(a.theme, b.theme);
      pair[k] = (pair[k] || 0) + 1;
    });
    Object.keys(pair).forEach(function (k) {
      var ab = k.split("-").map(Number), h1 = D.halos[ab[0]], h2 = D.halos[ab[1]];
      var dx = h2.x - h1.x, dy = h2.y - h1.y, d = Math.sqrt(dx * dx + dy * dy) || 1, ux = dx / d, uy = dy / d;
      var x1 = h1.x + ux * h1.r, y1 = h1.y + uy * h1.r, x2 = h2.x - ux * h2.r, y2 = h2.y - uy * h2.r;
      var bend = 0.12 * (d - h1.r - h2.r), cx = (x1 + x2) / 2 - uy * bend, cy = (y1 + y2) / 2 + ux * bend;
      el("path", { class: "rmap-band", d: "M" + x1 + "," + y1 + " Q" + cx + "," + cy + " " + x2 + "," + y2,
                   "stroke-width": Math.min(1 + 1.1 * pair[k], 14) }, bandG);
    });
    var labels = T.map(function (t, k) {
      var lb = D.labels[k], lines = lb.lines || [t.name], size = lb.size || 13.5, an = lb.anchor || "middle";
      var wd = Math.max.apply(null, lines.map(function (s) { return s.length; })) * size * 0.56;
      var lo = an === "start" ? 6 : an === "end" ? wd + 6 : wd / 2 + 6, hi = an === "start" ? W - wd - 6 : an === "end" ? W - 6 : W - wd / 2 - 6;
      var x = Math.min(Math.max(lb.x, lo), hi);
      var e = el("text", { class: "rmap-label", x: x, y: lb.y, style: "fill:" + t.color }, labelG);
      e.style.fontSize = size + "px";
      e.style.textAnchor = an;
      lines.forEach(function (s, i) { el("tspan", { x: x, dy: i ? size * 1.15 : 0 }, e).textContent = s; });
      e.addEventListener("click", function (ev) { ev.stopPropagation(); showTheme(k); });
      return e;
    });

    var pinned = null, links = [];
    P.forEach(function (p, i) {
      var c = T[p.theme].color;
      var g = el("g", { class: "rmap-node", transform: "translate(" + p.x + "," + p.y + ")", tabindex: 0, role: "button",
                        "aria-label": p.f.t + (p.f.y ? " (" + p.f.y + ")" : "") }, nodeG);
      el("circle", { r: R, style: "fill:" + (p.f.w ? "#fff" : c) + ";stroke:" + c }, g);  // inline, so the host page's CSS cannot recolor it
      // hover: the title at once; the card only on a click or tap
      g.addEventListener("mouseenter", function () {
        if (fromTouch()) return;
        if (pinned === null && themeOn === null) focus(i); else hoverLabel(p);
        nudge(i);
      });
      g.addEventListener("mouseleave", function () {
        if (fromTouch()) return;
        nudge(null);
        if (pinned === null && themeOn === null) unfocus(); else hoverG.textContent = "";
      });
      var toggle = function () { if (pinned === i) closePop(); else openPop(i); };
      g.addEventListener("click", function (ev) { ev.stopPropagation(); toggle(); });
      g.addEventListener("keydown", function (ev) { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); toggle(); } });
      p.g = g;
    });
    svg.addEventListener("click", function (ev) {
      if (touchy && fromTouch() && tapNearest(ev)) return;
      if (pinned !== null) closePop(); else if (themeOn !== null) showTheme(themeOn);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key !== "Escape") return;
      if (pinned !== null) closePop(); else if (themeOn !== null) showTheme(themeOn);
    });
    document.addEventListener("click", function (e) { if (pinned !== null && !box.contains(e.target)) closePop(); });

    D.links.forEach(function (l) {
      var a = l[0], b = l[1];
      var e = el("line", { class: "rmap-link", "stroke-width": 0.6 + 5 * l[2] }, linkG);
      P[a].nb[b] = l[3]; P[b].nb[a] = l[3];
      links.push({ a: a, b: b, e: e });
    });
    var place = function () {
      P.forEach(function (p) { p.g.setAttribute("transform", "translate(" + (p.x + p.dx) + "," + (p.y + p.dy) + ")"); });
      links.forEach(function (l) {
        var a = P[l.a], b = P[l.b];
        l.e.setAttribute("x1", a.x + a.dx); l.e.setAttribute("y1", a.y + a.dy);
        l.e.setAttribute("x2", b.x + b.dx); l.e.setAttribute("y2", b.y + b.dy);
      });
    };

    // the dots drift a little away from the pointer as it moves through them; a hovered dot grows and its
    // neighbours step aside; all settle back when the pointer leaves
    var GROW = 1.6, PUSH = 9, REACH = 46, DRIFT = 5, FIELD = 60, hot = null;
    var still = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
    P.forEach(function (p) { p.dx = p.dy = p.tx = p.ty = 0; });
    var easing = false;
    var ease = function () {
      var moving = false;
      P.forEach(function (p) {
        p.dx += (p.tx - p.dx) * 0.14; p.dy += (p.ty - p.dy) * 0.14;
        if (Math.abs(p.tx - p.dx) > 0.05 || Math.abs(p.ty - p.dy) > 0.05) moving = true; else { p.dx = p.tx; p.dy = p.ty; }
      });
      place();
      easing = moving;
      if (moving) requestAnimationFrame(ease);
    };
    var kick = function () { if (!easing) { easing = true; requestAnimationFrame(ease); } };
    // a dot drifts away from the pointer, most at a third of FIELD and not at all right under it, so a dot
    // never slips away from the pointer that reaches for it
    var drift = function (mx, my) {
      if (still || hot !== null) return;
      P.forEach(function (q) {
        q.tx = q.ty = 0;
        if (mx === null) return;
        var ex = q.x - mx, ey = q.y - my, d = Math.sqrt(ex * ex + ey * ey) || 1;
        if (d >= FIELD) return;
        var u = d / FIELD, f = DRIFT * 6.75 * u * (1 - u) * (1 - u);
        q.tx = ex / d * f; q.ty = ey / d * f;
      });
      kick();
    };
    svg.addEventListener("mousemove", function (ev) {
      var m = svg.getScreenCTM();
      if (!m) return;
      var pt = new DOMPoint(ev.clientX, ev.clientY).matrixTransform(m.inverse());
      drift(pt.x, pt.y);
    });
    svg.addEventListener("mouseleave", function () { drift(null, null); });
    var nudge = function (i) {
      hot = i;
      P.forEach(function (q, j) {
        q.g.classList.toggle("rmap-hot", j === i);
        q.tx = q.ty = 0;
        if (i === null || j === i || still) return;
        var ex = q.x - P[i].x, ey = q.y - P[i].y, d = Math.sqrt(ex * ex + ey * ey) || 1;
        if (d >= REACH) return;
        var f = PUSH * (1 - d / REACH) * (1 - d / REACH) + (d < R * GROW + R ? R * GROW + R + 2 - d : 0);
        q.tx = ex / d * f; q.ty = ey / d * f;
      });
      kick();
    };

    var hoverLabel = function (p) {
      hoverG.textContent = "";
      var s = p.f.h || short(p.f.t);  // a long title's short handle (papers.yaml, handle:)
      var t = el("text", { class: "rmap-hover", x: p.x, y: p.y - R * GROW - 5,
                           "text-anchor": p.x > W - 170 ? "end" : p.x < 170 ? "start" : "middle" }, hoverG);
      t.textContent = s.length > 60 ? s.slice(0, 58) + "\u2026" : s;
    };
    var focus = function (i) {
      var p = P[i];
      svg.classList.add("rmap-dim");
      P.forEach(function (q, j) { q.g.classList.toggle("rmap-on", j === i || p.nb[j] !== undefined); });
      links.forEach(function (l) { l.e.classList.toggle("rmap-on", l.a === i || l.b === i); });
      hoverLabel(p);
    };
    var unfocus = function () {
      hoverG.textContent = "";
      svg.classList.remove("rmap-dim");
      P.forEach(function (p) { p.g.classList.remove("rmap-on"); });
      links.forEach(function (l) { l.e.classList.remove("rmap-on"); });
    };

    // the card: opens beside the dot, inside the map's box, never over the dot
    var openPop = function (i) {
      var p = P[i], f = p.f, th = T[p.theme], u = safeUrl(f.u), img = safeUrl(f.f);
      if (themeOn !== null) { themeOn = null; labels.forEach(function (e) { e.classList.remove("rmap-on"); }); }
      pinned = i; focus(i);
      pop.innerHTML =
        '<button type="button" class="rmap-x" aria-label="Close">\u00d7</button>' +
        '<div class="rmap-head">' + (img ? '<img src="' + esc(/^(https?:|\/)/i.test(img) ? img : here + img) + '" alt="">' : "") +
        '<div><span class="rmap-tag" style="color:' + esc(th.color) + '">' + esc(th.name) + "</span>" +
        (u ? '<a class="rmap-t" href="' + esc(u) + '" target="_blank" rel="noopener">' + esc(f.t) + "</a>" : '<span class="rmap-t">' + esc(f.t) + "</span>") +
        '<div class="rmap-au">' + byLine(f) + '</div><div class="rmap-ve"><em>' + esc(f.v) + "</em>" + yearOf(f) + "</div></div></div>" +
        (f.s ? '<p class="rmap-s">' + esc(f.s) + "</p>" : f.ab ? '<p class="rmap-ab">' + esc(f.ab) + "</p>" : "") +
        (u ? '<p class="rmap-go"><a href="' + esc(u) + '" target="_blank" rel="noopener">Read the paper \u2197</a></p>' : "");
      pop.hidden = false;
      pop.querySelector(".rmap-x").addEventListener("click", function (e) { e.stopPropagation(); closePop(); });
      placePop(p);
    };
    pop.addEventListener("click", function (e) { e.stopPropagation(); });
    var placePop = function (p) {
      var r = svg.getBoundingClientRect(), w = wrap.getBoundingClientRect(), k = r.width / W;
      var x = r.left - w.left + (p.x + p.dx) * k, y = r.top - w.top + (p.y + p.dy) * k, pw = pop.offsetWidth, ph = pop.offsetHeight, gap = R * k + 14;
      // beside the dot if a side has room; otherwise above or below it
      var side = x + gap + pw <= w.width ? x + gap : x - gap - pw >= 0 ? x - gap - pw : null, top;
      if (side !== null) top = Math.max(0, Math.min(y - 40, w.height - ph));
      else {
        side = Math.max(0, Math.min(x - pw / 2, w.width - pw));
        var dn = y + R * GROW * k + 10, up = y - (R * GROW * k + 24) - ph;
        top = dn + ph <= w.height || up < 0 && w.height - y >= y ? dn : up;
      }
      pop.style.left = side + "px";
      pop.style.top = top + "px";
    };
    var closePop = function () { pinned = null; pop.hidden = true; unfocus(); };

    // Map / Timeline
    var animate = function (to) {
      var from = P.map(function (p) { return [p.x, p.y]; }), t0 = performance.now(), dur = still ? 1 : 650;
      var step = function (now) {
        var u = Math.min(1, (now - t0) / dur), e = u < .5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2;
        P.forEach(function (p, i) { p.x = from[i][0] + (to[i][0] - from[i][0]) * e; p.y = from[i][1] + (to[i][1] - from[i][1]) * e; });
        place();
        if (u < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    };
    box.querySelectorAll("[data-mv]").forEach(function (a) {
      a.addEventListener("click", function (e) {
        e.preventDefault();
        box.querySelectorAll("[data-mv]").forEach(function (b) { b.classList.toggle("rmap-on", b === a); });
        closePop(); nudge(null);
        if (themeOn !== null) showTheme(themeOn);
        var time = a.dataset.mv === "time";
        svg.classList.toggle("rmap-time", time);
        animate(P.map(function (p) { return time ? p.tm : p.m; }));
      });
    });
    place();
  };
  var slot = function () {
    var s = document.querySelectorAll("[data-research-map]");
    for (var i = 0; i < s.length; i++) if (!s[i].dataset.rmapDone) return s[i];
    return null;
  };
  if (script && document.body && document.body.contains(script)) {
    var b = slot();
    if (!b) { b = document.createElement("div"); script.parentNode.insertBefore(b, script); }
    draw(b);
  } else {
    var later = function () {
      var b = slot();
      if (!b) { b = document.createElement("div"); document.body.appendChild(b); }
      draw(b);
    };
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", later); else later();
  }
})();
