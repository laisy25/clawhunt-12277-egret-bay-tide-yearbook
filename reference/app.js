/* 一湾潮水 · 2026 鹭湾潮汐年鉴 — 交互、连续变形、播放、导出与无障碍
 *
 * 设计要点：
 *   - 72 个「站点×月」标记是唯一的图元；五种视图只改变它们的目标几何：
 *     年轮 = 极坐标径向胶囊；潮线 = 圆点；潮历 = 网格圆角格；潮位 = 垂直胶囊；温潮 = 气泡。
 *   - 视图切换 600ms、月份切换 480ms、选中站点 260ms、点击标记 280ms，全部 easeOutCubic；
 *     中途再次切换从当前插值帧重入，不跳回起点；收束后不留 rAF / 定时器。
 *   - 月带、月楔、缺测格、静态图层、折线层随视图/月份连续插值或交叉淡入淡出。
 *   - prefers-reduced-motion: reduce 时切换瞬时完成；播放仍按 1600ms/月推进。
 */
(function () {
  'use strict';

  var E = window.TideEngine;
  var model = E.buildModel(window.TIDE_DATA);
  var SVGNS = 'http://www.w3.org/2000/svg';
  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };
  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function el(name, attrs, text) {
    var node = document.createElementNS(SVGNS, name);
    if (attrs) Object.keys(attrs).forEach(function (k) { node.setAttribute(k, attrs[k]); });
    if (text != null) node.textContent = text;
    return node;
  }
  function r2(v) { return Math.round(v * 100) / 100; }
  function r3(v) { return Math.round(v * 1000) / 1000; }

  var state = E.defaultState();
  var reduced = false;
  var W = 860, H = 420, compact = false;
  var cur = null, anim = null, animating = false;
  var playing = false, speed = 1, timer = null;
  var tooltipKey = null;
  var markEls = {}, lineEls = {}, labelEls = {}, staticEls = {}, tabEls = {}, monthEls = {}, legendEls = {};
  var dom = {};

  // ---------- 构建静态骨架 ----------
  function buildSvg() {
    var chart = dom.chart;
    var defs = el('defs');
    defs.innerHTML = '<pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
      + '<rect width="6" height="6" fill="' + E.C.ghostFill + '"/><line x1="0" y1="0" x2="0" y2="6" stroke="' + E.C.ghostStroke + '" stroke-width="1.2"/></pattern>';
    chart.appendChild(defs);

    var staticWrap = el('g', { id: 'static-layers', 'data-testid': 'static-layers', 'aria-hidden': 'true', 'pointer-events': 'none' });
    E.VIEWS.forEach(function (v) {
      var g = el('g', { 'data-testid': 'static-' + v, opacity: '0' });
      staticEls[v] = g;
      staticWrap.appendChild(g);
    });
    chart.appendChild(staticWrap);

    var bandWrap = el('g', { id: 'band-layer', 'data-testid': 'band-layer', 'aria-hidden': 'true', 'pointer-events': 'none' });
    var band = el('rect', { 'data-testid': 'month-band', fill: E.C.accent, 'fill-opacity': '0.075', rx: '4', opacity: '0' });
    dom.band = band;
    bandWrap.appendChild(band);
    var wedge = el('path', { 'data-testid': 'month-wedge', fill: E.C.accent, 'fill-opacity': '0.09', 'data-angle': '0', opacity: '0' });
    dom.wedge = wedge;
    bandWrap.appendChild(wedge);
    var ghost = el('g', { 'data-testid': 'missing-ghost', 'data-visible': 'false', opacity: '0' });
    ghost.innerHTML = '<rect fill="url(#hatch)" stroke="' + E.C.ghostStroke + '" stroke-width="1"/><text text-anchor="middle" fill="' + E.C.ghostText + '" font-size="10" font-family="' + E.FONT.sans + '">缺测</text>';
    dom.ghost = ghost;
    dom.ghostRect = ghost.querySelector('rect');
    dom.ghostText = ghost.querySelector('text');
    bandWrap.appendChild(ghost);
    chart.appendChild(bandWrap);

    var lineWrap = el('g', { id: 'line-layer', 'data-testid': 'line-layer', 'aria-hidden': 'true', opacity: '0' });
    model.stationOrder.forEach(function (id) {
      var st = model.stationById[id];
      var pth = el('path', {
        'data-testid': 'station-line', 'data-station': id, 'data-points': '0',
        fill: 'none', stroke: st.color, 'stroke-width': '1.9', 'stroke-linecap': 'round',
        'stroke-linejoin': 'round', opacity: '0.92'
      });
      pth.addEventListener('click', function () { toggleStation(id); });
      lineEls[id] = pth;
      lineWrap.appendChild(pth);
    });
    chart.appendChild(lineWrap);

    var markWrap = el('g', { id: 'mark-layer', 'data-testid': 'mark-layer', 'aria-hidden': 'true' });
    model.rows.forEach(function (row) {
      var st = model.stationById[row.station];
      var pth = el('path', {
        class: 'mark', 'data-testid': 'mark', 'data-key': row.key,
        'data-station': row.station, 'data-month': String(row.month), fill: st.color,
        'data-missing': row.valid ? 'false' : 'true',
        'data-visible': 'false', 'data-selected': 'false', 'data-opacity': '0',
        'data-cx': '0', 'data-cy': '0', 'data-w': '0', 'data-h': '0', 'data-r': '0', 'data-rot': '0',
        'data-fill-opacity': '0', d: '', opacity: '0', stroke: 'none', 'stroke-width': '0',
        'pointer-events': row.valid ? 'auto' : 'none'
      });
      if (row.valid) {
        pth.addEventListener('mouseenter', function (ev) { showTooltip(row.key, ev); });
        pth.addEventListener('mousemove', function (ev) { moveTooltip(ev); });
        pth.addEventListener('mouseleave', hideTooltip);
        pth.addEventListener('click', function () { onMarkClick(row); });
      }
      markEls[row.key] = pth;
      markWrap.appendChild(pth);
    });
    chart.appendChild(markWrap);

    var labelWrap = el('g', { id: 'label-layer', 'data-testid': 'label-layer', 'aria-hidden': 'true', 'pointer-events': 'none' });
    model.rows.forEach(function (row) {
      var t = el('text', {
        'data-testid': 'cell-label', 'data-key': row.key, 'data-visible': 'false',
        'text-anchor': 'middle', fill: E.C.ink, 'font-size': '10', 'font-family': E.FONT.num,
        opacity: '0'
      }, row.valid ? E._helpers.fmtCents(row.rangeCents) : '');
      labelEls[row.key] = t;
      labelWrap.appendChild(t);
    });
    chart.appendChild(labelWrap);
  }

  function buildChrome() {
    // 视图 tabs
    E.VIEWS.forEach(function (v, i) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'tab';
      b.setAttribute('role', 'tab');
      b.id = 'view-tab-' + v;
      b.setAttribute('aria-controls', 'chart');
      b.setAttribute('aria-selected', 'false');
      b.setAttribute('tabindex', '-1');
      b.setAttribute('data-testid', 'view-tab');
      b.setAttribute('data-view', v);
      b.innerHTML = '<span class="tab-no">' + (i + 1) + '</span><span class="tab-name">' + E.VIEW_META[v].label + '</span>';
      b.addEventListener('click', function () { setState({ view: v }, { source: 'tab' }); });
      tabEls[v] = b;
      dom.tabs.appendChild(b);
    });
    // 月份按钮
    for (var m = 1; m <= 12; m += 1) {
      (function (mm) {
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'month-btn';
        b.setAttribute('role', 'radio');
        b.setAttribute('aria-checked', 'false');
        b.setAttribute('tabindex', '-1');
        b.setAttribute('data-testid', 'month-btn');
        b.setAttribute('data-month', String(mm));
        b.textContent = mm + '月';
        b.addEventListener('click', function () { setState({ month: mm }, { source: 'month', resetTimer: true }); });
        monthEls[mm] = b;
        dom.months.appendChild(b);
      })(m);
    }
    // 图例（站点，年均潮差降序）
    model.stations.forEach(function (st) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'legend-item';
      b.setAttribute('data-testid', 'legend-item');
      b.setAttribute('data-station', st.id);
      b.setAttribute('aria-pressed', 'false');
      b.innerHTML = '<span class="swatch c-' + st.id + '" aria-hidden="true"></span>'
        + '<span class="legend-name">' + esc(st.name) + '</span>'
        + '<span class="legend-val">' + model.stationStats[st.id].meanStr + '</span>';
      b.addEventListener('click', function () { toggleStation(st.id); });
      legendEls[st.id] = b;
      dom.legend.appendChild(b);
    });
    // KPI
    E.kpis(model).forEach(function (k) {
      var d = document.createElement('div');
      d.className = 'kpi kpi-' + k.key;
      d.setAttribute('data-testid', 'kpi-' + k.key);
      d.innerHTML = '<span class="kpi-label">' + esc(k.label) + '</span>'
        + '<span class="kpi-num"><b>' + esc(k.value) + '</b> <small>' + esc(k.unit) + '</small></span>'
        + '<span class="kpi-sub">' + esc(k.sub) + '</span>';
      dom.kpis.appendChild(d);
    });
    // 数据表
    var tr = '<tr>' + E.TABLE_HEADERS.map(function (h) { return '<th scope="col">' + esc(h) + '</th>'; }).join('') + '</tr>';
    dom.tableHead.innerHTML = tr;
    var rows = E.tableRows(model);
    var body = '';
    var ordered = E.orderedRows(model);
    rows.forEach(function (cells, i) {
      var row = ordered[i];
      var cls = row.valid ? '' : ' class="is-missing"';
      body += '<tr' + cls + ' data-station="' + row.station + '" data-month="' + row.month + '">'
        + cells.map(function (c) { return '<td>' + esc(c) + '</td>'; }).join('') + '</tr>';
    });
    dom.tableBody.innerHTML = body;
    dom.tableCaption.textContent = '2026 年 72 条站月记录（71 条有效 + 1 条缺测）；按月份升序、站点由外海至内湾排列；缺测行以「—」表示。';
  }

  // ---------- 状态与 DOM 同步 ----------
  function monthWrap(m) { return m < 1 ? 12 : (m > 12 ? 1 : m); }
  function writeHash() {
    var h = E.canonicalHash(state);
    if (location.hash !== h) {
      try { history.replaceState(null, '', h); } catch (e) { location.hash = h; }
    }
  }
  function updateStateDom() {
    var b = document.body;
    b.dataset.view = state.view;
    b.dataset.month = String(state.month);
    b.dataset.station = state.station || '';
    b.dataset.playing = playing ? 'true' : 'false';
    var meta = E.VIEW_META[state.view];
    dom.title.textContent = E.chartTitle(state);
    dom.eyebrow.textContent = '视图 ' + (E.VIEWS.indexOf(state.view) + 1) + ' / 5';
    dom.subtitle.textContent = meta.subtitle;
    dom.hint.textContent = meta.hint;
    dom.insight.textContent = E.insight(model, state);
    dom.live.textContent = E.liveText(model, state);
    dom.desc.textContent = E.chartDesc(model, state);
    dom.chart.setAttribute('aria-describedby', 'chart-desc');
    E.VIEWS.forEach(function (v) {
      var t = tabEls[v], on = v === state.view;
      t.setAttribute('aria-selected', on ? 'true' : 'false');
      t.setAttribute('tabindex', on ? '0' : '-1');
      t.classList.toggle('is-active', on);
    });
    for (var m = 1; m <= 12; m += 1) {
      var mb = monthEls[m], mon = m === state.month;
      mb.setAttribute('aria-checked', mon ? 'true' : 'false');
      mb.setAttribute('tabindex', mon ? '0' : '-1');
      mb.classList.toggle('is-active', mon);
    }
    model.stationOrder.forEach(function (id) {
      var l = legendEls[id], on = id === state.station;
      l.setAttribute('aria-pressed', on ? 'true' : 'false');
      l.classList.toggle('is-active', on);
    });
    renderStation();
  }
  function renderStation() {
    var sd = E.stationDetail(model, state);
    dom.station.setAttribute('data-station', sd.station);
    var html = '<div class="sd-top"><span class="chip" data-testid="station-chip">' + esc(sd.chip) + '</span>'
      + '<h3 class="sd-name">' + esc(sd.name) + '<span class="sd-code">' + esc(sd.code) + '</span></h3></div>'
      + '<p class="sd-site">' + esc(sd.site) + '</p>'
      + '<p class="sd-note">' + esc(sd.note) + '</p>'
      + '<dl class="sd-grid">';
    sd.metrics.forEach(function (mt) {
      html += '<div class="sd-metric"><dt>' + esc(mt.label) + '</dt><dd><b>' + esc(mt.value) + '</b> <small>' + esc(mt.unit) + '</small>'
        + (mt.sub ? ' <em>' + esc(mt.sub) + '</em>' : '') + '</dd></div>';
    });
    html += '</dl><p class="sd-cov">' + esc(sd.coverage) + '</p>';
    dom.station.innerHTML = html;
  }
  function updatePlayDom() {
    dom.play.textContent = playing ? '⏸ 暂停' : '▶ 播放';
    dom.play.setAttribute('aria-pressed', playing ? 'true' : 'false');
    document.body.dataset.playing = playing ? 'true' : 'false';
  }
  function hideTooltip() {
    tooltipKey = null;
    dom.tooltip.hidden = true;
  }
  function showTooltip(key, ev) {
    var text = E.tooltipText(model, key);
    if (!text) return;
    tooltipKey = key;
    dom.tooltip.textContent = text;
    dom.tooltip.hidden = false;
    moveTooltip(ev);
  }
  function moveTooltip(ev) {
    if (dom.tooltip.hidden) return;
    var tw = 236, th = 142;
    var vw = window.innerWidth || 1200, vh = window.innerHeight || 800;
    var x = ev.clientX + 16, y = ev.clientY + 16;
    if (x + tw > vw - 8) x = ev.clientX - tw - 12;
    if (y + th > vh - 8) y = ev.clientY - th - 12;
    if (x < 8) x = 8;
    if (y < 8) y = 8;
    dom.tooltip.style.left = Math.round(x) + 'px';
    dom.tooltip.style.top = Math.round(y) + 'px';
  }

  // ---------- 帧推进与渲染 ----------
  function lerp(a, b, t) { return a + (b - a) * t; }
  function lerpFrame(from, to, t) {
    var o = {
      W: to.W, H: to.H, compact: to.compact, L: to.L, view: to.view,
      marks: {}, lines: {}, linesD: to.linesD, staticOp: {}, band: {}, wedge: {}, ghost: {},
      lineLayer: lerp(from.lineLayer, to.lineLayer, t),
      labelLayer: lerp(from.labelLayer, to.labelLayer, t)
    };
    Object.keys(to.marks).forEach(function (k) {
      var a = from.marks[k], b = to.marks[k];
      o.marks[k] = {
        cx: lerp(a.cx, b.cx, t), cy: lerp(a.cy, b.cy, t), w: lerp(a.w, b.w, t), h: lerp(a.h, b.h, t),
        r: lerp(a.r, b.r, t), rot: lerp(a.rot, b.rot, t),
        opacity: lerp(a.opacity, b.opacity, t), fillOpacity: lerp(a.fillOpacity, b.fillOpacity, t)
      };
    });
    model.stationOrder.forEach(function (id) {
      o.lines[id] = {
        opacity: lerp(from.lines[id].opacity, to.lines[id].opacity, t),
        width: lerp(from.lines[id].width, to.lines[id].width, t)
      };
    });
    E.VIEWS.forEach(function (v) { o.staticOp[v] = lerp(from.staticOp[v], to.staticOp[v], t); });
    o.band = {
      cx: lerp(from.band.cx, to.band.cx, t), w: lerp(from.band.w, to.band.w, t),
      opacity: lerp(from.band.opacity, to.band.opacity, t)
    };
    var delta = ((to.wedge.angle - from.wedge.angle + 540) % 360) - 180;
    o.wedge = { angle: from.wedge.angle + delta * t, opacity: lerp(from.wedge.opacity, to.wedge.opacity, t) };
    o.ghost = { opacity: lerp(from.ghost.opacity, to.ghost.opacity, t) };
    return o;
  }

  function applyFrame(f) {
    var L = f.L;
    // 静态层
    E.VIEWS.forEach(function (v) {
      var op = r3(f.staticOp[v]);
      staticEls[v].setAttribute('opacity', String(op));
    });
    // 折线层
    dom.lineLayer = dom.lineLayer || $('[data-testid="line-layer"]');
    dom.lineLayer.setAttribute('opacity', String(r3(f.lineLayer)));
    model.stationOrder.forEach(function (id) {
      var pth = lineEls[id], ld = f.linesD[id], ln = f.lines[id];
      pth.setAttribute('d', ld.d);
      pth.setAttribute('data-points', String(ld.points));
      pth.setAttribute('opacity', String(r3(ln.opacity)));
      pth.setAttribute('stroke-width', String(r2(ln.width)));
      pth.setAttribute('data-selected', state.station === id ? 'true' : 'false');
    });
    // 月带
    var band = dom.band, b = f.band;
    band.setAttribute('x', String(r2(b.cx - b.w / 2)));
    band.setAttribute('y', String(r2(L.y0 - 6)));
    band.setAttribute('width', String(r2(b.w)));
    band.setAttribute('height', String(r2(L.ph + 12)));
    band.setAttribute('opacity', String(r3(b.opacity)));
    // 月楔
    var wedge = dom.wedge, w = f.wedge;
    wedge.setAttribute('d', E.ringWedgePath(w.angle, f.W, f.H));
    wedge.setAttribute('opacity', String(r3(w.opacity)));
    wedge.setAttribute('data-angle', String(r2(w.angle)));
    // 缺测格
    var cw = L.pw / 12, ch = L.ph / 6, gap = f.compact ? E.GEO.cal.gapC : E.GEO.cal.gap;
    var gx = L.x0 + 7 * cw + gap / 2, gy = L.y0 + 3 * ch + gap / 2, gw = cw - gap, gh = ch - gap;
    dom.ghostRect.setAttribute('x', String(r2(gx)));
    dom.ghostRect.setAttribute('y', String(r2(gy)));
    dom.ghostRect.setAttribute('width', String(r2(gw)));
    dom.ghostRect.setAttribute('height', String(r2(gh)));
    dom.ghostRect.setAttribute('rx', String(r2(Math.min(6, gw * 0.18, gh * 0.18))));
    dom.ghostText.setAttribute('x', String(r2(gx + gw / 2)));
    dom.ghostText.setAttribute('y', String(r2(gy + gh / 2 + 3.6)));
    dom.ghost.setAttribute('opacity', String(r3(f.ghost.opacity)));
    dom.ghost.setAttribute('data-visible', f.ghost.opacity > 0.01 ? 'true' : 'false');
    // 标记
    var sel = state.station;
    model.rows.forEach(function (row) {
      var m = f.marks[row.key], pth = markEls[row.key];
      var isSel = !!(sel && row.station === sel && row.valid);
      pth.setAttribute('d', E.capsulePath(m.cx, m.cy, m.w, m.h, m.r, m.rot));
      pth.setAttribute('opacity', String(r3(m.opacity)));
      pth.setAttribute('fill-opacity', String(r3(m.fillOpacity)));
      pth.setAttribute('stroke', isSel ? E.C.ink : 'none');
      pth.setAttribute('stroke-width', isSel ? String(f.compact ? 1.8 : 2.2) : '0');
      pth.setAttribute('data-cx', String(r2(m.cx)));
      pth.setAttribute('data-cy', String(r2(m.cy)));
      pth.setAttribute('data-w', String(r2(m.w)));
      pth.setAttribute('data-h', String(r2(m.h)));
      pth.setAttribute('data-r', String(r2(m.r)));
      pth.setAttribute('data-rot', String(r2(m.rot)));
      pth.setAttribute('data-opacity', String(r3(m.opacity)));
      pth.setAttribute('data-fill-opacity', String(r3(m.fillOpacity)));
      pth.setAttribute('data-visible', row.valid && m.opacity > 0.01 ? 'true' : 'false');
      pth.setAttribute('data-selected', isSel ? 'true' : 'false');
      pth.setAttribute('data-missing', row.valid ? 'false' : 'true');
    });
    // 潮历数字
    model.rows.forEach(function (row) {
      var m = f.marks[row.key], t = labelEls[row.key];
      var op = row.valid ? f.labelLayer * m.opacity : 0;
      t.setAttribute('x', String(r2(m.cx)));
      t.setAttribute('y', String(r2(m.cy + 3.6)));
      t.setAttribute('opacity', String(r3(op)));
      t.setAttribute('data-visible', op > 0.05 ? 'true' : 'false');
    });
  }

  function cancelAnim() {
    if (anim && anim.raf) cancelAnimationFrame(anim.raf);
    anim = null;
    animating = false;
    document.body.dataset.animating = 'false';
  }

  function animateTo(target, dur) {
    if (anim && anim.raf) cancelAnimationFrame(anim.raf);
    anim = null;
    if (!cur || dur <= 0 || reduced) {
      cur = target;
      applyFrame(cur);
      animating = false;
      document.body.dataset.animating = 'false';
      return;
    }
    anim = { from: cur, to: target, start: performance.now(), dur: dur, raf: 0 };
    animating = true;
    document.body.dataset.animating = 'true';
    var tick = function () {
      if (!anim) return;
      var t = Math.min(1, (performance.now() - anim.start) / anim.dur);
      var e = 1 - Math.pow(1 - t, 3);
      cur = lerpFrame(anim.from, anim.to, e);
      applyFrame(cur);
      if (t < 1) {
        anim.raf = requestAnimationFrame(tick);
      } else {
        cur = anim.to;
        applyFrame(cur);
        anim = null;
        animating = false;
        document.body.dataset.animating = 'false';
      }
    };
    anim.raf = requestAnimationFrame(tick);
  }

  function refreshTarget(dur, opts) {
    var target = E.buildFrame(model, state, W, compact);
    animateTo(target, dur);
  }

  // ---------- 状态变更入口 ----------
  function setState(patch, opts) {
    opts = opts || {};
    var old = state;
    var next = E.normalizeState({
      view: patch.view !== undefined ? patch.view : old.view,
      month: patch.month !== undefined ? patch.month : old.month,
      station: patch.station !== undefined ? patch.station : old.station
    });
    var dView = next.view !== old.view, dMonth = next.month !== old.month, dStation = next.station !== old.station;
    if (!dView && !dMonth && !dStation) { writeHash(); return; }
    state = next;
    hideTooltip();
    updateStateDom();
    writeHash();
    var dur = 0;
    if (opts.source === 'mark') dur = E.GEO.clickMs;
    else if (dView) dur = E.GEO.viewMs;
    else if (dMonth) dur = E.GEO.monthMs;
    else if (dStation) dur = E.GEO.selectMs;
    if (opts.resetTimer && playing) restartTimer();
    refreshTarget(dur);
  }

  function toggleStation(id) {
    if (state.station === id) setState({ station: '' }, { source: 'legend' });
    else setState({ station: id }, { source: 'legend' });
  }
  function onMarkClick(row) {
    if (!row.valid) return;
    hideTooltip();
    var monthChanged = row.month !== state.month;
    if (state.station === row.station) setState({ month: row.month, station: '' }, { source: 'mark', resetTimer: monthChanged });
    else setState({ month: row.month, station: row.station }, { source: 'mark', resetTimer: monthChanged });
  }

  // ---------- 播放 ----------
  function playInterval() { return reduced ? E.GEO.reducedPlayMs : E.GEO.play[String(speed)]; }
  function clearTimer() { if (timer) { clearTimeout(timer); timer = null; } }
  function restartTimer() { if (!playing) return; clearTimer(); timer = setTimeout(tickPlay, playInterval()); }
  function tickPlay() {
    timer = null;
    if (!playing) return;
    var next = state.month === 12 ? 1 : state.month + 1;
    setState({ month: next }, { source: 'play' });
    if (playing) timer = setTimeout(tickPlay, playInterval());
  }
  function togglePlay() {
    playing = !playing;
    clearTimer();
    if (playing) timer = setTimeout(tickPlay, playInterval());
    updatePlayDom();
  }

  // ---------- URL / 复制 / 导出 ----------
  function applyFromHash() {
    var parsed = E.parseHash(location.hash);
    var canon = E.canonicalHash(parsed);
    var changed = parsed.view !== state.view || parsed.month !== state.month || parsed.station !== state.station;
    if (changed) {
      state = parsed;
      hideTooltip();
      updateStateDom();
    }
    cancelAnim();
    cur = E.buildFrame(model, state, W, compact);
    applyFrame(cur);
    if (location.hash !== canon) {
      try { history.replaceState(null, '', canon); } catch (e) { location.hash = canon; }
    }
  }
  function copyLink() {
    var url = location.href;
    function setStatus(ok) {
      dom.linkStatus.textContent = ok ? '链接已复制' : '复制失败，请手动复制：' + url;
    }
    function fallback() {
      var ok = false;
      try {
        var ta = document.createElement('textarea');
        ta.value = url;
        ta.setAttribute('readonly', '');
        ta.style.position = 'fixed';
        ta.style.left = '-9999px';
        ta.style.top = '0';
        document.body.appendChild(ta);
        ta.select();
        ok = document.execCommand('copy');
        document.body.removeChild(ta);
      } catch (e) { ok = false; }
      setStatus(!!ok);
    }
    try {
      if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
        navigator.clipboard.writeText(url).then(function () { setStatus(true); }, function () { fallback(); });
      } else { fallback(); }
    } catch (e) { fallback(); }
  }
  function download(name, mime, text) {
    var blob = new Blob([text], { type: mime });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = name;
    a.style.display = 'none';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(url); }, 1500);
  }
  function exportSvgFile() {
    var name = 'egret-bay-tide-2026-' + state.view + '-m' + state.month + '.svg';
    var svg = E.exportSvg(model, state);
    download(name, 'image/svg+xml;charset=utf-8', svg);
    dom.exportStatus.textContent = '已导出 SVG：' + name;
  }
  function exportCsvFile() {
    var name = 'egret-bay-tide-2026.csv';
    download(name, 'text/csv;charset=utf-8', E.csvText(model));
    dom.exportStatus.textContent = '已导出 CSV：' + name;
  }

  // ---------- 布局 ----------
  function relayout(snap) {
    var wrapW = Math.round(dom.chartWrap.clientWidth) || 860;
    if (wrapW < 280) wrapW = 280;
    var newCompact = wrapW < E.GEO.compactBelow;
    if (!snap && wrapW === W && newCompact === compact) return;
    W = wrapW;
    compact = newCompact;
    H = E.dims(W, compact).H;
    dom.chart.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    dom.chart.setAttribute('width', String(W));
    dom.chart.setAttribute('height', String(H));
    var L = E.layout(W, H, compact);
    E.VIEWS.forEach(function (v) { staticEls[v].innerHTML = E.staticLayer(v, L, model); });
    cancelAnim();
    cur = E.buildFrame(model, state, W, compact);
    applyFrame(cur);
    // 数字字号随布局
    model.rows.forEach(function (row) { labelEls[row.key].setAttribute('font-size', compact ? '10' : '10.5'); });
  }

  // ---------- 事件 ----------
  function onTabsKey(e) {
    var k = e.key;
    if (k !== 'ArrowLeft' && k !== 'ArrowRight' && k !== 'Home' && k !== 'End') return;
    e.preventDefault();
    var i = E.VIEWS.indexOf(state.view), n = i;
    if (k === 'ArrowLeft') n = (i + E.VIEWS.length - 1) % E.VIEWS.length;
    else if (k === 'ArrowRight') n = (i + 1) % E.VIEWS.length;
    else if (k === 'Home') n = 0;
    else if (k === 'End') n = E.VIEWS.length - 1;
    var v = E.VIEWS[n];
    setState({ view: v }, { source: 'tab' });
    tabEls[v].focus();
  }
  function onMonthsKey(e) {
    var k = e.key;
    if (k !== 'ArrowLeft' && k !== 'ArrowRight' && k !== 'ArrowUp' && k !== 'ArrowDown' && k !== 'Home' && k !== 'End') return;
    e.preventDefault();
    var i = state.month, n = i;
    if (k === 'ArrowLeft' || k === 'ArrowUp') n = i === 1 ? 12 : i - 1;
    else if (k === 'ArrowRight' || k === 'ArrowDown') n = i === 12 ? 1 : i + 1;
    else if (k === 'Home') n = 1;
    else if (k === 'End') n = 12;
    setState({ month: n }, { source: 'month', resetTimer: true });
    monthEls[n].focus();
  }
  function onChartKey(e) {
    var k = e.key;
    if (k === 'ArrowLeft' || k === 'ArrowRight') {
      e.preventDefault();
      var n = monthWrap(state.month + (k === 'ArrowLeft' ? -1 : 1));
      setState({ month: n }, { source: 'keyboard', resetTimer: true });
    } else if (k === 'Home' || k === 'End') {
      e.preventDefault();
      setState({ month: k === 'Home' ? 1 : 12 }, { source: 'keyboard', resetTimer: true });
    } else if (k >= '1' && k <= '5') {
      e.preventDefault();
      setState({ view: E.VIEWS[Number(k) - 1] }, { source: 'keyboard' });
    } else if (k === ' ' || k === 'Spacebar' || k === 'p' || k === 'P') {
      e.preventDefault();
      togglePlay();
    }
  }
  function onDocKey(e) {
    if (e.key === 'Escape' || e.key === 'Esc') {
      hideTooltip();
      if (state.station) setState({ station: '' }, { source: 'action' });
    }
  }
  function onTableToggle() {
    var wrap = dom.tableWrap, btn = dom.tableToggle;
    var open = wrap.hidden;
    wrap.hidden = !open;
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    btn.textContent = open ? '收起数据表' : '展开数据表';
  }

  // ---------- 初始化 ----------
  function init() {
    dom.chart = $('#chart');
    dom.chartWrap = $('[data-testid="chart-wrap"]');
    dom.tabs = $('[data-testid="view-tabs"]');
    dom.months = $('[data-testid="month-group"]');
    dom.legend = $('[data-testid="legend"]');
    dom.kpis = $('[data-testid="kpis"]');
    dom.title = $('[data-testid="chart-title"]');
    dom.eyebrow = $('[data-testid="view-eyebrow"]');
    dom.subtitle = $('[data-testid="view-subtitle"]');
    dom.hint = $('[data-testid="view-hint"]');
    dom.insight = $('[data-testid="insight"]');
    dom.live = $('[data-testid="live-status"]');
    dom.desc = $('#chart-desc');
    dom.play = $('[data-testid="play-toggle"]');
    dom.speed = $('[data-testid="speed-select"]');
    dom.station = $('[data-testid="station-detail"]');
    dom.tooltip = $('[data-testid="tooltip"]');
    dom.copy = $('[data-testid="copy-link"]');
    dom.skip = $('.skip');
    dom.exportSvg = $('[data-testid="export-svg"]');
    dom.exportCsv = $('[data-testid="export-csv"]');
    dom.linkStatus = $('[data-testid="link-status"]');
    dom.exportStatus = $('[data-testid="export-status"]');
    dom.tableWrap = $('[data-testid="data-table-wrap"]');
    dom.table = $('[data-testid="data-table"]');
    dom.tableHead = dom.table.tHead;
    dom.tableBody = dom.table.tBodies[0];
    dom.tableCaption = dom.table.caption;
    dom.tableToggle = $('[data-testid="table-toggle"]');

    reduced = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
    state = E.parseHash(location.hash);
    buildChrome();
    buildSvg();
    updateStateDom();
    updatePlayDom();

    dom.tabs.addEventListener('keydown', onTabsKey);
    dom.months.addEventListener('keydown', onMonthsKey);
    dom.chart.addEventListener('keydown', onChartKey);
    document.addEventListener('keydown', onDocKey);
    dom.play.addEventListener('click', togglePlay);
    dom.speed.addEventListener('change', function () {
      speed = Number(dom.speed.value) || 1;
      if (playing) restartTimer();
    });
    dom.copy.addEventListener('click', copyLink);
    dom.exportSvg.addEventListener('click', exportSvgFile);
    dom.exportCsv.addEventListener('click', exportCsvFile);
    dom.tableToggle.addEventListener('click', onTableToggle);
    if (dom.skip) {
      dom.skip.addEventListener('click', function (ev) {
        ev.preventDefault();
        var m = document.getElementById('main');
        if (m) { m.focus({ preventScroll: true }); m.scrollIntoView({ block: 'start' }); }
      });
    }
    window.addEventListener('hashchange', applyFromHash);

    relayout(true);
    document.body.dataset.animating = 'false';
    document.body.dataset.ready = 'true';
    writeHash();
    if (window.ResizeObserver) {
      var ro = new ResizeObserver(function () { relayout(false); });
      ro.observe(dom.chartWrap);
    }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
