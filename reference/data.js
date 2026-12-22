// 由 input/generate.py 生成；请勿手改。
// 原始字段：station_id / month / high_tide_m / low_tide_m / sst_c / spring_days / storm_surges / valid_days；
// 月最大潮差、站年均、距平、湾均、大潮日占比等派生值由 reference/engine.js 按 brief.md §4 实时推导。
window.TIDE_DATA = {
  "meta": {
    "slug": "egret-bay-tide-2026",
    "year": 2026,
    "title": "一湾潮水",
    "subtitle": "2026 鹭湾潮汐年鉴",
    "institution": "鹭湾海洋观测站",
    "institution_en": "EGRET BAY MARINE OBSERVATORY",
    "datum": "站基面（理论最低潮面）",
    "units": {
      "tide": "m",
      "sst": "℃"
    },
    "stations": 6,
    "records": 72,
    "valid_records": 71,
    "months": [
      {
        "month": 1,
        "label": "1 月",
        "days": 31
      },
      {
        "month": 2,
        "label": "2 月",
        "days": 28
      },
      {
        "month": 3,
        "label": "3 月",
        "days": 31
      },
      {
        "month": 4,
        "label": "4 月",
        "days": 30
      },
      {
        "month": 5,
        "label": "5 月",
        "days": 31
      },
      {
        "month": 6,
        "label": "6 月",
        "days": 30
      },
      {
        "month": 7,
        "label": "7 月",
        "days": 31
      },
      {
        "month": 8,
        "label": "8 月",
        "days": 31
      },
      {
        "month": 9,
        "label": "9 月",
        "days": 30
      },
      {
        "month": 10,
        "label": "10 月",
        "days": 31
      },
      {
        "month": 11,
        "label": "11 月",
        "days": 30
      },
      {
        "month": 12,
        "label": "12 月",
        "days": 31
      }
    ],
    "missing": [
      {
        "station": "s4",
        "month": 8,
        "reason": "8 月 12 日风暴潮损毁盐田栈桥，整月停测"
      }
    ],
    "note": "全部站点、站名、观测值与事件均为虚构合成，不对应任何真实海域、机构或事件。"
  },
  "stations": [
    {
      "id": "s1",
      "name": "外海站",
      "short": "外海",
      "site": "湾口 3 号浮标",
      "kind": "外海浮标",
      "substrate": "沙砾",
      "color": "#0B6E75",
      "note": "直面外海涌浪，全年潮差最大、风暴潮最频。"
    },
    {
      "id": "s2",
      "name": "北岬站",
      "short": "北岬",
      "site": "北岬灯塔东 200 m",
      "kind": "岸基验潮井",
      "substrate": "基岩",
      "color": "#355C8A",
      "note": "北岬迎浪面，9 月风暴潮把潮位推到全年最高。"
    },
    {
      "id": "s3",
      "name": "灯塔站",
      "short": "灯塔",
      "site": "灯塔码头",
      "kind": "岸基验潮井",
      "substrate": "礁石",
      "color": "#8E5A2B",
      "note": "湾口东南侧，5 月与 10 月潮差并列站内峰值。"
    },
    {
      "id": "s4",
      "name": "盐田站",
      "short": "盐田",
      "site": "盐田栈桥",
      "kind": "岸基验潮井",
      "substrate": "粉砂",
      "color": "#B58A2B",
      "note": "盐田浅滩，8 月 12 日风暴潮损毁栈桥，8 月整月缺测。"
    },
    {
      "id": "s5",
      "name": "白鹭渡站",
      "short": "白鹭渡",
      "site": "白鹭渡口",
      "kind": "岸基验潮井",
      "substrate": "淤泥",
      "color": "#5E7F3C",
      "note": "湾中段渡口，潮差居中，全年 12 个月有效。"
    },
    {
      "id": "s6",
      "name": "内湾站",
      "short": "内湾",
      "site": "内湾红树林外缘",
      "kind": "岸基验潮井",
      "substrate": "淤泥",
      "color": "#7C4A6E",
      "note": "受湾口遮蔽，潮差最小，4 月出现全年最低潮位。"
    }
  ],
  "rows": [
    {
      "station_id": "s1",
      "month": 1,
      "high_tide_m": 5.2,
      "low_tide_m": 0.34,
      "sst_c": 12.4,
      "spring_days": 7,
      "storm_surges": 1,
      "valid_days": 31
    },
    {
      "station_id": "s1",
      "month": 2,
      "high_tide_m": 4.48,
      "low_tide_m": 0.46,
      "sst_c": 11.8,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 28
    },
    {
      "station_id": "s1",
      "month": 3,
      "high_tide_m": 4.24,
      "low_tide_m": 0.52,
      "sst_c": 12.6,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s1",
      "month": 4,
      "high_tide_m": 4.28,
      "low_tide_m": 0.44,
      "sst_c": 15.2,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 30
    },
    {
      "station_id": "s1",
      "month": 5,
      "high_tide_m": 4.28,
      "low_tide_m": 0.62,
      "sst_c": 19.4,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s1",
      "month": 6,
      "high_tide_m": 4.4,
      "low_tide_m": 0.5,
      "sst_c": 23.1,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 30
    },
    {
      "station_id": "s1",
      "month": 7,
      "high_tide_m": 4.44,
      "low_tide_m": 0.42,
      "sst_c": 26.6,
      "spring_days": 7,
      "storm_surges": 1,
      "valid_days": 31
    },
    {
      "station_id": "s1",
      "month": 8,
      "high_tide_m": 4.98,
      "low_tide_m": 0.58,
      "sst_c": 29.4,
      "spring_days": 8,
      "storm_surges": 2,
      "valid_days": 31
    },
    {
      "station_id": "s1",
      "month": 9,
      "high_tide_m": 5.32,
      "low_tide_m": 0.7,
      "sst_c": 26.8,
      "spring_days": 8,
      "storm_surges": 1,
      "valid_days": 30
    },
    {
      "station_id": "s1",
      "month": 10,
      "high_tide_m": 4.4,
      "low_tide_m": 0.64,
      "sst_c": 22.4,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s1",
      "month": 11,
      "high_tide_m": 4.48,
      "low_tide_m": 0.56,
      "sst_c": 17.6,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 30
    },
    {
      "station_id": "s1",
      "month": 12,
      "high_tide_m": 4.58,
      "low_tide_m": 0.48,
      "sst_c": 13.8,
      "spring_days": 7,
      "storm_surges": 1,
      "valid_days": 31
    },
    {
      "station_id": "s2",
      "month": 1,
      "high_tide_m": 4.94,
      "low_tide_m": 0.62,
      "sst_c": 11.2,
      "spring_days": 7,
      "storm_surges": 1,
      "valid_days": 31
    },
    {
      "station_id": "s2",
      "month": 2,
      "high_tide_m": 4.44,
      "low_tide_m": 0.54,
      "sst_c": 10.8,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 28
    },
    {
      "station_id": "s2",
      "month": 3,
      "high_tide_m": 4.4,
      "low_tide_m": 0.5,
      "sst_c": 11.6,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s2",
      "month": 4,
      "high_tide_m": 4.14,
      "low_tide_m": 0.44,
      "sst_c": 14.4,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 30
    },
    {
      "station_id": "s2",
      "month": 5,
      "high_tide_m": 3.94,
      "low_tide_m": 0.36,
      "sst_c": 18.6,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s2",
      "month": 6,
      "high_tide_m": 4.56,
      "low_tide_m": 0.52,
      "sst_c": 22.4,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 30
    },
    {
      "station_id": "s2",
      "month": 7,
      "high_tide_m": 4.58,
      "low_tide_m": 0.48,
      "sst_c": 25.8,
      "spring_days": 8,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s2",
      "month": 8,
      "high_tide_m": 4.65,
      "low_tide_m": 0.6,
      "sst_c": 29.1,
      "spring_days": 8,
      "storm_surges": 1,
      "valid_days": 31
    },
    {
      "station_id": "s2",
      "month": 9,
      "high_tide_m": 5.36,
      "low_tide_m": 0.5,
      "sst_c": 26.2,
      "spring_days": 7,
      "storm_surges": 2,
      "valid_days": 30
    },
    {
      "station_id": "s2",
      "month": 10,
      "high_tide_m": 4.94,
      "low_tide_m": 0.66,
      "sst_c": 21.8,
      "spring_days": 7,
      "storm_surges": 1,
      "valid_days": 31
    },
    {
      "station_id": "s2",
      "month": 11,
      "high_tide_m": 4.7,
      "low_tide_m": 0.58,
      "sst_c": 16.8,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 30
    },
    {
      "station_id": "s2",
      "month": 12,
      "high_tide_m": 4.42,
      "low_tide_m": 0.52,
      "sst_c": 12.6,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s3",
      "month": 1,
      "high_tide_m": 4.12,
      "low_tide_m": 0.56,
      "sst_c": 11.8,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s3",
      "month": 2,
      "high_tide_m": 3.96,
      "low_tide_m": 0.48,
      "sst_c": 11.2,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 28
    },
    {
      "station_id": "s3",
      "month": 3,
      "high_tide_m": 4.04,
      "low_tide_m": 0.44,
      "sst_c": 12.0,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s3",
      "month": 4,
      "high_tide_m": 4.16,
      "low_tide_m": 0.52,
      "sst_c": 14.8,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 30
    },
    {
      "station_id": "s3",
      "month": 5,
      "high_tide_m": 4.48,
      "low_tide_m": 0.6,
      "sst_c": 19.0,
      "spring_days": 8,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s3",
      "month": 6,
      "high_tide_m": 3.92,
      "low_tide_m": 0.42,
      "sst_c": 22.8,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 30
    },
    {
      "station_id": "s3",
      "month": 7,
      "high_tide_m": 3.9,
      "low_tide_m": 0.46,
      "sst_c": 26.2,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s3",
      "month": 8,
      "high_tide_m": 4.1,
      "low_tide_m": 0.5,
      "sst_c": 29.4,
      "spring_days": 7,
      "storm_surges": 1,
      "valid_days": 31
    },
    {
      "station_id": "s3",
      "month": 9,
      "high_tide_m": 4.24,
      "low_tide_m": 0.54,
      "sst_c": 26.4,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 30
    },
    {
      "station_id": "s3",
      "month": 10,
      "high_tide_m": 4.4,
      "low_tide_m": 0.52,
      "sst_c": 22.0,
      "spring_days": 8,
      "storm_surges": 1,
      "valid_days": 31
    },
    {
      "station_id": "s3",
      "month": 11,
      "high_tide_m": 4.2,
      "low_tide_m": 0.48,
      "sst_c": 17.2,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 30
    },
    {
      "station_id": "s3",
      "month": 12,
      "high_tide_m": 4.18,
      "low_tide_m": 0.44,
      "sst_c": 13.2,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s4",
      "month": 1,
      "high_tide_m": 3.92,
      "low_tide_m": 0.52,
      "sst_c": 12.0,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s4",
      "month": 2,
      "high_tide_m": 3.72,
      "low_tide_m": 0.4,
      "sst_c": 11.4,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 28
    },
    {
      "station_id": "s4",
      "month": 3,
      "high_tide_m": 3.9,
      "low_tide_m": 0.46,
      "sst_c": 12.2,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s4",
      "month": 4,
      "high_tide_m": 3.94,
      "low_tide_m": 0.44,
      "sst_c": 15.0,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 30
    },
    {
      "station_id": "s4",
      "month": 5,
      "high_tide_m": 4.32,
      "low_tide_m": 0.44,
      "sst_c": 19.2,
      "spring_days": 8,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s4",
      "month": 6,
      "high_tide_m": 3.74,
      "low_tide_m": 0.38,
      "sst_c": 23.0,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 30
    },
    {
      "station_id": "s4",
      "month": 7,
      "high_tide_m": 3.94,
      "low_tide_m": 0.42,
      "sst_c": 26.4,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s4",
      "month": 8,
      "high_tide_m": null,
      "low_tide_m": null,
      "sst_c": null,
      "spring_days": null,
      "storm_surges": null,
      "valid_days": 0
    },
    {
      "station_id": "s4",
      "month": 9,
      "high_tide_m": 4.2,
      "low_tide_m": 0.46,
      "sst_c": 26.6,
      "spring_days": 8,
      "storm_surges": 1,
      "valid_days": 30
    },
    {
      "station_id": "s4",
      "month": 10,
      "high_tide_m": 4.12,
      "low_tide_m": 0.5,
      "sst_c": 22.2,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s4",
      "month": 11,
      "high_tide_m": 4.06,
      "low_tide_m": 0.48,
      "sst_c": 17.4,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 30
    },
    {
      "station_id": "s4",
      "month": 12,
      "high_tide_m": 3.92,
      "low_tide_m": 0.42,
      "sst_c": 13.4,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s5",
      "month": 1,
      "high_tide_m": 3.76,
      "low_tide_m": 0.44,
      "sst_c": 12.2,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s5",
      "month": 2,
      "high_tide_m": 3.62,
      "low_tide_m": 0.38,
      "sst_c": 11.6,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 28
    },
    {
      "station_id": "s5",
      "month": 3,
      "high_tide_m": 3.64,
      "low_tide_m": 0.34,
      "sst_c": 12.4,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s5",
      "month": 4,
      "high_tide_m": 3.6,
      "low_tide_m": 0.36,
      "sst_c": 14.8,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 30
    },
    {
      "station_id": "s5",
      "month": 5,
      "high_tide_m": 3.92,
      "low_tide_m": 0.48,
      "sst_c": 19.0,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s5",
      "month": 6,
      "high_tide_m": 4.06,
      "low_tide_m": 0.5,
      "sst_c": 22.8,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 30
    },
    {
      "station_id": "s5",
      "month": 7,
      "high_tide_m": 4.06,
      "low_tide_m": 0.46,
      "sst_c": 26.2,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s5",
      "month": 8,
      "high_tide_m": 4.18,
      "low_tide_m": 0.54,
      "sst_c": 29.0,
      "spring_days": 8,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s5",
      "month": 9,
      "high_tide_m": 4.1,
      "low_tide_m": 0.52,
      "sst_c": 26.4,
      "spring_days": 7,
      "storm_surges": 1,
      "valid_days": 30
    },
    {
      "station_id": "s5",
      "month": 10,
      "high_tide_m": 3.94,
      "low_tide_m": 0.46,
      "sst_c": 22.0,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s5",
      "month": 11,
      "high_tide_m": 3.78,
      "low_tide_m": 0.38,
      "sst_c": 17.2,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 30
    },
    {
      "station_id": "s5",
      "month": 12,
      "high_tide_m": 3.72,
      "low_tide_m": 0.4,
      "sst_c": 13.2,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s6",
      "month": 1,
      "high_tide_m": 3.18,
      "low_tide_m": 0.38,
      "sst_c": 12.6,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s6",
      "month": 2,
      "high_tide_m": 3.06,
      "low_tide_m": 0.34,
      "sst_c": 12.0,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 28
    },
    {
      "station_id": "s6",
      "month": 3,
      "high_tide_m": 2.91,
      "low_tide_m": 0.32,
      "sst_c": 12.8,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s6",
      "month": 4,
      "high_tide_m": 3.22,
      "low_tide_m": 0.12,
      "sst_c": 15.4,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 30
    },
    {
      "station_id": "s6",
      "month": 5,
      "high_tide_m": 3.44,
      "low_tide_m": 0.28,
      "sst_c": 19.6,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s6",
      "month": 6,
      "high_tide_m": 3.26,
      "low_tide_m": 0.36,
      "sst_c": 23.4,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 30
    },
    {
      "station_id": "s6",
      "month": 7,
      "high_tide_m": 3.38,
      "low_tide_m": 0.4,
      "sst_c": 26.8,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s6",
      "month": 8,
      "high_tide_m": 3.46,
      "low_tide_m": 0.44,
      "sst_c": 28.6,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s6",
      "month": 9,
      "high_tide_m": 3.32,
      "low_tide_m": 0.38,
      "sst_c": 27.0,
      "spring_days": 7,
      "storm_surges": 0,
      "valid_days": 30
    },
    {
      "station_id": "s6",
      "month": 10,
      "high_tide_m": 3.24,
      "low_tide_m": 0.36,
      "sst_c": 22.6,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 31
    },
    {
      "station_id": "s6",
      "month": 11,
      "high_tide_m": 3.2,
      "low_tide_m": 0.34,
      "sst_c": 17.8,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 30
    },
    {
      "station_id": "s6",
      "month": 12,
      "high_tide_m": 3.16,
      "low_tide_m": 0.32,
      "sst_c": 13.8,
      "spring_days": 6,
      "storm_surges": 0,
      "valid_days": 31
    }
  ]
};
