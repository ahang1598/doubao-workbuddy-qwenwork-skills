# 离线库与数据

页面用 `/*@inline vendor/<文件>*/` 拼入；`instruments/geo.js` 第一行的 `@requires` 列出它依赖的文件，`scripts/inline.py` 拼 geo.js 时按顺序自动带上。

| 文件 | 来源 | 大小 | 许可 |
| --- | --- | --- | --- |
| `three.min.js` | three 0.160.1 | 654 KB | MIT，`three.LICENSE` |
| `p5.min.js` | p5 1.11.3 | 1.0 MB | LGPL-2.1，`p5.LICENSE` |
| `d3-array.min.js` | d3-array 3.2.4 `dist/d3-array.min.js`，原样 | 16.8 KB | ISC，`d3.LICENSE` |
| `d3-geo.min.js` | d3-geo 3.1.1 `dist/d3-geo.min.js`，原样；依赖 d3-array，须排在它后面 | 35.5 KB | ISC（含 GeographicLib MIT 声明），`d3.LICENSE` |
| `topojson-client.min.js` | topojson-client 3.1.0 `dist/topojson-client.min.js`，原样 | 7.0 KB | ISC，`topojson-client.LICENSE` |
| `land-110m.js` | world-atlas 2.0.2 `land-110m.json`，前面加 `var LAND_110M =` | 54.0 KB | 包 ISC；数据 Natural Earth 4.1.0，公有领域，`world-atlas.LICENSE` |
| `land-islands.js` | 派生：world-atlas 2.0.2 `land-50m.json` 中 110m 没有的小岛，`var LAND_ISLANDS =` | 56.0 KB | 同上 |
| `land-detail.js` | 派生：Natural Earth 10m 陆地按 0.08° 抽稀、0.01° 量化的 TopoJSON，`var LAND_DETAIL =`；`worldMap` 放大（`unit` > 8）时用它画海岸线 | 229 KB | 公有领域（Natural Earth） |
| `hanzi-writer.min.js` | hanzi-writer 3.7.3 `dist/hanzi-writer.min.js`，原样 | 36.1 KB | MIT，`hanzi-writer.LICENSE` |
| `hanzi-writer-data.txt.xz` | hanzi-writer-data 2.0.1 全部 9574 个字，打包成一个文件，数据未改，见下文 | 8.6 MB | Arphic Public License，`hanzi-writer-data.ARPHICPL.TXT`、`hanzi-writer-data.COPYING.md` |

只带海陆，不带 `countries`（国界）。

## Hanzi Writer 笔顺

页面写 `/*@inline vendor/hanzi-writer.min.js*/` 和 `var HANZI = /*@hanzi:潭鱼*/;`，`scripts/inline.py` 从 `hanzi-writer-data.txt.xz` 里只取这几个字（每字约 2.5–4 KB），断网可用，并把 Arphic 许可全文作为注释附在成品末尾（约 7 KB）。用法见 `components.md`「第三方库」。

许可：代码 MIT。笔画数据来自 Make Me a Hanzi，源自文鼎（Arphic）字体，按 Arphic Public License 原样分发，随附 `hanzi-writer-data.ARPHICPL.TXT`（包内 `ARPHICPL.TXT`）和署名说明 `hanzi-writer-data.COPYING.md`（hanzi-writer 包内 `COPYING.md`）。修改数据后再分发要用同一许可并注明改动。
