    // layout: partition, from Jonathan Libgober's research map (https://jonlib.com), used with his
    // permission. The papers fill one oval, one cell each, with the paper's name written in its cell. The
    // borders are those of a cheap-talk equilibrium: each point of the oval belongs to the nearest paper, and
    // each paper sits at the average of its own cell. region, clip, cell, centroid, respond, solve and typeset
    // are his; do not adjust cells by hand, or the borders stop being an equilibrium.
    // Pointing at a cell leaves only that paper and the ones it is linked to; its details show under the map.
    // With open: themes the reader starts from the themes, each the area its papers cover, and a click opens
    // one theme: the same drawing with that theme's papers alone, a sketch above each name (sketch: in
    // papers.yaml). partition() draws one map: all papers; or, given openTheme, all papers merged into their
    // themes (only is null), or the papers of theme number only.
    // This file uses D, el, safeUrl and here from map.js, and nothing else of it.
    var partition = function (host, only, openTheme) {
      if (D.open === "themes" && !openTheme) return themesFirst(host);
      if (only === undefined) only = null;
      var coarse = !!openTheme && only === null, single = only !== null;
      var T = D.themes, NS = "http://www.w3.org/2000/svg", uid = "rmap" + Math.random().toString(36).slice(2, 8);
      var GAP = { strand: 20, theme: 12, paper: 4 }, INK = "#1f2a30", LIGHT = "#ffffff";
      var mk = function (tag, cls, txt, up) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; if (up) up.appendChild(e); return e; };
      var root = mk("div", "rmap-part", null, host);
      // every paper at once: no wider than the names need, about 820 px for 21 papers, more for a longer list
      if (!openTheme) root.style.maxWidth = Math.round(Math.max(640, 820 * Math.sqrt(D.papers.length / 21))) + "px";
      var top = mk("div", "rmap-edge", null, root);
      var svg = el("svg", { class: "rmap-cells", role: "group", "aria-label": single ? T[only].name + ": one cell for each paper" : "Map of " + D.papers.length + " papers, " + (coarse ? "one area for each theme" : "one cell each, grouped by theme") }, root);
      var bottom = mk("div", "rmap-edge", null, root);
      var below = mk("div", "rmap-below", null, root); below.setAttribute("aria-live", "polite");

      // colors as #rrggbb, whatever way themes.yaml wrote them
      var cx = document.createElement("canvas").getContext("2d");
      var hex = function (c) { cx.fillStyle = "#777777"; cx.fillStyle = c; return /^#[0-9a-f]{6}$/i.test(cx.fillStyle) ? cx.fillStyle : "#777777"; };
      var rgb = function (c) { return [1, 3, 5].map(function (i) { return parseInt(c.slice(i, i + 2), 16); }); };
      var mix = function (a, b, t) { b = rgb(b); return "#" + rgb(a).map(function (v, i) { return ("0" + Math.round(v + (b[i] - v) * t).toString(16)).slice(-2); }).join(""); };
      var lum = function (c) { return rgb(c).map(function (v) { v /= 255; return v <= 0.04 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }).reduce(function (s, v, i) { return s + v * [0.2126, 0.7152, 0.0722][i]; }, 0); };
      var ink = function (c) { return (lum(LIGHT) + 0.05) / (lum(c) + 0.05) > (lum(c) + 0.05) / (lum(INK) + 0.05) ? LIGHT : INK; };
      var color = T.map(function (t) { return hex(t.color); });
      var pale = function (k) { return mix(color[k], "#ffffff", 0.8); };

      // D.columns: the themes in columns of one or two (one above the other); D.strands: names over columns
      var COLS = single ? [[only]] : D.columns, spot = {};
      COLS.forEach(function (c, i) { c.forEach(function (k, j) { spot[k] = { col: i, row: j, of: c.length }; }); });
      var strandOf = function (k) { var s = -1; if (!single) (D.strands || []).forEach(function (d, i) { if (d.cols.indexOf(spot[k].col) >= 0) s = i; }); return s; };
      // P: the papers drawn here (i: number here, g: number in D.papers); at: from the second to the first
      var P = [], at = {};
      D.papers.forEach(function (f, g) {
        if (single && f.th !== only) return;
        at[g] = P.length;
        P.push({ i: P.length, g: g, f: f, k: f.th, s: strandOf(f.th), status: f.rr ? "rr" : f.w ? "wp" : "pub" });
      });
      var N = P.length, LINKS = D.links.filter(function (l) { return at[l[0]] !== undefined && at[l[1]] !== undefined; })
        .map(function (l) { return [at[l[0]], at[l[1]], l[2], l[3]]; });
      var kin = P.map(function () { return {}; });
      LINKS.forEach(function (l) { kin[l[0]][l[1]] = kin[l[1]][l[0]] = { s: l[2], why: l[3] }; });
      T.forEach(function (t, k) {  // each published paper gets its own shade of its theme's color
        var own = P.filter(function (p) { return p.k === k && p.status === "pub"; });
        var deep = mix(color[k], "#000000", 0.09), lighter = 0.14;
        // no lighter than keeps the words in one color across the theme
        while (lighter > 0 && ink(mix(color[k], "#ffffff", lighter)) !== ink(color[k])) lighter -= 0.02;
        var soft = mix(color[k], "#ffffff", Math.max(0, lighter));
        own.forEach(function (p, n) { p.shade = own.length > 1 ? mix(deep, soft, n / (own.length - 1)) : color[k]; });
      });

      // --- geometry
      var W = 0, H = 0, tall = false, pts = [], omega = [];
      var region = function (inset, n) {  // a superellipse: the textbook oval, squared off
        var a = W / 2 - inset, b = H / 2 - inset, m = 2 / (tall ? 6 : 4.2), out = [];
        for (var i = 0; i < n; i++) {
          var u = i / n * 2 * Math.PI, c = Math.cos(u), s = Math.sin(u);
          out.push([W / 2 + a * Math.sign(c) * Math.pow(Math.abs(c), m), H / 2 + b * Math.sign(s) * Math.pow(Math.abs(s), m)]);
        }
        return out;
      };
      var clip = function (poly, nx, ny, c) {  // keep the side where n.x <= c
        var out = [];
        for (var i = 0; i < poly.length; i++) {
          var p = poly[i], q = poly[(i + 1) % poly.length], dp = p[0] * nx + p[1] * ny - c, dq = q[0] * nx + q[1] * ny - c;
          if (dp <= 0) out.push(p);
          if (dp * dq < 0) { var r = dp / (dp - dq); out.push([p[0] + r * (q[0] - p[0]), p[1] + r * (q[1] - p[1])]); }
        }
        return out;
      };
      var cell = function (i, xs, gap, from) {  // points nearer to i than to any other paper
        var poly = from || omega;
        for (var j = 0; j < xs.length && poly.length; j++) if (j !== i) {
          var dx = xs[j][0] - xs[i][0], dy = xs[j][1] - xs[i][1], d = Math.hypot(dx, dy) || 1e-9, nx = dx / d, ny = dy / d;
          poly = clip(poly, nx, ny, nx * (xs[i][0] + xs[j][0]) / 2 + ny * (xs[i][1] + xs[j][1]) / 2 - (gap ? gap(i, j) / 2 : 0));
        }
        return poly;
      };
      var centroid = function (poly) {
        var a = 0, x = 0, y = 0;
        for (var i = 0; i < poly.length; i++) {
          var p = poly[i], q = poly[(i + 1) % poly.length], c = p[0] * q[1] - q[0] * p[1];
          a += c; x += (p[0] + q[0]) * c; y += (p[1] + q[1]) * c;
        }
        return [x / (3 * a), y / (3 * a), Math.abs(a / 2)];
      };
      var respond = function (xs, rounds, tol) {  // best responses: nearest message, then average
        for (var r = 0; r < rounds; r++) {
          var move = 0;
          xs = xs.map(function (p, i) {
            var c = centroid(cell(i, xs));
            if (!isFinite(c[0])) return p;
            move = Math.max(move, Math.hypot(c[0] - p[0], c[1] - p[1]));
            return c;
          });
          if (move < tol) break;
        }
        return xs;
      };
      var touches = function (i, j, xs) {
        var mid = [(xs[i][0] + xs[j][0]) / 2, (xs[i][1] + xs[j][1]) / 2], dx = xs[j][0] - xs[i][0], dy = xs[j][1] - xs[i][1], d = Math.hypot(dx, dy);
        var on = cell(i, xs).filter(function (p) { return Math.abs((p[0] - mid[0]) * dx / d + (p[1] - mid[1]) * dy / d) < 0.01; });
        return on.length > 1 && Math.hypot(on[0][0] - on[on.length - 1][0], on[0][1] - on[on.length - 1][1]) > 12;
      };
      var size = T.map(function (t, k) { return P.filter(function (p) { return p.k === k; }).length; });
      var sum = function (a) { return a.reduce(function (x, y) { return x + y; }, 0); };
      var share = COLS.map(function (c) { return sum(c.map(function (k) { return size[k]; })) / N; });
      var solve = function () {  // of several equilibria, keep the one with linked papers closest
        if (!single && P.every(function (p) { return p.f.st; })) {  // start: in papers.yaml: settle into the nearest equilibrium
          omega = region(0, 120);
          pts = respond(P.map(function (p) { return tall ? [W * p.f.st[1], H * p.f.st[0]] : [W * p.f.st[0], H * p.f.st[1]]; }), 600, 0.002);
          return;
        }
        omega = region(0, 44);
        var seed = 7, rnd = function () { return (seed = (seed * 16807) % 2147483647) / 2147483647; };
        var best = null, bestScore = Infinity, goes = N > 30 ? 16 : 40;
        for (var go = 0; go < goes; go++) {
          var ys = respond(P.map(function (p) {
            var q = spot[p.k], u0 = sum(share.slice(0, q.col)), col = COLS[q.col], n = share[q.col] * N;
            var v0 = q.row ? size[col[0]] / n : 0, u = u0 + share[q.col] * (0.12 + 0.76 * rnd()), v = v0 + size[p.k] / n * (0.12 + 0.76 * rnd());
            return tall ? [W * v, H * u] : [W * u, H * v];
          }), 30, 0.5);
          var areas = ys.map(function (_, i) { return centroid(cell(i, ys))[2]; });
          var score = LINKS.reduce(function (s, l) { return s + Math.hypot(ys[l[0]][0] - ys[l[1]][0], ys[l[0]][1] - ys[l[1]][1]); }, 0) / Math.hypot(W, H);
          if (!single) T.forEach(function (t, k) {  // every theme must stay in one piece
            var ids = P.filter(function (p) { return p.k === k; }).map(function (p) { return p.i; }), seen = {}, todo = [ids[0]], n = 1;
            seen[ids[0]] = 1;
            while (todo.length) { var i = todo.pop(); ids.forEach(function (j) { if (!seen[j] && touches(i, j, ys)) { seen[j] = 1; n++; todo.push(j); } }); }
            score += 10 * (ids.length - n);
          });
          score += 2 * (1 - Math.min.apply(null, areas) / Math.max.apply(null, areas));
          if (score < bestScore) { bestScore = score; best = ys; }
        }
        omega = region(0, 120); pts = respond(best, 600, 0.002);
      };

      // --- type: the largest size at which the name and the line under it fit the cell
      var family = "sans-serif";
      var measure = function (s, size) { cx.font = size + "px " + family; return cx.measureText(s).width; };
      var room = function (poly, x, y0, y1) {  // half-width free around x between two heights
        var h = Infinity;
        [y0, y1].forEach(function (y) {
          var l = Infinity, r = -Infinity;
          poly.forEach(function (p, i) {
            var q = poly[(i + 1) % poly.length];
            if ((p[1] <= y) !== (q[1] <= y)) { var u = p[0] + (y - p[1]) / (q[1] - p[1]) * (q[0] - p[0]); l = Math.min(l, u); r = Math.max(r, u); }
          });
          h = Math.min(h, x - l, r - x);
        });
        return h - (tall ? 6 : 10);
      };
      // a line may also break after a hyphen; a piece that follows one is joined without a space
      var words = function (s) { return s ? s.replace(/([^ -]-)(?=[^ -])/g, "$1\u200b").split(/ |(?=\u200b)/) : []; };
      var join = function (line, w) { return w.charAt(0) === "\u200b" ? line + w.slice(1) : (line ? line + " " : "") + w; };
      // art: the height of a sketch to leave room for above the name (lines.top is where it goes)
      var typeset = function (poly, title, sub, art) {
        art = art || 0;
        var c = centroid(poly), x = c[0], y = c[1], tw = words(title), sw = words(sub), air = tall ? 0 : 3;
        for (var f = 17; f >= 9; f -= 0.5) {
          var g = Math.max(10, Math.min(13.5, f * 0.82));
          for (var nt = 1; nt <= 5; nt++) for (var ns = sw.length ? 1 : 0; ns <= (sw.length ? 3 : 0); ns++) for (var e = 0; e < 5; e++) {
            var even = [0.62, 0.72, 0.82, 0.91, 1][e], total = art + nt * f * 1.14 + ns * g * 1.16 + 2, lines = [], t = y - total / 2 + art;
            var ok = !art || room(poly, x, t - art, t - art * 0.3) >= art * 0.62;
            lines.top = t - art;
            [[tw, nt, f, 0, 1.14], [sw, ns, g, 1, 1.16]].forEach(function (b) {
              var ws = b[0], k = 0;
              for (var l = 0; l < b[1]; l++) {
                var hw = room(poly, x, t - air, t + b[2] * b[4] + air) * even, line = "";
                while (k < ws.length && measure(join(line, ws[k]), b[2]) / 2 <= hw) line = join(line, ws[k++]);
                if (!line) ok = false;
                lines.push({ line: line, x: x, y: t + b[2] * 0.86, size: b[2], sub: b[3] }); t += b[2] * b[4];
              }
              if (k < ws.length) ok = false;
              t += 2;
            });
            if (ok) return lines;
          }
        }
        return null;
      };

      // --- drawing
      var path = function (poly) { return poly.length ? "M" + poly.map(function (p) { return p[0].toFixed(2) + " " + p[1].toFixed(2); }).join("L") + "Z" : ""; };
      var gap = function (i, j) { return coarse && P[i].k === P[j].k ? -0.6 : P[i].s !== P[j].s ? GAP.strand : P[i].k !== P[j].k ? GAP.theme : GAP.paper; };
      var seams = function (up) {  // a line down the middle of each gap between themes
        for (var i = 0; i < N; i++) {
          var poly = cell(i, pts);
          for (var j = i + 1; j < N; j++) {
            if (P[i].k === P[j].k) continue;
            var dx = pts[j][0] - pts[i][0], dy = pts[j][1] - pts[i][1], d = Math.hypot(dx, dy), mx = (pts[i][0] + pts[j][0]) / 2, my = (pts[i][1] + pts[j][1]) / 2;
            var on = poly.filter(function (q) { return Math.abs((q[0] - mx) * dx / d + (q[1] - my) * dy / d) < 0.01; });
            if (on.length < 2) continue;
            var along = function (q) { return (q[0] - mx) * -dy / d + (q[1] - my) * dx / d; };
            on.sort(function (a, b) { return along(a) - along(b); });
            var a = on[0], b = on[on.length - 1];
            if (Math.hypot(a[0] - b[0], a[1] - b[1]) < 1) continue;
            el("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], class: P[i].s !== P[j].s ? "rmap-seam rmap-seam2" : "rmap-seam" }, up);
          }
        }
      };
      var cells = [], over = null, pin = null, soon, later, okHere = function () { return true; };
      var build = function () {
        svg.setAttribute("viewBox", "0 0 " + W + " " + H); svg.textContent = "";
        var defs = el("defs", {}, svg);
        // status is a texture on the theme's own color: published solid, revise and resubmit striped, working
        // paper a pale dotted center in a frame
        T.forEach(function (t, k) {
          var h = el("pattern", { id: uid + "h" + k, width: 7, height: 7, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" }, defs);
          el("rect", { width: 7, height: 7, style: "fill:" + color[k] }, h); el("rect", { width: 2.2, height: 7, style: "fill:" + mix(color[k], "#ffffff", 0.45) }, h);
          var d = el("pattern", { id: uid + "d" + k, width: 8, height: 8, patternUnits: "userSpaceOnUse" }, defs);
          el("rect", { width: 8, height: 8, style: "fill:" + pale(k) }, d);
          [2, 6].forEach(function (z) { el("circle", { cx: z, cy: z, r: 1.05, style: "fill:" + color[k] + ";opacity:.38" }, d); });
        });
        seams(el("g", { class: "rmap-seams" }, svg));
        var inner = region(4.5, 120);
        cells = P.map(function (p, i) {
          var poly = cell(i, pts, gap), g = el("g", coarse ? { "aria-hidden": "true" } : { role: "button", tabindex: 0, "aria-label": p.f.t + (p.f.y ? " (" + p.f.y + ")" : "") }, svg), o = { g: g, poly: poly };
          o.base = el("path", { d: path(poly) }, g);
          if (!coarse && p.status === "wp") o.over = el("path", { d: path(cell(i, pts, function (a, b) { return gap(a, b) + 9; }, inner)), style: "fill:url(#" + uid + "d" + p.k + ")" }, g);
          if (!coarse && p.status === "rr") o.over = el("path", { d: path(poly), style: "fill:url(#" + uid + "h" + p.k + ")" }, g);
          el("path", { class: "rmap-ring", d: path(poly) }, g);
          o.text = el("g", {}, g);
          if (!coarse) label(p, poly, o);
          g.addEventListener("pointerenter", function (e) { if (e.pointerType === "mouse") enter(coarse ? { theme: p.k } : { paper: i }); });
          g.addEventListener("pointerleave", function (e) { if (e.pointerType === "mouse") leave(300); });
          g.addEventListener("click", function (e) { e.stopPropagation(); if (coarse) return openTheme(p.k); var same = pin && pin.paper === i; over = null; pin = same ? null : { paper: i }; paint(); toDetails(); });
          g.addEventListener("focus", function () { if (g.matches(":focus-visible")) enter({ paper: i }); });
          g.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); over = null; pin = { paper: i }; paint(); } });
          return o;
        });
        if (coarse) names();
        paint();
      };
      // the words in a paper's cell, with its sketch above them when one theme is open and there is room
      var label = function (p, poly, o) {
        var lines = null, sk = single && p.f.sk;
        for (var h = tall ? (N < 6 ? 76 : 62) : N < 6 ? 140 : 104; sk && !lines && h >= 34; h -= 6) {
          lines = typeset(poly, p.f.n, p.f.sv, h);
          if (lines && lines[0].size < 12.5 && h > 46) lines = null;  // rather a smaller sketch than small words
          if (!lines) continue;
          var a = el("g", { class: "rmap-sketch" }, o.text);
          a.innerHTML = p.f.sk;
          var v = a.firstElementChild, box = v.getAttribute("viewBox").split(/[ ,]+/).map(Number), w = Math.min(h * box[2] / box[3], h * 1.5);
          [["x", lines[0].x - w / 2], ["y", lines.top - 2], ["width", w], ["height", h]].forEach(function (q) { v.setAttribute(q[0], q[1].toFixed(1)); });
        }
        lines = lines || typeset(poly, p.f.n, p.f.sv || "") || typeset(poly, p.f.n, "") || typeset(poly, "\u2026", "") || [];
        lines.forEach(function (l) { el("text", { x: l.x, y: l.y, style: "font-size:" + l.size + "px" }, o.text).textContent = l.line; });
      };
      // open: themes, the first view: each theme's name, its number of papers and what is under way, set as
      // large as its area allows, near the middle of the area
      var names = function () {
        var g = el("g", { class: "rmap-names" }, svg), step = tall ? 3 : 6, nx = Math.floor(W / step), ny = Math.floor(H / step), grid = [];
        var m = tall ? 6 : 4.2, inside = function (x, y) { return Math.pow(Math.abs(2 * x / W - 1), m) + Math.pow(Math.abs(2 * y / H - 1), m) < 0.97; };
        var themeAt = function (x, y) {
          var b = 0, d = Infinity;
          pts.forEach(function (q, i) { var e = (q[0] - x) * (q[0] - x) + (q[1] - y) * (q[1] - y); if (e < d) { d = e; b = i; } });
          return P[b].k;
        };
        for (var r = 0; r <= ny; r++) { grid.push([]); for (var c = 0; c <= nx; c++) grid[r].push(inside(c * step, r * step) ? themeAt(c * step, r * step) : -1); }
        var wide = function (s, size, weight) { cx.font = weight + " " + size + "px " + family; return cx.measureText(s).width; };
        top.textContent = "";
        T.forEach(function (t, k) {
          var own = P.filter(function (p) { return p.k === k; }), now = own.filter(function (p) { return p.status !== "pub"; }).map(function (p) { return p.f.n; });
          var count = own.length + (own.length === 1 ? " paper" : " papers"), done = null;
          var mx = sum(own.map(function (p) { return pts[p.i][0]; })) / own.length, my = sum(own.map(function (p) { return pts[p.i][1]; })) / own.length;
          // [size of the name, papers under way to list], best first
          [[20, 3], [20, 2], [18, 2], [18, 1], [16, 1], [18, 0], [16, 0], [14, 0], [12, 0], [11, 0]].forEach(function (tr) {
            var f = tall ? Math.max(10.5, tr[0] - 3) : tr[0], news = now.slice(0, tr[1]);
            if (done || news.length < Math.min(tr[1], now.length)) return;
            for (var nl = 1; nl <= 4 && !done; nl++) {
              var ws = t.name.split(" "), ls = [], line = "";
              var lim = Math.max(wide(t.name, f, 600) / nl * 1.12, Math.max.apply(null, ws.map(function (w) { return wide(w, f, 600); })));
              ws.forEach(function (w) { if (line && wide(line + " " + w, f, 600) > lim) { ls.push(line); line = w; } else line = (line ? line + " " : "") + w; });
              ls.push(line);
              var rows = ls.map(function (l) { return [l, f, 600]; }).concat([[count, f * 0.72, 400]]);
              if (news.length) rows = rows.concat([["Now:", f * 0.72, 400]], news.map(function (n) { return [n, f * 0.72, 500]; }));
              var w = Math.max.apply(null, rows.map(function (q) { return wide(q[0], q[1], q[2]); })), h = sum(rows.map(function (q) { return q[1] * 1.28; }));
              var hw = Math.ceil((w / 2 + (tall ? 3 : 12)) / step), hh = Math.ceil((h / 2 + (tall ? 3 : 8)) / step), best = null, near = Infinity;
              for (var r = hh; r <= ny - hh; r++) for (var c = hw; c <= nx - hw; c++) {
                var d = Math.hypot(c * step - mx, r * step - my), ok = grid[r][c] === k && d < near;
                for (var a = -hh; a <= hh && ok; a += 2) for (var b = -hw; b <= hw && ok; b += 2) if (grid[r + a][c + b] !== k) ok = false;
                if (ok) { near = d; best = [c * step, r * step]; }
              }
              if (best) done = { at: best, rows: rows, h: h };
            }
          });
          var go = function (e) { e.stopPropagation(); openTheme(k, undefined, true); };
          if (!done) {  // no room inside: a button above the map
            top.className = "rmap-edge rmap-list";
            var b = mk("button", "", null, top); b.type = "button"; b.dataset.themeK = k;
            mk("i", "", null, b).style.background = color[k]; b.appendChild(document.createTextNode(t.name)); b.addEventListener("click", go);
            return;
          }
          var y = done.at[1] - done.h / 2, tg = el("g", { role: "button", tabindex: 0, "aria-label": t.name + ", " + count, style: "fill:" + ink(color[k]) }, g);
          tg.dataset.themeK = k;
          tg.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(e); } });
          done.rows.forEach(function (q) { y += q[1] * 1.28; el("text", { x: done.at[0], y: y - q[1] * 0.3, style: "font-size:" + q[1].toFixed(1) + "px;font-weight:" + q[2] + (q[2] === 400 ? ";opacity:.85" : "") }, tg).textContent = q[0]; });
        });
      };
      var paint = function () {
        var now = over || pin, one = now && now.paper != null ? now.paper : null;
        var inGroup = now && one === null ? function (p) { return now.theme != null ? p.k === now.theme : p.s === now.strand; } : null;
        svg.classList.toggle("rmap-focus", one !== null);
        // where: buttons. In the first view a theme stays lit if any of its papers is set there
        var here1 = function (p) { return coarse ? P.some(function (q) { return q.k === p.k && okHere(q.f); }) : okHere(p.f); };
        P.forEach(function (p, i) {
          var o = cells[i], main = i === one, near = one !== null && !main && kin[one][i];
          var full = p.status === "pub" && !coarse ? p.shade : color[p.k], c = full, textured = !!o.over;
          o.g.setAttribute("class", "rmap-cell" + (main ? " rmap-main" : near ? " rmap-near" : one !== null ? " rmap-gone" : inGroup && !inGroup(p) || !here1(p) ? " rmap-back" : ""));
          o.g.setAttribute("aria-pressed", !!pin && pin.paper === i);
          o.base.style.fill = c;
          if (o.over) o.over.style.opacity = textured ? 1 : 0;
          var ground = textured && p.status === "wp" ? pale(p.k) : c;
          o.text.style.fill = o.text.style.color = ink(ground);
          o.text.style.setProperty("--hole", ground);  // what a sketch leaves open
          // a wide halo clears the texture behind the words
          o.text.style.stroke = textured ? ground : "none"; o.text.style.strokeWidth = textured ? (p.status === "wp" ? 7 : 4) : 0;
        });
        var lit = function (p) { return !here1(p) && coarse ? false : one !== null ? p.i === one || kin[one][p.i] : inGroup ? inGroup(p) : true; };
        root.querySelectorAll("[data-theme-k]").forEach(function (b) { b.classList.toggle("rmap-away", !P.some(function (p) { return p.k === +b.dataset.themeK && lit(p); })); });
        root.querySelectorAll("[data-strand-k]").forEach(function (b) { b.classList.toggle("rmap-away", !P.some(function (p) { return p.s === +b.dataset.strandK && lit(p); })); });
        report(one);
      };

      // --- the paper under the map
      var told;
      // every linked paper, closest first, as numbers in D.papers; with one theme open, some are in other themes
      var related = function (i) {
        var g = P[i].g;
        return D.links.filter(function (l) { return l[0] === g || l[1] === g; }).sort(function (a, b) { return b[2] - a[2]; }).map(function (l) { return { j: l[0] === g ? l[1] : l[0], why: l[3] }; });
      };
      var showPaper = function (i, sizing) {  // sizing: only to measure the height, so do not load the picture
        var f = P[i].f, u = safeUrl(f.u), img = safeUrl(f.f), card = mk("div", "rmap-panel", null, below);
        if (img) { var im = mk("img", "", null, card); im.alt = ""; if (!sizing) im.src = /^(https?:|\/)/i.test(img) ? img : here + img; }
        else if (f.sk && single) { var ar = mk("div", "rmap-art", null, card); ar.innerHTML = f.sk; ar.style.color = color[f.th]; }
        var d = mk("div", "", null, card), tag = mk("span", "rmap-tag", T[f.th].name, d);
        tag.style.color = mix(color[f.th], "#000000", lum(color[f.th]) > 0.3 ? 0.45 : 0);
        var t = mk(u ? "a" : "span", "rmap-t", f.t, d);
        if (u) { t.href = u; if (t.host !== location.host) { t.target = "_blank"; t.rel = "noopener"; } }
        var au = mk("div", "rmap-au", null, d);
        f.a.forEach(function (a, n) { if (n) au.appendChild(document.createTextNode(", ")); mk(a === D.owner ? "b" : "span", "", a, au); });
        var ve = mk("div", "rmap-ve", null, d);
        mk("em", "", f.v, ve);
        if (f.y && f.v.toLowerCase().indexOf(String(f.y).toLowerCase()) < 0) ve.appendChild(document.createTextNode((f.v ? ", " : "") + f.y));
        if (f.s || f.ab) mk("p", f.s ? "rmap-s" : "rmap-ab", f.s || f.ab, d);
        var rel = related(i);
        if (rel.length) {
          // with a links file, a line for each linked paper and what connects them
          var p = mk(D.why ? "ul" : "p", "rmap-rel", D.why ? null : "Related: ", d);
          rel.forEach(function (r, n) {
            if (n && !D.why) p.appendChild(document.createTextNode(" \u00b7 "));
            var j = r.j, q = D.papers[j], up = D.why ? mk("li", "", null, p) : p, b = mk("button", "", q.n, up); b.type = "button"; b.title = q.t;
            if (D.why) up.appendChild(document.createTextNode(": " + r.why));
            if (single) b.style.color = mix(color[q.th], "#000000", lum(color[q.th]) > 0.3 ? 0.45 : 0.1);
            b.addEventListener("click", function (e) {
              e.stopPropagation();
              if (at[j] === undefined) return openTheme(q.th, j);  // a paper in another theme: open that theme on it
              over = null; pin = { paper: at[j] }; paint(); toDetails();
            });
          });
        }
      };
      var key = function () {
        var k = mk("div", "rmap-pkey", null, below), c = "#5b6b74";
        [["pub", "Published or accepted"], ["rr", "Revise and resubmit"], ["wp", "Working paper"]].forEach(function (s) {
          if (!P.some(function (p) { return p.status === s[0]; })) return;
          var e = mk("span", "", null, k), v = el("svg", { viewBox: "0 0 22 22", "aria-hidden": "true" }, e);
          el("rect", { width: 22, height: 22, rx: 2, style: "fill:" + c }, v);
          if (s[0] === "rr") el("path", { d: "M0 7L7 0M0 14L14 0M0 21L21 0M7 22L22 7M14 22L22 14", style: "stroke:" + mix(c, "#ffffff", 0.45) + ";stroke-width:2.2" }, v);
          if (s[0] === "wp") {
            el("rect", { x: 3, y: 3, width: 16, height: 16, style: "fill:" + mix(c, "#ffffff", 0.8) }, v);
            [[6, 6], [11, 11], [16, 6], [6, 16], [16, 16]].forEach(function (z) { el("circle", { cx: z[0], cy: z[1], r: 1.15, style: "fill:" + c }, v); });
          }
          e.appendChild(document.createTextNode(s[1]));
        });
      };
      var report = function (one) {
        if (told === one) return;
        told = one; below.textContent = "";
        if (one !== null) showPaper(one); else if (coarse) mk("div", "rmap-pkey", "Click a theme to see its papers.", below); else key();
      };
      // after a click: if the details are off the screen (a tall map on a phone), bring them in
      var toDetails = function () {
        if (!pin || pin.paper == null) return;
        var b = below.getBoundingClientRect(), calm = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
        if (b.top > window.innerHeight - 90 || b.bottom < 60) below.scrollIntoView({ block: b.height < window.innerHeight ? "end" : "start", behavior: calm ? "auto" : "smooth" });
      };
      var reserve = function () {  // hold room for the longest entry, so the page never jumps
        below.style.minHeight = ""; told = undefined;
        if (coarse) return; below.textContent = ""; key();
        var most = below.offsetHeight;
        if (window.matchMedia && matchMedia("(hover: hover)").matches) P.forEach(function (p, i) { below.textContent = ""; showPaper(i, true); most = Math.max(most, Math.ceil(below.getBoundingClientRect().height) + 1); });
        below.textContent = ""; below.style.minHeight = most + "px";
      };

      // --- pointing. While a paper is up, wait a beat, so the pointer can cross the map to the text below
      var enter = function (next) {
        clearTimeout(later); clearTimeout(soon);
        var now = over || pin, up = now && now.paper != null && next.paper !== now.paper;
        soon = setTimeout(function () { over = next; paint(); }, up ? 180 : 45);
      };
      var leave = function (ms) { clearTimeout(soon); clearTimeout(later); later = setTimeout(function () { if (over) { over = null; paint(); } }, ms); };
      below.addEventListener("pointerenter", function () { clearTimeout(later); clearTimeout(soon); });
      root.addEventListener("pointerleave", function (e) { if (e.pointerType === "mouse") leave(120); });
      svg.addEventListener("focusout", function () { leave(50); });
      var clear = function () { var had = !!pin; clearTimeout(soon); clearTimeout(later); if (pin || over) { pin = over = null; paint(); } return had; };
      svg.addEventListener("click", clear);

      // --- theme names, above and below the map; on a phone with more than two columns, all above it
      var edges = function () {
        top.textContent = ""; bottom.textContent = "";
        if (coarse) return;  // the names are inside the areas
        if (single) {
          top.className = "rmap-edge rmap-list";
          var back = mk("button", "rmap-back1", "\u2039 All themes", top), h = mk("span", "rmap-open", null, top);
          back.type = "button"; back.addEventListener("click", function (e) { e.stopPropagation(); openTheme(null, undefined, !e.detail); });
          mk("i", "", null, h).style.background = color[only];
          h.appendChild(document.createTextNode(T[only].name + ", " + N + (N === 1 ? " paper" : " papers")));
          return;
        }
        var nc = D.columns.length, S = D.strands || [];
        var name = function (up, txt, kind, id, at, css) {
          var b = mk("button", kind === "strand" ? "rmap-strand" : "", null, up); b.type = "button";
          if (kind === "theme") mk("i", "", null, b).style.background = color[id];
          b.appendChild(document.createTextNode(txt)); b.dataset[kind + "K"] = id;
          b.style.textAlign = at; b.style.justifySelf = at === "left" ? "start" : at === "right" ? "end" : "center";
          for (var c in css || {}) b.style[c] = css[c];
          b.addEventListener("pointerenter", function (e) { if (e.pointerType === "mouse") { var n = {}; n[kind] = id; enter(n); } });
          b.addEventListener("pointerleave", function (e) { if (e.pointerType === "mouse") leave(over && over.paper != null ? 350 : 120); });
          b.addEventListener("click", function (e) { e.stopPropagation(); var same = pin && pin[kind] === id; over = null; pin = null; if (!same) { pin = {}; pin[kind] = id; } paint(); });
        };
        top.className = "rmap-edge"; top.style.gridTemplateColumns = bottom.style.gridTemplateColumns = "";
        if (tall && nc > 2) {
          top.className = "rmap-edge rmap-list";
          T.forEach(function (t, k) { name(top, t.name, "theme", k, "left"); });
        } else if (tall) {  // the first column's names above, the second's below
          D.columns.forEach(function (c, i) {
            var up = i ? bottom : top, st = function () { if (S[i]) name(up, S[i].name, "strand", i, i ? "right" : "left", { gridColumn: "1 / -1" }); };
            up.style.gridTemplateColumns = "auto auto";
            if (!i) st();
            c.forEach(function (k, j) { name(up, T[k].name, "theme", k, j ? "right" : "left"); });
            if (i) st();
          });
        } else {
          top.style.gridTemplateColumns = bottom.style.gridTemplateColumns = nc === 2 ? "auto auto" : share.map(function (s) { return "minmax(0," + s.toFixed(3) + "fr)"; }).join(" ");
          var side = function (a, b) { return a === 0 ? "left" : b === nc - 1 ? "right" : "center"; };
          S.forEach(function (s, i) { name(top, s.name, "strand", i, side(s.cols[0], s.cols[s.cols.length - 1]), { gridColumn: (s.cols[0] + 1) + " / span " + s.cols.length, gridRow: 1 }); });
          D.columns.forEach(function (c, i) {
            c.forEach(function (k, j) { name(j ? bottom : top, T[k].name, "theme", k, side(i, i), { gridColumn: i + 1, gridRow: S.length && !j ? 2 : 1 }); });
          });
        }
      };
      var layout = function () {
        var w = Math.round(root.clientWidth);
        if (!w || w === W) return;
        W = w; tall = W < 560;
        // one screen for the themes; an open theme is as tall as its papers need
        if (coarse) H = Math.round(tall ? W * 1.7 : Math.max(380, Math.min(560, W * 0.52)));
        else if (single) H = Math.round(tall ? Math.max(W * 0.95, W * 0.31 * N) : Math.max(400, Math.min(540, W * 0.5)) * (N < 6 ? 0.85 : Math.max(1, N / 12)));
        else H = Math.round(tall ? W * 1.45 * Math.max(1, N / 16) : Math.max(W * 0.5, Math.min(440 * Math.max(1, N / 20), 14000 * N / W)));
        family = getComputedStyle(root).fontFamily || family;
        solve(); omega = region(0, 120); edges(); reserve(); build();
      };
      layout();
      var wait;
      if (window.ResizeObserver) new ResizeObserver(function () { clearTimeout(wait); wait = setTimeout(layout, 120); }).observe(root);
      else window.addEventListener("resize", layout);
      if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { if (W) { reserve(); build(); } });
      return { show: function (g) { over = null; pin = { paper: at[g] }; paint(); toDetails(); }, focus: function () { var b = root.querySelector(coarse ? "[data-theme-k][tabindex], [data-theme-k]" : "button"); if (b) b.focus(); },
        esc: clear, outside: function () { if (pin) clear(); }, where: function (ok) { okHere = ok; if (cells.length) paint(); } };
    };
    // open: themes: the map of the themes, and one map for each theme once it is opened
    var themesFirst = function (host) {
      var maps = {}, open = null, ok = function () { return true; };
      var go = function (k, g, keys) {  // theme k (null: all themes), on paper g if given; keys: by keyboard
        if (maps[open]) { maps[open].esc(); maps[open].box.hidden = true; }
        open = k;
        if (maps[k]) maps[k].box.hidden = false;
        else {
          var d = document.createElement("div"); d.className = "rmap-level"; host.appendChild(d);
          maps[k] = partition(d, k, go); maps[k].box = d;
        }
        maps[k].where(ok);
        if (g !== undefined) maps[k].show(g); else if (keys) maps[k].focus();
      };
      go(null);
      return {
        esc: function () { if (!maps[open].esc() && open !== null) go(null); },  // first the paper, then the theme
        outside: function () { maps[open].outside(); },
        where: function (f) { ok = f; maps[open].where(f); }
      };
    };
