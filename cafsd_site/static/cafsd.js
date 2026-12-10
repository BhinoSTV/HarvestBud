/* CAFSD Research Portal: charts, filters, sorting. No dependencies. */
(function () {
  "use strict";
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
  const SVG = "http://www.w3.org/2000/svg";
  const tip = $(".tooltip");

  // ---- Mobile nav ----------------------------------------------------------
  const toggle = $(".nav-toggle");
  if (toggle) {
    toggle.addEventListener("click", () => {
      const nav = $("#site-nav");
      const open = nav.classList.toggle("open");
      toggle.setAttribute("aria-expanded", open);
    });
  }
  document.addEventListener("click", (e) => {
    $$(".nav-menu[open]").forEach((d) => { if (!d.contains(e.target)) d.removeAttribute("open"); });
  });

  // ---- Tooltip ------------------------------------------------------------
  function showTip(html, x, y) {
    tip.innerHTML = html;
    tip.hidden = false;
    const r = tip.getBoundingClientRect();
    let left = x + 14, top = y - r.height - 10;
    if (left + r.width > window.innerWidth - 8) left = x - r.width - 14;
    if (top < 8) top = y + 16;
    tip.style.left = left + "px";
    tip.style.top = top + "px";
  }
  const hideTip = () => { tip.hidden = true; };
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // ---- Bar charts (single or stacked) -------------------------------------
  function niceMax(v) {
    if (v <= 5) return Math.max(v, 1);
    const p = Math.pow(10, Math.floor(Math.log10(v)));
    for (const m of [1, 2, 2.5, 5, 10]) if (m * p >= v) return m * p;
    return v;
  }
  function el(tag, attrs, parent) {
    const n = document.createElementNS(SVG, tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  }
  // Bar with a rounded data-end (top) and a square base.
  function barPath(x, y, w, h, r) {
    r = Math.min(r, w / 2, h);
    return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`;
  }

  function drawChart(host) {
    const spec = JSON.parse(host.dataset.chart);
    const rows = spec.rows, series = spec.series, xk = spec.x;
    host.innerHTML = "";
    if (!rows.length) return;
    const W = host.clientWidth, H = host.clientHeight;
    if (W < 80 || H < 80) return; // not laid out yet
    const m = { t: 8, r: 4, b: 24, l: 34 };
    const iw = W - m.l - m.r, ih = H - m.t - m.b;
    const totals = rows.map((r) => series.reduce((a, s) => a + (r[s.key] || 0), 0));
    const max = niceMax(Math.max(...totals));
    const ticks = max <= 5 ? max : [4, 5, 3].find((t) => Number.isInteger(max / t)) || 4;
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": host.parentElement.querySelector(".chart-title").textContent + " (data table below)" }, host);
    const g = el("g", { transform: `translate(${m.l},${m.t})` }, svg);
    const y = (v) => ih - (v / max) * ih;

    for (let i = 0; i <= ticks; i++) {
      const v = (max / ticks) * i, yy = y(v);
      if (i > 0) el("line", { class: "gridline", x1: 0, x2: iw, y1: yy, y2: yy }, g);
      const t = el("text", { class: "axis-label", x: -8, y: yy + 4, "text-anchor": "end" }, g);
      t.textContent = Number.isInteger(v) ? v : v.toFixed(1);
    }

    const band = iw / rows.length;
    const bw = Math.max(3, Math.min(36, band * 0.68));
    const labelEvery = Math.ceil(34 / band);
    rows.forEach((r, i) => {
      const cx = i * band + band / 2, x0 = cx - bw / 2;
      let acc = 0;
      const segs = series.map((s, si) => ({ s, si, v: r[s.key] || 0 })).filter((d) => d.v > 0);
      segs.forEach((d, k) => {
        const top = k === segs.length - 1;
        const y1 = y(acc + d.v), y0 = y(acc) - (k > 0 ? 2 : 0); // 2px surface gap between segments
        const h = Math.max(0, y0 - y1);
        el("path", { class: `bar s${d.si + 1}`, d: top ? barPath(x0, y1, bw, h, 4) : `M${x0},${y1}h${bw}v${h}h${-bw}Z` }, g);
        acc += d.v;
      });
      if ((rows.length - 1 - i) % labelEvery === 0) {
        const t = el("text", { class: "axis-label", x: cx, y: ih + 16, "text-anchor": "middle" }, g);
        t.textContent = labelEvery > 1 && String(r[xk]).length === 4 && rows.length > 14 ? "’" + String(r[xk]).slice(2) : r[xk];
      }
      const hit = el("rect", { class: "hit", x: i * band, y: 0, width: band, height: ih }, g);
      const html = `<strong>${esc(r[xk])}</strong>` + series.map((s, si) =>
        `<div class="row"><span>${series.length > 1 ? `<i class="swatch s${si + 1}"></i>` : ""}${esc(s.label)}</span><span class="val">${r[s.key] || 0}</span></div>`).join("") +
        (series.length > 1 ? `<div class="row"><span>Total</span><span class="val">${totals[i]}</span></div>` : "");
      hit.addEventListener("mousemove", (e) => showTip(html, e.clientX, e.clientY));
      hit.addEventListener("mouseleave", hideTip);
    });
    el("line", { class: "baseline", x1: 0, x2: iw, y1: ih, y2: ih }, g);
  }

  let rt;
  window.addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => $$(".chart[data-chart]").forEach(drawChart), 120); });
  window.addEventListener("scroll", hideTip, { passive: true });

  // Per-page setup; the static snapshot calls it again after each page change.
  function initPage() {
  $$(".chart[data-chart]").forEach(drawChart);

  // ---- Heat table shading -------------------------------------------------
  $$("table.heat").forEach((t) => {
    const cells = $$("td[data-v]", t);
    const max = Math.max(1, ...cells.map((c) => +c.dataset.v));
    cells.forEach((c) => c.style.setProperty("--a", (+c.dataset.v / max).toFixed(3)));
  });

  // ---- Sortable tables ----------------------------------------------------
  $$("table.sortable").forEach((table) => {
    const heads = $$("thead th", table);
    heads.forEach((th, idx) => {
      th.tabIndex = 0;
      const sort = () => {
        const dir = th.getAttribute("aria-sort") === "descending" ? "ascending" : "descending";
        heads.forEach((h) => h.removeAttribute("aria-sort"));
        th.setAttribute("aria-sort", dir);
        const body = table.tBodies[0];
        const val = (tr) => {
          const t = tr.children[idx].textContent.trim();
          const n = parseFloat(t.replace(/,/g, ""));
          return isNaN(n) ? (t === "—" ? -1 : t.toLowerCase()) : n;
        };
        const rows = Array.from(body.rows).sort((a, b) => {
          const va = val(a), vb = val(b);
          const c = typeof va === "number" && typeof vb === "number" ? va - vb : String(va).localeCompare(String(vb));
          return dir === "ascending" ? c : -c;
        });
        rows.forEach((r) => body.appendChild(r));
      };
      th.addEventListener("click", sort);
      th.addEventListener("keydown", (e) => { if (e.key === "Enter") sort(); });
    });
  });

  // ---- Generic filter wiring ----------------------------------------------
  function wireFilter(formSel, tableSel, countSel, match, onChange) {
    const form = $(formSel), table = $(tableSel);
    if (!form || !table) return;
    const rows = $$("tbody tr", table);
    const run = () => {
      const f = Object.fromEntries(new FormData(form));
      f.q = (f.q || "").trim().toLowerCase();
      let n = 0;
      rows.forEach((tr) => { const ok = match(tr, f); tr.hidden = !ok; if (ok) n++; });
      $(countSel).textContent = n;
      if (onChange) onChange(f, n);
    };
    form.addEventListener("input", run);
    form.addEventListener("change", run);
    form.addEventListener("reset", () => setTimeout(run));
    run();
    return rows;
  }
  const textOk = (tr, q) => !q || q.split(/\s+/).every((w) => tr.dataset.text.includes(w));

  // Publications
  const pubRows = wireFilter("#pub-filters", "#pub-table", "#pub-count", (tr, f) => {
    const d = tr.dataset;
    if (f.dept && !d.depts.includes("|" + f.dept + "|")) return false;
    if (f.year && d.year !== f.year) return false;
    if (f.quartile && d.quartile !== f.quartile) return false;
    if (f.type && d.type !== f.type) return false;
    if (f.index === "scopus" && d.scopus !== "1") return false;
    if (f.index === "wos" && d.wos !== "1") return false;
    if (f.index === "aci" && d.aci !== "1") return false;
    if (f.index === "none" && (d.scopus === "1" || d.wos === "1" || d.aci === "1")) return false;
    return textOk(tr, f.q);
  }, (f, n) => {
    $("#pub-empty").hidden = n > 0;
    const params = new URLSearchParams();
    for (const k in f) if (f[k]) params.set(k, f[k]);
    if (!window.CAFSD_STATIC) history.replaceState(null, "", params.toString() ? "?" + params : location.pathname);
  });

  const csvLink = $("#pub-csv");
  if (csvLink && pubRows) {
    csvLink.addEventListener("click", (e) => {
      e.preventDefault();
      const recs = pubRows.filter((r) => !r.hidden).map((r) => JSON.parse(r.dataset.csv));
      if (!recs.length) return;
      const cols = Object.keys(recs[0]);
      const cell = (v) => (v == null ? "" : /[",\n]/.test(String(v)) ? '"' + String(v).replace(/"/g, '""') + '"' : String(v));
      const csv = [cols.join(",")].concat(recs.map((r) => cols.map((c) => cell(r[c])).join(","))).join("\n");
      const a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob(["﻿" + csv], { type: "text/csv" }));
      a.download = "cafsd_publications.csv";
      a.click();
      URL.revokeObjectURL(a.href);
    });
  }

  // Faculty
  wireFilter("#fac-filters", "#fac-table", "#fac-count", (tr, f) => {
    if (f.dept && tr.dataset.dept !== f.dept) return false;
    if (f.publishing && tr.dataset.works === "0") return false;
    return textOk(tr, f.q);
  });

  // Citing papers
  wireFilter("#cite-filters", "#cite-table", "#cite-count", (tr, f) => {
    if (f.scopus && tr.dataset.scopus !== "1") return false;
    return textOk(tr, f.q);
  });
  }
  window.cafsdInit = initPage;
  initPage();
})();
