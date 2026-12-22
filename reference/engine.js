/* 一湾潮水 · 2026 鹭湾潮汐年鉴 — 纯计算引擎
 *
 * 职责：原始数据 → 派生口径（潮差 / 站年均 / 距平 / 湾均 / 大潮日占比）、
 * 五视图几何（年轮 / 潮线 / 潮历 / 潮位 / 温潮）、文案、CSV、独立导出 SVG。
 * 不触碰 DOM；所有随机性为零，几何与文案均由原始字段确定性推导。
 */
(function (global) {
  'use strict';

  // ---------- 视觉常量（与 input/design/tokens.json 一致） ----------
  var C = {
    paper: '#F4EEE2',
    card: '#FBF8F1',
    ink: '#1E2B2F',
    muted: '#5C6B70',
    rule: '#D8CEBC',
    accent: '#C4472F',
    sea: '#0B6E75',
    grid: 'rgba(30,43,47,0.12)',
    axis: 'rgba(30,43,47,0.42)',
    note: '#6A6253',
    ghostFill: '#EFE7D8',
    ghostStroke: '#B9AE99',
    ghostText: '#7A6F5B',
    band: '#C4472F',
    wedge: '#C4472F'
  };
  var FONT = {
    serif: "'Noto Serif SC','STSong','Songti SC','SimSun',serif",
    sans: "'Noto Sans SC','Microsoft YaHei','PingFang SC','Segoe UI',sans-serif",
    num: "'Bahnschrift','DIN Alternate','Noto Sans SC','Segoe UI',sans-serif"
  };

  var VIEWS = ['ring', 'line', 'calendar', 'range', 'scatter'];
  var VIEW_META = {
    ring: {
      label: '年轮', subtitle: '六条年轮，一湾潮水的十二个月',
      hint: '由内向外依次为外海、北岬、灯塔、盐田、白鹭渡、内湾；每站一条环，环长 = 当月月最大潮差（0–5.2 m 比例）；朱砂扇形标出当前月份。'
    },
    line: {
      label: '潮线', subtitle: '六站十二个月的潮差起伏',
      hint: '横轴 1–12 月，纵轴月最大潮差 2.4–5.0 m；每站一条折线，放大的圆点是当前月份，朱砂色带标出当月；盐田站 8 月缺测处断线。'
    },
    calendar: {
      label: '潮历', subtitle: '六站 × 十二月：潮差矩阵',
      hint: '行 = 六站（上→下：外海→内湾），列 = 十二月；色深与格内数字 = 月最大潮差；8 月盐田站缺测以斜线格表示。'
    },
    range: {
      label: '潮位', subtitle: '高低潮位带：一月里的起落',
      hint: '横轴 1–12 月，纵轴潮位 0–6 m（站基面）；每月六根潮位带并排，从当月最低潮位画到最高潮位，带长 = 月最大潮差。'
    },
    scatter: {
      label: '温潮', subtitle: '水温 × 潮差：哪个月最“暖而潮大”',
      hint: '横轴海水月均温 8–32 ℃，纵轴月最大潮差 2.4–5.0 m；气泡面积 = 大潮天数（6–9 天）；虚线为湾年均潮差 3.61 m 与湾年均水温 18.8 ℃。'
    }
  };
  var DEFAULT_STATE = { view: 'ring', month: 9, station: '' };

  var GEO = {
    heights: { desktop: 420, compact: 380 },
    pad: { desktop: { l: 52, r: 22, t: 30, b: 40 }, compact: { l: 38, r: 14, t: 26, b: 34 } },
    compactBelow: 700,
    viewMs: 600, monthMs: 480, selectMs: 260, clickMs: 280,
    play: { '1': 1600, '2': 800, '0.5': 3200 }, reducedPlayMs: 1600,
    ring: { ro: 0.40, r0: 0.30, dr: 0.095, lenBase: 0.04, lenK: 0.15, vmax: 5.2, half: 14, inner: 0.24, outer: 0.965 },
    line: { vmin: 2.4, vmax: 5.0, rBase: 4.6, rFocus: 7.0, rBaseC: 3.8, rFocusC: 5.5 },
    cal: { heatMin: 2.4, heatMax: 5.0, alpha0: 0.18, alphaK: 0.50, gap: 4, gapC: 2, textMinCell: 46 },
    range: { vmin: 0, vmax: 6.0, w: 4.6, wC: 2.6, dx: 7.2, dxC: 3.4 },
    scatter: { xmin: 8, xmax: 32, ymin: 2.4, ymax: 5.0, rBase: 4.0, rStep: 1.0, rDays0: 6, rC: 0.82 }
  };

  // ---------- 小工具 ----------
  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function p(v) { // 路径数值：2 位小数，去尾零
    var s = (Math.round(v * 100) / 100).toFixed(2);
    s = s.replace(/\.?0+$/, '');
    return s === '-0' ? '0' : s;
  }
  function n2(v) { return Math.round(v * 100) / 100; }
  function n3(v) { return Math.round(v * 1000) / 1000; }
  function fmtCents(c) { return (c / 100).toFixed(2); }
  function fmtSignedCents(c) {
    if (c > 0) return '+' + fmtCents(c);
    if (c < 0) return '-' + fmtCents(-c);
    return '0.00';
  }
  function fmtTenths(t) { return (t / 10).toFixed(1); }
  function fmtShare(t) { return (t / 10).toFixed(1); }
  // 非负半入：整数分子 / 整数分母 → 保留 2 位小数（返回“分”整数）
  function meanToCents(sumCents, n) { return Math.floor((2 * sumCents + n) / (2 * n)); }
  // 非负半入：整数分子 / 整数分母 → 保留 1 位小数（返回“十分位”整数）
  function meanToTenths(sumTenths, n) { return Math.floor((2 * sumTenths + n) / (2 * n)); }

  // ---------- 建模：原始数据 → 全部派生口径（唯一真源） ----------
  function buildModel(data) {
    var meta = data.meta, stations = data.stations, rawRows = data.rows;
    var stationById = {}, stationOrder = [];
    stations.forEach(function (st, i) {
      var copy = Object.assign({}, st, { index: i });
      stationById[st.id] = copy;
      stationOrder.push(st.id);
    });
    var rows = [], byKey = {}, byStation = {};
    stationOrder.forEach(function (id) { byStation[id] = []; });
    rawRows.forEach(function (r) {
      var valid = Number(r.valid_days) > 0 && r.high_tide_m != null && r.low_tide_m != null;
      var highCents = valid ? Math.round(Number(r.high_tide_m) * 100) : null;
      var lowCents = valid ? Math.round(Number(r.low_tide_m) * 100) : null;
      var sstTenths = valid && r.sst_c != null ? Math.round(Number(r.sst_c) * 10) : null;
      var row = {
        key: r.station_id + '-m' + r.month,
        station: r.station_id, month: Number(r.month), valid: valid,
        highCents: highCents, lowCents: lowCents,
        rangeCents: valid ? highCents - lowCents : null,
        sstTenths: sstTenths,
        spring: valid ? Number(r.spring_days) : null,
        storm: valid ? Number(r.storm_surges) : null,
        validDays: Number(r.valid_days) || 0,
        missing: !valid
      };
      rows.push(row);
      byKey[row.key] = row;
      byStation[row.station].push(row);
    });

    // 站年均潮差（缺测月不计；半入 2 位）；站内峰值取较早月份。
    var stationStats = {};
    stationOrder.forEach(function (id) {
      var rs = byStation[id];
      var validRows = rs.filter(function (r) { return r.valid; });
      var sumCents = validRows.reduce(function (a, r) { return a + r.rangeCents; }, 0);
      var meanCents = meanToCents(sumCents, validRows.length);
      var peakCents = Math.max.apply(null, validRows.map(function (r) { return r.rangeCents; }));
      var peakMonths = validRows.filter(function (r) { return r.rangeCents === peakCents; })
        .map(function (r) { return r.month; }).sort(function (a, b) { return a - b; });
      var highCents = Math.max.apply(null, validRows.map(function (r) { return r.highCents; }));
      var highMonths = validRows.filter(function (r) { return r.highCents === highCents; })
        .map(function (r) { return r.month; }).sort(function (a, b) { return a - b; });
      var warmTenths = Math.max.apply(null, validRows.map(function (r) { return r.sstTenths; }));
      var warmMonths = validRows.filter(function (r) { return r.sstTenths === warmTenths; })
        .map(function (r) { return r.month; }).sort(function (a, b) { return a - b; });
      stationStats[id] = {
        meanCents: meanCents, meanStr: fmtCents(meanCents),
        peakCents: peakCents, peakStr: fmtCents(peakCents),
        peakMonths: peakMonths, peakMonth: peakMonths[0],
        highCents: highCents, highStr: fmtCents(highCents),
        highMonths: highMonths, highMonth: highMonths[0],
        warmTenths: warmTenths, warmStr: fmtTenths(warmTenths),
        warmMonths: warmMonths, warmMonth: warmMonths[0],
        springTotal: validRows.reduce(function (a, r) { return a + r.spring; }, 0),
        stormTotal: validRows.reduce(function (a, r) { return a + r.storm; }, 0),
        validMonths: validRows.length,
        missingMonths: rs.filter(function (r) { return !r.valid; }).map(function (r) { return r.month; }).sort(function (a, b) { return a - b; })
      };
    });

    // 月统计
    var monthStats = [];
    for (var m = 1; m <= 12; m += 1) {
      var rs = rows.filter(function (r) { return r.month === m && r.valid; });
      var sumCents = rs.reduce(function (a, r) { return a + r.rangeCents; }, 0);
      var bayCents = meanToCents(sumCents, rs.length);
      var maxCents = Math.max.apply(null, rs.map(function (r) { return r.rangeCents; }));
      var minCents = Math.min.apply(null, rs.map(function (r) { return r.rangeCents; }));
      var top = rs.filter(function (r) { return r.rangeCents === maxCents; })
        .map(function (r) { return r.station; }).sort(function (a, b) { return stationById[a].index - stationById[b].index; });
      var minIds = rs.filter(function (r) { return r.rangeCents === minCents; })
        .map(function (r) { return r.station; }).sort(function (a, b) { return stationById[a].index - stationById[b].index; });
      var highCents = Math.max.apply(null, rs.map(function (r) { return r.highCents; }));
      var highIds = rs.filter(function (r) { return r.highCents === highCents; })
        .map(function (r) { return r.station; }).sort(function (a, b) { return stationById[a].index - stationById[b].index; });
      var lowCents = Math.min.apply(null, rs.map(function (r) { return r.lowCents; }));
      var lowIds = rs.filter(function (r) { return r.lowCents === lowCents; })
        .map(function (r) { return r.station; }).sort(function (a, b) { return stationById[a].index - stationById[b].index; });
      var sstSum = rs.reduce(function (a, r) { return a + r.sstTenths; }, 0);
      var sstMean = meanToTenths(sstSum, rs.length);
      var warmTenths = Math.max.apply(null, rs.map(function (r) { return r.sstTenths; }));
      var warmIds = rs.filter(function (r) { return r.sstTenths === warmTenths; })
        .map(function (r) { return r.station; }).sort(function (a, b) { return stationById[a].index - stationById[b].index; });
      monthStats.push({
        month: m, n: rs.length, sumCents: sumCents, bayCents: bayCents, bayStr: fmtCents(bayCents),
        maxCents: maxCents, maxStr: fmtCents(maxCents), top: top, minCents: minCents, minStr: fmtCents(minCents), minIds: minIds,
        highCents: highCents, highStr: fmtCents(highCents), highIds: highIds,
        lowCents: lowCents, lowStr: fmtCents(lowCents), lowIds: lowIds,
        sstMeanTenths: sstMean, sstMeanStr: fmtTenths(sstMean),
        warmTenths: warmTenths, warmStr: fmtTenths(warmTenths), warmIds: warmIds
      });
    }

    // 湾年聚合（仅有效站月；缺测不参与）
    var validRows = rows.filter(function (r) { return r.valid; });
    var totalRangeCents = validRows.reduce(function (a, r) { return a + r.rangeCents; }, 0);
    var bayMeanCents = meanToCents(totalRangeCents, validRows.length);
    var totalSstTenths = validRows.reduce(function (a, r) { return a + r.sstTenths; }, 0);
    var baySstTenths = meanToTenths(totalSstTenths, validRows.length);

    var yearMaxCents = Math.max.apply(null, validRows.map(function (r) { return r.rangeCents; }));
    var yearMaxList = validRows.filter(function (r) { return r.rangeCents === yearMaxCents; })
      .map(function (r) { return { station: r.station, month: r.month }; })
      .sort(function (a, b) {
        return (stationById[a.station].index - stationById[b.station].index) || (a.month - b.month);
      });
    var highMaxCents = Math.max.apply(null, validRows.map(function (r) { return r.highCents; }));
    var highMaxList = validRows.filter(function (r) { return r.highCents === highMaxCents; })
      .map(function (r) { return { station: r.station, month: r.month }; })
      .sort(function (a, b) { return (stationById[a.station].index - stationById[b.station].index) || (a.month - b.month); });
    var lowMinCents = Math.min.apply(null, validRows.map(function (r) { return r.lowCents; }));
    var lowMinList = validRows.filter(function (r) { return r.lowCents === lowMinCents; })
      .map(function (r) { return { station: r.station, month: r.month }; })
      .sort(function (a, b) { return (stationById[a.station].index - stationById[b.station].index) || (a.month - b.month); });
    var warmMaxTenths = Math.max.apply(null, validRows.map(function (r) { return r.sstTenths; }));
    var warmMaxList = validRows.filter(function (r) { return r.sstTenths === warmMaxTenths; })
      .map(function (r) { return { station: r.station, month: r.month }; })
      .sort(function (a, b) { return (stationById[a.station].index - stationById[b.station].index) || (a.month - b.month); });
    var stormTotal = validRows.reduce(function (a, r) { return a + r.storm; }, 0);
    var missingList = rows.filter(function (r) { return !r.valid; }).map(function (r) { return { station: r.station, month: r.month }; });

    return {
      meta: meta, stations: stations, stationOrder: stationOrder, stationById: stationById,
      rows: rows, byKey: byKey, byStation: byStation,
      stationStats: stationStats, monthStats: monthStats,
      bayMeanCents: bayMeanCents, bayMeanStr: fmtCents(bayMeanCents),
      baySstTenths: baySstTenths, baySstStr: fmtTenths(baySstTenths),
      totalRangeCents: totalRangeCents, totalSstTenths: totalSstTenths, validCount: validRows.length,
      yearMaxCents: yearMaxCents, yearMaxStr: fmtCents(yearMaxCents), yearMaxList: yearMaxList,
      highMaxCents: highMaxCents, highMaxStr: fmtCents(highMaxCents), highMaxList: highMaxList,
      lowMinCents: lowMinCents, lowMinStr: fmtCents(lowMinCents), lowMinList: lowMinList,
      warmMaxTenths: warmMaxTenths, warmMaxStr: fmtTenths(warmMaxTenths), warmMaxList: warmMaxList,
      stormTotal: stormTotal, missingList: missingList
    };
  }

  // ---------- 文案 ----------
  function namesOf(model, ids) { return ids.map(function (id) { return model.stationById[id].name; }).join(' / '); }
  function topDesc(model, ids) { return ids.length > 1 ? namesOf(model, ids) + '（并列）' : namesOf(model, ids); }
  function monthLabel(m) { return m + ' 月'; }
  function yearMaxPhrase(model) {
    var parts = model.yearMaxList.map(function (e) { return model.stationById[e.station].name + ' ' + e.month + ' 月'; });
    return parts.join('与') + (parts.length > 1 ? '并列' : '');
  }
  function warmMaxPhrase(model) {
    return model.warmMaxList.map(function (e) { return model.stationById[e.station].name + ' ' + e.month + ' 月'; }).join(' / ')
      + (model.warmMaxList.length > 1 ? '（并列）' : '');
  }

  function insight(model, state) {
    var ms = model.monthStats[state.month - 1];
    var top = topDesc(model, ms.top);
    var minName = namesOf(model, ms.minIds);
    var lowName = namesOf(model, ms.lowIds);
    var warmDesc = topDesc(model, ms.warmIds);
    var m = state.month;
    var missFull = m === 8 ? ' 盐田站 8 月缺测，湾均按 5 站计。' : '';
    var missShort = m === 8 ? ' 盐田站 8 月缺测。' : '';
    if (state.view === 'ring') {
      return monthLabel(m) + '年轮：湾均潮差 ' + ms.bayStr + ' m，' + top + ' ' + ms.maxStr + ' m 最高，' + minName + ' ' + ms.minStr
        + ' m 最低；全年最大潮差 ' + model.yearMaxStr + ' m 由' + yearMaxPhrase(model) + '。' + missFull;
    }
    if (state.view === 'line') {
      var diff = fmtSignedCents(ms.bayCents - model.bayMeanCents);
      return monthLabel(m) + '潮线：湾均 ' + ms.bayStr + ' m（较全年均值 ' + model.bayMeanStr + ' m ' + diff + '）；' + top + ' ' + ms.maxStr
        + ' m 最高，' + minName + ' ' + ms.minStr + ' m 最低。' + missFull;
    }
    if (state.view === 'calendar') {
      return monthLabel(m) + '潮历：' + top + ' ' + ms.maxStr + ' m 色最深，' + minName + ' ' + ms.minStr + ' m 最浅；当月 ' + ms.n
        + ' 站有效，湾均 ' + ms.bayStr + ' m。' + missShort;
    }
    if (state.view === 'range') {
      return monthLabel(m) + '潮位带：' + namesOf(model, ms.highIds) + ' ' + ms.highStr + ' m 最高，' + lowName + ' ' + ms.lowStr
        + ' m 最低；最大潮差 ' + top + ' ' + ms.maxStr + ' m。' + missShort;
    }
    return monthLabel(m) + '温潮：湾均水温 ' + ms.sstMeanStr + ' ℃、湾均潮差 ' + ms.bayStr + ' m；' + warmDesc + ' ' + ms.warmStr
      + ' ℃ 最暖，' + top + ' ' + ms.maxStr + ' m 潮差最大。' + missFull;
  }

  function chartTitle(state) { return VIEW_META[state.view].label + ' · ' + monthLabel(state.month); }
  function liveText(model, state) {
    var t = '当前：' + VIEW_META[state.view].label + ' · ' + monthLabel(state.month);
    if (state.station) t += ' · 已选' + model.stationById[state.station].name;
    return t;
  }
  function chartDesc(model, state) {
    var extra = state.station ? ' 已选' + model.stationById[state.station].name + '。' : '';
    return VIEW_META[state.view].label + '视图 · ' + monthLabel(state.month) + '：' + insight(model, state) + extra
      + ' 键盘：方向键切月，1–5 切视图，空格播放或暂停，Esc 取消选中。';
  }

  function tooltipText(model, key) {
    var row = model.byKey[key];
    if (!row || !row.valid) return '';
    var st = model.stationById[row.station];
    var anom = row.rangeCents - model.stationStats[row.station].meanCents;
    return [
      st.name + ' · ' + row.month + ' 月',
      '月最大潮差 ' + fmtCents(row.rangeCents) + ' m（' + fmtSignedCents(anom) + '）',
      '最高潮位 ' + fmtCents(row.highCents) + ' m · 最低潮位 ' + fmtCents(row.lowCents) + ' m',
      '海水均温 ' + fmtTenths(row.sstTenths) + ' ℃ · 大潮 ' + row.spring + ' 天',
      '风暴潮 ' + row.storm + ' 次 · 有效观测 ' + row.validDays + ' 天'
    ].join('\n');
  }

  function stationDetail(model, state) {
    var sid = state.station || model.stationOrder[0];
    var st = model.stationById[sid], ss = model.stationStats[sid];
    var cov = '有效观测 ' + ss.validMonths + ' 个月 · ' + (ss.missingMonths.length ? ss.missingMonths.map(function (m) { return m + ' 月缺测'; }).join('、') : '无缺测');
    return {
      station: sid, chip: state.station ? '已选中' : '年均领跑',
      name: st.name, code: st.id.toUpperCase(), site: st.site + ' · ' + st.kind + ' · ' + st.substrate, note: st.note,
      metrics: [
        { label: '年均潮差', value: ss.meanStr, unit: 'm', sub: '' },
        { label: '年最大潮差', value: ss.peakStr, unit: 'm', sub: ss.peakMonth + ' 月' },
        { label: '最高潮位', value: ss.highStr, unit: 'm', sub: ss.highMonth + ' 月' },
        { label: '最暖站月', value: ss.warmStr, unit: '℃', sub: ss.warmMonth + ' 月' },
        { label: '大潮天合计', value: String(ss.springTotal), unit: '天', sub: '' },
        { label: '风暴潮合计', value: String(ss.stormTotal), unit: '次', sub: '' }
      ],
      coverage: cov
    };
  }

  function kpis(model) {
    var yMaxStation = model.yearMaxList.map(function (e) { return model.stationById[e.station].short + ' ' + e.month + ' 月'; }).join(' / ')
      + (model.yearMaxList.length > 1 ? '（并列）' : '');
    var warm = model.warmMaxList.map(function (e) { return model.stationById[e.station].short + ' ' + e.month + ' 月'; }).join(' / ')
      + (model.warmMaxList.length > 1 ? '（并列）' : '');
    function one(list) { return list.map(function (e) { return model.stationById[e.station].short + ' ' + e.month + ' 月'; }).join(' / '); }
    return [
      { key: 'bay-mean', label: '湾年均潮差', value: model.bayMeanStr, unit: 'm', sub: model.validCount + ' 个有效站月' },
      { key: 'year-max', label: '年最大潮差', value: model.yearMaxStr, unit: 'm', sub: yMaxStation },
      { key: 'high', label: '最高潮位', value: model.highMaxStr, unit: 'm', sub: one(model.highMaxList) },
      { key: 'low', label: '最低潮位', value: model.lowMinStr, unit: 'm', sub: one(model.lowMinList) },
      { key: 'warm', label: '最暖站月', value: model.warmMaxStr, unit: '℃', sub: warm },
      { key: 'storm', label: '风暴潮次数', value: String(model.stormTotal), unit: '次', sub: '6 站合计 · 缺测 ' + model.missingList.length + ' 站月' }
    ];
  }

  // ---------- 坐标与几何 ----------
  function layout(W, H, compact) {
    var pad = compact ? GEO.pad.compact : GEO.pad.desktop;
    var x0 = pad.l, y0 = pad.t, x1 = W - pad.r, y1 = H - pad.b;
    return { W: W, H: H, compact: compact, x0: x0, y0: y0, x1: x1, y1: y1, pw: x1 - x0, ph: y1 - y0 };
  }
  function monthX(L, m) { return L.x0 + (m - 1) * L.pw / 11; }
  function cellX(L, m) { return L.x0 + (m - 0.5) * L.pw / 12; }
  function lineY(L, v) { return L.y0 + (GEO.line.vmax - v) / (GEO.line.vmax - GEO.line.vmin) * L.ph; }
  function rangeY(L, v) { return L.y0 + (GEO.range.vmax - v) / (GEO.range.vmax - GEO.range.vmin) * L.ph; }
  function scatterX(L, v) { return L.x0 + (v - GEO.scatter.xmin) / (GEO.scatter.xmax - GEO.scatter.xmin) * L.pw; }
  function scatterY(L, v) { return L.y0 + (GEO.scatter.ymax - v) / (GEO.scatter.ymax - GEO.scatter.ymin) * L.ph; }
  function monthAngle(m) { return -90 + (m - 1) * 30; }
  function dims(W, compact, H) { return { W: W, H: H || (compact ? GEO.heights.compact : GEO.heights.desktop), compact: compact }; }

  function ringLayout(W, H) {
    var Ro = Math.min(W, H) * GEO.ring.ro;
    return { Ro: Ro, cx: W / 2, cy: H / 2, labelR: Ro + Math.max(12, Ro * 0.085) };
  }

  function markTargets(model, state, L) {
    var view = state.view, compact = L.compact;
    var out = {};
    var ring = ringLayout(L.W, L.H);
    var cellW = L.pw / 12, cellH = L.ph / 6;
    var gap = compact ? GEO.cal.gapC : GEO.cal.gap;
    var rBase = compact ? GEO.line.rBaseC : GEO.line.rBase;
    var rFocus = compact ? GEO.line.rFocusC : GEO.line.rFocus;
    var rw = compact ? GEO.range.wC : GEO.range.w;
    var rdx = compact ? GEO.range.dxC : GEO.range.dx;
    var sScale = compact ? GEO.scatter.rC : 1;
    model.rows.forEach(function (row) {
      var st = model.stationById[row.station];
      var k = st.index;
      var focus = row.month === state.month;
      var g;
      if (view === 'ring') {
        var valM = row.valid ? row.rangeCents / 100 : model.stationStats[row.station].meanCents / 100;
        var r0 = (GEO.ring.r0 + GEO.ring.dr * k) * ring.Ro;
        var len = ring.Ro * (GEO.ring.lenBase + GEO.ring.lenK * valM / GEO.ring.vmax);
        var mid = r0 + len / 2;
        var ang = monthAngle(row.month) * Math.PI / 180;
        g = { cx: ring.cx + mid * Math.cos(ang), cy: ring.cy + mid * Math.sin(ang), w: len, h: Math.max(5, ring.Ro * 0.042), r: Math.max(5, ring.Ro * 0.042) / 2, rot: monthAngle(row.month) };
      } else if (view === 'line') {
        var valL = row.valid ? row.rangeCents / 100 : model.stationStats[row.station].meanCents / 100;
        var rad = focus ? rFocus : rBase;
        g = { cx: monthX(L, row.month), cy: lineY(L, valL), w: rad * 2, h: rad * 2, r: rad, rot: 0 };
      } else if (view === 'calendar') {
        g = {
          cx: cellX(L, row.month), cy: L.y0 + (k + 0.5) * cellH,
          w: cellW - gap, h: cellH - gap, r: Math.min(6, (cellW - gap) * 0.18, (cellH - gap) * 0.18), rot: 0
        };
      } else if (view === 'range') {
        var hc = row.valid ? row.highCents / 100 : model.stationStats[row.station].meanCents / 100;
        var lc = row.valid ? row.lowCents / 100 : model.stationStats[row.station].meanCents / 100;
        var yHi = rangeY(L, hc), yLo = rangeY(L, lc);
        g = {
          cx: cellX(L, row.month) + (k - 2.5) * rdx, cy: (yHi + yLo) / 2,
          w: rw, h: Math.max(1, Math.abs(yLo - yHi)), r: rw / 2, rot: 0
        };
      } else {
        var mx = row.valid ? row.sstTenths / 10 : model.baySstTenths / 10;
        var my = row.valid ? row.rangeCents / 100 : model.stationStats[row.station].meanCents / 100;
        var days = row.valid ? row.spring : GEO.scatter.rDays0;
        var rr = (GEO.scatter.rBase + (days - GEO.scatter.rDays0) * GEO.scatter.rStep) * sScale;
        g = { cx: scatterX(L, mx), cy: scatterY(L, my), w: rr * 2, h: rr * 2, r: rr, rot: 0 };
      }
      out[row.key] = g;
    });
    return out;
  }

  function opacityFor(view, row, state) {
    if (!row.valid) return 0;
    var focus = row.month === state.month;
    var sel = state.station;
    if (view === 'scatter') {
      if (sel) {
        if (row.station === sel) return focus ? 1 : 0.55;
        return 0.10;
      }
      return focus ? 1 : 0.22;
    }
    if (sel) {
      if (row.station === sel) return focus ? 1 : 0.72;
      return 0.16;
    }
    return focus ? 1 : 0.55;
  }

  function fillOpacityFor(view, row) {
    if (!row.valid) return 0;
    if (view !== 'calendar') return 1;
    var t = clamp(((row.rangeCents / 100) - GEO.cal.heatMin) / (GEO.cal.heatMax - GEO.cal.heatMin), 0, 1);
    return n3(GEO.cal.alpha0 + GEO.cal.alphaK * t);
  }

  function buildFrame(model, state, W, compact, H) {
    var d = dims(W, compact, H);
    var L = layout(d.W, d.H, compact);
    var view = state.view;
    var tg = markTargets(model, state, L);
    var marks = {};
    model.rows.forEach(function (row) {
      var g = tg[row.key];
      marks[row.key] = {
        cx: g.cx, cy: g.cy, w: g.w, h: g.h, r: g.r, rot: g.rot,
        opacity: opacityFor(view, row, state),
        fillOpacity: fillOpacityFor(view, row)
      };
    });
    var lines = {};
    model.stationOrder.forEach(function (id) {
      lines[id] = {
        opacity: state.station ? (id === state.station ? 1 : 0.26) : 0.92,
        width: state.station && id === state.station ? 3.2 : 1.9
      };
    });
    var staticOp = {};
    VIEWS.forEach(function (v) { staticOp[v] = v === view ? 1 : 0; });
    var cellW = L.pw / 12;
    var band = {
      cx: view === 'line' ? monthX(L, state.month) : cellX(L, state.month),
      w: L.pw / 12,
      opacity: (view === 'line' || view === 'calendar' || view === 'range') ? 1 : 0
    };
    return {
      W: d.W, H: d.H, compact: compact, L: L, view: view,
      marks: marks, lines: lines, linesD: linePaths(model, L),
      staticOp: staticOp,
      lineLayer: view === 'line' ? 1 : 0,
      band: band,
      wedge: { angle: monthAngle(state.month), opacity: view === 'ring' ? 1 : 0 },
      ghost: { opacity: view === 'calendar' ? 1 : 0 },
      labelLayer: (view === 'calendar' && cellW >= GEO.cal.textMinCell) ? 1 : 0
    };
  }

  function linePaths(model, L) {
    var out = {};
    model.stationOrder.forEach(function (id) {
      var rows = model.byStation[id];
      var d = '', seg = [], points = 0;
      function flush() {
        if (!seg.length) return;
        d += (d ? ' ' : '') + 'M' + p(seg[0][0]) + ' ' + p(seg[0][1]) + seg.slice(1).map(function (q) { return ' L' + p(q[0]) + ' ' + p(q[1]); }).join('');
        seg = [];
      }
      rows.forEach(function (row) {
        if (!row.valid) { flush(); return; }
        points += 1;
        seg.push([monthX(L, row.month), lineY(L, row.rangeCents / 100)]);
      });
      flush();
      out[id] = { d: d, points: points };
    });
    return out;
  }

  // 圆角矩形/胶囊的旋转路径；w=h=2r 时退化为圆。
  function capsulePath(cx, cy, w, h, r, rot) {
    var hw = w / 2, hh = h / 2;
    var rr = Math.max(0, Math.min(r, hw, hh));
    var rad = (rot || 0) * Math.PI / 180;
    var cos = Math.cos(rad), sin = Math.sin(rad);
    function P(x, y) { return [cx + x * cos - y * sin, cy + x * sin + y * cos]; }
    var pts = [];
    function pt(x, y) { var q = P(x, y); return p(q[0]) + ' ' + p(q[1]); }
    function arc(x, y) { var q = P(x, y); return 'A' + p(rr) + ' ' + p(rr) + ' 0 0 1 ' + p(q[0]) + ' ' + p(q[1]); }
    var pt0 = pt(-hw + rr, -hh);
    var s = 'M' + pt0;
    s += ' L' + pt(hw - rr, -hh);
    s += ' ' + arc(hw, -hh + rr);
    s += ' L' + pt(hw, hh - rr);
    s += ' ' + arc(hw - rr, hh);
    s += ' L' + pt(-hw + rr, hh);
    s += ' ' + arc(-hw, hh - rr);
    s += ' L' + pt(-hw, -hh + rr);
    s += ' ' + arc(-hw + rr, -hh);
    s += ' Z';
    return s;
  }

  // ---------- 静态图层（内联属性，独立导出可复用） ----------
  function T(x, y, text, opt) {
    opt = opt || {};
    return '<text x="' + p(x) + '" y="' + p(y) + '" fill="' + (opt.fill || C.muted) + '" font-size="' + (opt.size || 11)
      + '" font-family="' + (opt.family || FONT.sans) + '" text-anchor="' + (opt.anchor || 'start') + '"'
      + (opt.weight ? ' font-weight="' + opt.weight + '"' : '') + (opt.opacity != null ? ' opacity="' + opt.opacity + '"' : '')
      + '>' + esc(text) + '</text>';
  }

  function staticRing(L) {
    var compact = L.compact, tick = compact ? 10 : 11;
    var R = ringLayout(L.W, L.H);
    var s = '';
    for (var k = 0; k < 6; k += 1) {
      var r0 = (GEO.ring.r0 + GEO.ring.dr * k) * R.Ro;
      s += '<circle cx="' + p(R.cx) + '" cy="' + p(R.cy) + '" r="' + p(r0) + '" fill="none" stroke="' + C.grid + '" stroke-width="1"/>';
    }
    for (var m = 1; m <= 12; m += 1) {
      var a = monthAngle(m) * Math.PI / 180;
      var x1 = R.cx + (R.labelR - 5) * Math.cos(a), y1 = R.cy + (R.labelR - 5) * Math.sin(a);
      var x2 = R.cx + (R.labelR - 11) * Math.cos(a), y2 = R.cy + (R.labelR - 11) * Math.sin(a);
      s += '<line x1="' + p(x2) + '" y1="' + p(y2) + '" x2="' + p(x1) + '" y2="' + p(y1) + '" stroke="' + C.axis + '" stroke-width="1"/>';
      var lx = R.cx + R.labelR * Math.cos(a), ly = R.cy + R.labelR * Math.sin(a) + 3.6;
      s += T(lx, ly, m + '月', { size: tick, anchor: 'middle', fill: C.muted });
    }
    // 环长标尺（2 m / 4 m）
    var kx = 16, ky = L.H - 14, ksize = 10;
    s += T(kx, ky - 12, '环长标尺', { size: ksize, fill: C.note });
    var l2 = R.Ro * (GEO.ring.lenBase + GEO.ring.lenK * 2 / GEO.ring.vmax);
    var l4 = R.Ro * (GEO.ring.lenBase + GEO.ring.lenK * 4 / GEO.ring.vmax);
    var bx = kx;
    s += '<rect x="' + p(bx) + '" y="' + p(ky - 5) + '" width="' + p(l2) + '" height="5" rx="2.5" fill="rgba(30,43,47,0.34)"/>';
    s += T(bx + l2 + 4, ky, '2 m', { size: ksize, fill: C.note });
    bx = bx + l2 + 4 + 24;
    s += '<rect x="' + p(bx) + '" y="' + p(ky - 5) + '" width="' + p(l4) + '" height="5" rx="2.5" fill="rgba(30,43,47,0.34)"/>';
    s += T(bx + l4 + 4, ky, '4 m', { size: ksize, fill: C.note });
    s += T(L.W - 16, L.H - 12, '注：盐田站 8 月缺测', { size: 10, anchor: 'end', fill: C.note });
    return s;
  }

  function axisXMonths(L, y) {
    var s = '';
    for (var m = 1; m <= 12; m += 1) s += T(monthX(L, m), y, m + '月', { size: L.compact ? 10 : 11, anchor: 'middle', fill: C.muted });
    return s;
  }
  function yGrid(L, yFn, ticks, fmt, title) {
    var s = '';
    ticks.forEach(function (v) {
      var y = yFn(v);
      s += '<line x1="' + p(L.x0) + '" y1="' + p(y) + '" x2="' + p(L.x1) + '" y2="' + p(y) + '" stroke="' + C.grid + '" stroke-width="1"/>';
      s += T(L.x0 - 7, y + 3.5, fmt(v), { size: L.compact ? 10 : 10.8, anchor: 'end', fill: C.muted, family: FONT.num });
    });
    s += T(L.x0 - 2, L.y0 - 11, title, { size: L.compact ? 10.5 : 11.5, fill: C.muted });
    return s;
  }

  function staticLine(L) {
    var s = yGrid(L, function (v) { return lineY(L, v); }, [2.5, 3.0, 3.5, 4.0, 4.5, 5.0], function (v) { return v.toFixed(1); }, '月最大潮差（m）');
    s += '<line x1="' + p(L.x0) + '" y1="' + p(L.y1) + '" x2="' + p(L.x1) + '" y2="' + p(L.y1) + '" stroke="' + C.axis + '" stroke-width="1"/>';
    s += axisXMonths(L, L.y1 + 17);
    s += T(L.W - 14, L.H - 7, '注：盐田站 8 月缺测（折线断开）', { size: 10, anchor: 'end', fill: C.note });
    return s;
  }

  function staticCalendar(L) {
    var s = '';
    var cellW = L.pw / 12, cellH = L.ph / 6;
    for (var m = 1; m <= 12; m += 1) s += T(cellX(L, m), L.y0 - 10, m + '月', { size: L.compact ? 10 : 11, anchor: 'middle', fill: C.muted });
    for (var k = 0; k < 6; k += 1) {
      var st = null;
      // 站名短称在静态层里按顺序给出（外海 → 内湾），不依赖 model。
      var shorts = ['外海', '北岬', '灯塔', '盐田', '白鹭渡', '内湾'];
      s += T(L.x0 - 8, L.y0 + (k + 0.5) * cellH + 3.6, shorts[k], { size: L.compact ? 10 : 11, anchor: 'end', fill: C.muted });
    }
    s += '<line x1="' + p(L.x0) + '" y1="' + p(L.y1) + '" x2="' + p(L.x1) + '" y2="' + p(L.y1) + '" stroke="' + C.axis + '" stroke-width="1"/>';
    s += T(L.W - 14, L.H - 7, '色深与数字 = 月最大潮差（m）· 注：盐田站 8 月缺测', { size: 10, anchor: 'end', fill: C.note });
    return s;
  }

  function staticRange(L) {
    var s = yGrid(L, function (v) { return rangeY(L, v); }, [0, 1, 2, 3, 4, 5, 6], function (v) { return String(v); }, '潮位（m，站基面）');
    s += '<line x1="' + p(L.x0) + '" y1="' + p(L.y1) + '" x2="' + p(L.x1) + '" y2="' + p(L.y1) + '" stroke="' + C.axis + '" stroke-width="1"/>';
    s += axisXMonths(L, L.y1 + 17);
    s += T(L.W - 14, L.H - 7, '注：盐田站 8 月缺测', { size: 10, anchor: 'end', fill: C.note });
    return s;
  }

  function staticScatter(L, model) {
    var s = '';
    var yTicks = [2.5, 3.0, 3.5, 4.0, 4.5, 5.0];
    var xTicks = [10, 15, 20, 25, 30];
    s += yGrid(L, function (v) { return scatterY(L, v); }, yTicks, function (v) { return v.toFixed(1); }, '月最大潮差（m）');
    xTicks.forEach(function (v) {
      var x = scatterX(L, v);
      s += '<line x1="' + p(x) + '" y1="' + p(L.y0) + '" x2="' + p(x) + '" y2="' + p(L.y1) + '" stroke="' + C.grid + '" stroke-width="1"/>';
      s += T(x, L.y1 + 15, String(v), { size: L.compact ? 10 : 10.8, anchor: 'middle', fill: C.muted, family: FONT.num });
    });
    s += '<line x1="' + p(L.x0) + '" y1="' + p(L.y1) + '" x2="' + p(L.x1) + '" y2="' + p(L.y1) + '" stroke="' + C.axis + '" stroke-width="1"/>';
    // 参考线：湾年均潮差 / 湾年均水温
    var yr = scatterY(L, model.bayMeanCents / 100), xr = scatterX(L, model.baySstTenths / 10);
    s += '<line x1="' + p(L.x0) + '" y1="' + p(yr) + '" x2="' + p(L.x1) + '" y2="' + p(yr) + '" stroke="' + C.accent + '" stroke-opacity="0.6" stroke-width="1.1" stroke-dasharray="5 5"/>';
    s += '<line x1="' + p(xr) + '" y1="' + p(L.y0) + '" x2="' + p(xr) + '" y2="' + p(L.y1) + '" stroke="' + C.accent + '" stroke-opacity="0.6" stroke-width="1.1" stroke-dasharray="5 5"/>';
    s += T(L.x1 - 4, yr - 6, '湾年均潮差 ' + model.bayMeanStr + ' m', { size: 10, anchor: 'end', fill: C.accent });
    s += T(xr + 6, L.y0 + 12, '湾年均水温 ' + model.baySstStr + ' ℃', { size: 10, fill: C.accent });
    // 四象限
    s += T(L.x0 + 8, L.y0 + 16, '冷而潮大', { size: 10, fill: C.note });
    s += T(L.x1 - 8, L.y0 + 16, '暖而潮大', { size: 10, anchor: 'end', fill: C.note });
    s += T(L.x0 + 8, L.y1 - 8, '冷而潮小', { size: 10, fill: C.note });
    s += T(L.x1 - 8, L.y1 - 8, '暖而潮小', { size: 10, anchor: 'end', fill: C.note });
    // 轴名与注记
    s += T(L.x1, L.H - 6, '海水月均温（℃）', { size: L.compact ? 10.5 : 11.5, anchor: 'end', fill: C.muted });
    s += T(16, L.H - 6, '注：盐田站 8 月缺测', { size: 10, fill: C.note });
    return s;
  }

  function staticLayer(view, L, model) {
    if (view === 'ring') return staticRing(L);
    if (view === 'line') return staticLine(L);
    if (view === 'calendar') return staticCalendar(L);
    if (view === 'range') return staticRange(L);
    return staticScatter(L, model);
  }

  function ringWedgePath(angle, W, H) {
    var R = ringLayout(W, H);
    var inner = GEO.ring.inner * R.Ro, outer = GEO.ring.outer * R.Ro, half = GEO.ring.half;
    function P(r, deg) {
      var a = deg * Math.PI / 180;
      return [R.cx + r * Math.cos(a), R.cy + r * Math.sin(a)];
    }
    var a0 = angle - half, a1 = angle + half;
    var p1 = P(inner, a0), p2 = P(outer, a0), p3 = P(outer, a1), p4 = P(inner, a1);
    return 'M' + p(p1[0]) + ' ' + p(p1[1]) + ' L' + p(p2[0]) + ' ' + p(p2[1])
      + ' A' + p(outer) + ' ' + p(outer) + ' 0 0 1 ' + p(p3[0]) + ' ' + p(p3[1])
      + ' L' + p(p4[0]) + ' ' + p(p4[1])
      + ' A' + p(inner) + ' ' + p(inner) + ' 0 0 0 ' + p(p1[0]) + ' ' + p(p1[1]) + ' Z';
  }

  // ---------- URL 契约 ----------
  function defaultState() { return { view: DEFAULT_STATE.view, month: DEFAULT_STATE.month, station: DEFAULT_STATE.station }; }
  function parseHash(hash) {
    var raw = String(hash || '').replace(/^#/, '');
    var q = {};
    raw.split('&').forEach(function (pair) {
      if (!pair) return;
      var i = pair.indexOf('=');
      var k = i < 0 ? pair : pair.slice(0, i);
      var v = i < 0 ? '' : pair.slice(i + 1);
      if (k && !(k in q)) q[k] = v;
    });
    var state = defaultState();
    if (q.view && VIEWS.indexOf(q.view) >= 0) state.view = q.view;
    if (q.month && /^(?:[1-9]|1[0-2])$/.test(q.month)) state.month = Number(q.month);
    if (q.station && /^s[1-6]$/.test(q.station)) state.station = q.station;
    return state;
  }
  function canonicalHash(state) {
    var h = '#view=' + state.view + '&month=' + state.month;
    if (state.station) h += '&station=' + state.station;
    return h;
  }
  function normalizeState(cand) {
    var st = defaultState();
    if (cand && VIEWS.indexOf(cand.view) >= 0) st.view = cand.view;
    if (cand && Number.isInteger(Number(cand.month)) && Number(cand.month) >= 1 && Number(cand.month) <= 12) st.month = Number(cand.month);
    if (cand && cand.station && /^s[1-6]$/.test(cand.station)) st.station = cand.station;
    return st;
  }

  // ---------- CSV / 数据表 ----------
  var TABLE_HEADERS = ['站点', '站点代码', '月份', '最高潮位(米)', '最低潮位(米)', '月最大潮差(米)', '海水均温(℃)',
    '大潮天数', '风暴潮次数', '有效观测天', '大潮日占比(%)', '潮差距平(米)'];

  function csvRow(model, row) {
    var st = model.stationById[row.station];
    if (!row.valid) return [st.name, st.id, String(row.month), '', '', '', '', '', '', '0', '', ''];
    var shareTenths = Math.floor((2 * row.spring * 1000 + row.validDays) / (2 * row.validDays));
    var anom = row.rangeCents - model.stationStats[row.station].meanCents;
    return [st.name, st.id, String(row.month), fmtCents(row.highCents), fmtCents(row.lowCents), fmtCents(row.rangeCents),
      fmtTenths(row.sstTenths), String(row.spring), String(row.storm), String(row.validDays), fmtShare(shareTenths), fmtSignedCents(anom)];
  }
  function orderedRows(model) {
    var out = [];
    for (var m = 1; m <= 12; m += 1) {
      model.stationOrder.forEach(function (id) {
        out.push(model.byKey[id + '-m' + m]);
      });
    }
    return out;
  }
  function tableRows(model) {
    return orderedRows(model).map(function (row) {
      return csvRow(model, row).map(function (c) { return c === '' ? '—' : c; });
    });
  }
  function csvText(model) {
    function q(s) { return '"' + String(s).replace(/"/g, '""') + '"'; }
    var lines = [TABLE_HEADERS.map(q).join(',')];
    orderedRows(model).forEach(function (row) { lines.push(csvRow(model, row).map(q).join(',')); });
    return '\uFEFF' + lines.join('\r\n') + '\r\n';
  }

  // ---------- 独立导出 SVG（1200×840 海报，自包含） ----------
  function exportSvg(model, state, dateStr) {
    var W = 1200, H = 840;
    var CW = 1120, CH = 520, OX = 40, OY = 208;
    var frame = buildFrame(model, state, CW, false, CH);
    var L = frame.L;
    var st = state.station ? model.stationById[state.station] : null;
    var s = '';
    s += '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + W + ' ' + H + '" width="' + W + '" height="' + H + '">';
    s += '<title>' + esc('一湾潮水 · 2026 鹭湾潮汐年鉴 — ' + chartTitle(state)) + '</title>';
    s += '<desc>' + esc('当前视图：' + VIEW_META[state.view].label + ' · ' + monthLabel(state.month) + (st ? ' · 已选' + st.name : '')
      + '。数据为虚构合成，共 72 条站月记录（71 条有效、1 条缺测）。来源：鹭湾海洋观测站（虚构）。') + '</desc>';
    s += '<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
      + '<rect width="6" height="6" fill="' + C.ghostFill + '"/><line x1="0" y1="0" x2="0" y2="6" stroke="' + C.ghostStroke + '" stroke-width="1.2"/></pattern></defs>';
    s += '<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="' + C.paper + '"/>';
    s += '<rect x="24" y="24" width="1152" height="792" rx="10" fill="' + C.card + '" stroke="' + C.rule + '" stroke-width="1"/>';
    // 报头
    s += '<circle cx="66" cy="68" r="17" fill="none" stroke="' + C.accent + '" stroke-width="1.6"/>';
    s += '<path d="M52 68 C58 62 64 74 70 68 C76 62 82 74 88 68" fill="none" stroke="' + C.accent + '" stroke-width="1.6"/>';
    s += T(96, 66, '鹭湾海洋观测站', { size: 15, fill: C.ink, family: FONT.serif, weight: '600' });
    s += T(96, 84, 'EGRET BAY MARINE OBSERVATORY · 2026 年度观测', { size: 9.5, fill: C.muted });
    s += T(1150, 66, '一湾潮水 · 2026 鹭湾潮汐年鉴', { size: 13, anchor: 'end', fill: C.ink, family: FONT.serif });
    s += T(1150, 84, '当前视图：' + VIEW_META[state.view].label + ' · ' + monthLabel(state.month) + (st ? ' · 已选' + st.name : '') + ' · 视图 ' + (VIEWS.indexOf(state.view) + 1) + ' / 5',
      { size: 10.5, anchor: 'end', fill: C.muted });
    s += '<line x1="48" y1="104" x2="1152" y2="104" stroke="' + C.rule + '" stroke-width="1"/>';
    // 标题区
    s += T(48, 162, '一湾潮水', { size: 46, fill: C.ink, family: FONT.serif, weight: '700' });
    s += T(48, 190, '2026 鹭湾潮汐年鉴 · 六站十二月潮差', { size: 15, fill: C.muted, family: FONT.serif });
    var kp = kpis(model);
    var kx = 700;
    kp.slice(0, 4).forEach(function (k, i) {
      var x = kx + (i % 2) * 226, y = 148 + Math.floor(i / 2) * 40;
      s += T(x, y, k.label, { size: 9.5, fill: C.muted });
      s += T(x, y + 18, k.value + ' ' + k.unit, { size: 15, fill: C.ink, family: FONT.num, weight: '600' });
      s += T(x + 90, y + 18, k.sub, { size: 9, fill: C.note });
    });
    // 图表主体
    s += '<g transform="translate(' + OX + ',' + OY + ')">';
    s += '<g data-testid="static-' + state.view + '">' + staticLayer(state.view, L, model) + '</g>';
    if (frame.band.opacity > 0) {
      var bx = frame.band.cx - frame.band.w / 2;
      s += '<rect data-testid="month-band" x="' + p(bx) + '" y="' + p(L.y0 - 6) + '" width="' + p(frame.band.w) + '" height="' + p(L.ph + 12) + '" rx="5" fill="' + C.band + '" fill-opacity="0.08"/>';
    }
    if (frame.wedge.opacity > 0) {
      s += '<path data-testid="month-wedge" d="' + ringWedgePath(frame.wedge.angle, CW, CH) + '" fill="' + C.wedge + '" fill-opacity="0.08"/>';
    }
    if (frame.ghost.opacity > 0) {
      var cw = L.pw / 12, ch = L.ph / 6, gap = GEO.cal.gap;
      var gx = L.x0 + 7 * cw + gap / 2, gy = L.y0 + 3 * ch + gap / 2;
      s += '<g data-testid="missing-ghost"><rect x="' + p(gx) + '" y="' + p(gy) + '" width="' + p(cw - gap) + '" height="' + p(ch - gap) + '" rx="6" fill="url(#hatch)" stroke="' + C.ghostStroke + '" stroke-width="1"/>'
        + T(gx + (cw - gap) / 2, gy + (ch - gap) / 2 + 3.6, '缺测', { size: 10, anchor: 'middle', fill: C.ghostText }) + '</g>';
    }
    if (frame.lineLayer > 0) {
      s += '<g data-testid="line-layer">';
      model.stationOrder.forEach(function (id) {
        var ln = frame.lines[id], ld = frame.linesD[id], stc = model.stationById[id], sel = state.station === id;
        s += '<path data-testid="station-line" data-station="' + id + '" data-points="' + ld.points + '" d="' + ld.d + '" fill="none" stroke="' + stc.color + '" stroke-width="' + ln.width + '" stroke-linecap="round" stroke-linejoin="round" opacity="' + p(ln.opacity) + '"/>';
      });
      s += '</g>';
    }
    s += '<g data-testid="mark-layer">';
    model.rows.forEach(function (row) {
      if (!row.valid) return;
      var m = frame.marks[row.key], stc = model.stationById[row.station], sel = state.station === row.station;
      s += '<path data-testid="mark" data-key="' + row.key + '" data-station="' + row.station + '" data-month="' + row.month + '" data-cx="' + p(m.cx) + '" data-cy="' + p(m.cy) + '" data-w="' + p(m.w) + '" data-h="' + p(m.h) + '" data-r="' + p(m.r) + '" data-rot="' + p(m.rot) + '" data-opacity="' + p(m.opacity) + '" d="' + capsulePath(m.cx, m.cy, m.w, m.h, m.r, m.rot) + '" fill="' + stc.color + '" fill-opacity="' + p(m.fillOpacity) + '" opacity="' + p(m.opacity) + '" stroke="' + (sel ? C.ink : 'none') + '" stroke-width="' + (sel ? 2.2 : 0) + '"/>';
    });
    s += '</g>';
    if (frame.labelLayer > 0) {
      s += '<g data-testid="label-layer">';
      model.rows.forEach(function (row) {
        if (!row.valid) return;
        var m = frame.marks[row.key];
        if (m.opacity < 0.35) return;
        s += '<text data-testid="cell-label" data-key="' + row.key + '" x="' + p(m.cx) + '" y="' + p(m.cy + 3.6)
          + '" text-anchor="middle" fill="' + C.ink + '" font-size="10" font-family="' + FONT.num
          + '" opacity="' + n2(Math.min(1, m.opacity + 0.15)) + '">' + fmtCents(row.rangeCents) + '</text>';
      });
      s += '</g>';
    }
    s += '</g>';
    // 图例
    s += '<g data-testid="legend">';
    model.stations.forEach(function (st2, i) {
      var lx = 52 + i * 186, ly = 758;
      s += '<circle cx="' + (lx + 5) + '" cy="' + (ly - 3.5) + '" r="5" fill="' + st2.color + '"/>';
      s += T(lx + 16, ly, st2.name + ' ' + model.stationStats[st2.id].meanStr + ' m', { size: 10.5, fill: C.ink });
    });
    s += '</g>';
    s += '<line x1="48" y1="778" x2="1152" y2="778" stroke="' + C.rule + '" stroke-width="1"/>';
    s += T(52, 798, '来源：鹭湾海洋观测站 2026 年潮汐观测（虚构合成数据）· 71 条有效站月 / 1 条缺测（盐田站 8 月）· 离线导出',
      { size: 9.5, fill: C.note });
    s += T(52, 814, '全部站点、站名、数值与事件均为虚构，不对应任何真实海域、机构或事件；本海报由离线单页参考成品导出，无脚本、无外链。',
      { size: 9, fill: C.note });
    s += '</svg>';
    return s;
  }

  global.TideEngine = {
    C: C, FONT: FONT, VIEWS: VIEWS, VIEW_META: VIEW_META, DEFAULT_STATE: DEFAULT_STATE, GEO: GEO,
    TABLE_HEADERS: TABLE_HEADERS,
    buildModel: buildModel, layout: layout, dims: dims, buildFrame: buildFrame,
    capsulePath: capsulePath, ringWedgePath: ringWedgePath, staticLayer: staticLayer,
    insight: insight, chartTitle: chartTitle, liveText: liveText, chartDesc: chartDesc,
    tooltipText: tooltipText, stationDetail: stationDetail, kpis: kpis,
    parseHash: parseHash, canonicalHash: canonicalHash, normalizeState: normalizeState, defaultState: defaultState,
    csvText: csvText, tableRows: tableRows, csvRow: csvRow, orderedRows: orderedRows,
    exportSvg: exportSvg, monthAngle: monthAngle, ringLayout: ringLayout,
    linePaths: linePaths,
    _helpers: { n2: n2, n3: n3, p: p, clamp: clamp, fmtCents: fmtCents, fmtSignedCents: fmtSignedCents, fmtTenths: fmtTenths, fmtShare: fmtShare, meanToCents: meanToCents, meanToTenths: meanToTenths }
  };
})(typeof window !== 'undefined' ? window : this);
