# 地理

经纬线和经纬度定位直接用下方离线 SVG 经纬网。确需海陆轮廓时按 [图片](../images.md) 准备可核实的合规离线底图。

## 离线 SVG 经纬网

从外壳取 `svg`、`scene`，给标题栏读数设置 `id="location-readout"`，把下列 `drawGrid` 作为 `fitCanvas` 的重绘回调。沿用画布与组件脚本。经线、纬线和拖动点共用同一个坐标系。

```js
var bounds = [-180, -90, 180, 90];
var point = { lon: 116, lat: 40 };
var gridLayout;
var gridReadout = document.getElementById('location-readout');

function coordLabel(degrees, positive, negative) {
  var suffix = degrees > 0 ? positive : degrees < 0 ? negative : '';
  return Math.abs(degrees) + '°' + suffix;
}

var marker = handle(svg, 'subject', function (x, y) {
  var lon = (x - gridLayout.X(0)) / gridLayout.unit;
  var lat = (gridLayout.Y(0) - y) / gridLayout.unit;
  point.lon = Math.round(Math.max(-180, Math.min(180, lon)));
  point.lat = Math.round(Math.max(-90, Math.min(90, lat)));
  updateMarker();
});

function updateMarker() {
  marker.at(gridLayout.X(point.lon), gridLayout.Y(point.lat));
  gridReadout.textContent = '纬度 ' + coordLabel(point.lat, 'N', 'S') +
    '　经度 ' + coordLabel(point.lon, 'E', 'W');
}

function drawGrid() {
  gridLayout = fit(svg, bounds);
  scene.textContent = '';
  var X = gridLayout.X, Y = gridLayout.Y;
  for (var lon = -180; lon <= 180; lon += 30) {
    svgEl(scene, 'line', { x1: X(lon), y1: Y(-90), x2: X(lon), y2: Y(90) },
      lon === 0 ? 'bd-main' : 'bd-guide');
  }
  for (var lat = -90; lat <= 90; lat += 30) {
    svgEl(scene, 'line', { x1: X(-180), y1: Y(lat), x2: X(180), y2: Y(lat) },
      lat === 0 ? 'bd-main' : 'bd-guide');
  }
  updateMarker();
}
```

按本课需要补充刻度与标签。重置时恢复 `point` 的初值，再调用 `updateMarker()`。

## 旧地图接口参考

下列器材表保留函数与投影坐标说明。`geo.js` 和使用同一底图依赖的器材，以及包内 `basemaps/`，会带入境外来源的海陆数据，打包脚本会拦截。涉及这些底图的片段只参考交互写法。

### geo.js：地图、地球、航线、时间轴、气压带风带

拼入 geo.js 时 `inline.py` 自动带上 d3-geo、topojson-client 和 Natural Earth 海陆数据（约 170 KB），不带 art.js。只画海陆和经纬网，不画国界。

历史地图和区域地图用 `basemap`：地形和河流现成，路线有没有越过大河、在不在平原上一眼可见，也不用手画。按要画的范围选一幅，范围要落在底图里：

| 底图 | 范围（经度、纬度） | 体积 | 默认写名称的河 | 适合 |
| --- | --- | --- | --- | --- |
| `china-north` 中原和华北 | 98°E–130°E，23°N–46°N | 约 610 KB | 黄河、长江 | 春秋战国、秦汉、三国、楚汉 |
| `china` 中国及周边 | 70°E–140°E，3°N–55°N | 约 730 KB | 黄河、长江、黑龙江、珠江、雅鲁藏布江、澜沧江 | 疆域、丝绸之路东段、长征、中国地形 |
| `eurasia` 亚欧大陆 | 15°W–150°E，15°S–75°N | 约 600 KB | 黄河、长江、恒河、印度河、幼发拉底河、底格里斯河、尼罗河、多瑙河、伏尔加河 | 丝绸之路全程、郑和下西洋、四大文明古国、蒙古西征 |
| `europe` 欧洲和地中海 | 15°W–50°E，25°N–62°N | 约 500 KB | 多瑙河、莱茵河、尼罗河、伏尔加河、幼发拉底河、底格里斯河、第聂伯河、塞纳河 | 希腊罗马、文艺复兴、两次世界大战 |
| `world` 世界 | 全球经度，60°S–85°N；范围可以跨 180° 经线（如太平洋居中的 `[-30, -60, 330, 85]`） | 约 420 KB | 长江、黄河、尼罗河、亚马孙河、密西西比河、刚果河 | 新航路、世界地理 |

`bounds` 超出底图时裁到底图以内，返回的 `box` 是实际画出的范围，时间轴、图例按 `box` 摆。气压带、洋流这类全球图仍用 `worldMap`。

平面图的坐标和 `fit()` 共用：范围直接写经纬度 `[西, 南, 东, 北]`，(x, y) 传 `L.X(0), L.Y(0)`，unit 传 `L.unit`，于是 `L.X(经度)`、`L.Y(纬度)` 就是图上位置。经度可以写到 180 以外，中央经线是东西两边的中点。

```js
var MAP = [-150, -62, 210, 75];                  // 中央经线 30°E，太平洋在图的东西两边切开
var L = fit(svg, MAP);
var M = worldMap(scene, L.X(0), L.Y(0), { unit: L.unit, bounds: MAP });
route(scene, L.X(0), L.Y(0), { unit: L.unit, bounds: MAP, points: VOYAGE, year: state.t, cls: 'cat-4' });
```

| 函数 | 画什么 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `worldMap` | 海陆底图（等距圆柱），含小岛 | 经度 0°、纬度 0° | `unit`，`bounds`，`graticule`（间隔度数，0 不画），`lines`（`'equator'`、`'tropics'`、`'polar'`），`labels`（`false` / `'right'`），`sun`（`[经度, 纬度]`：夜半球和直射点），`sunLat`（直射点纬线） | `project(lon, lat)`，`box` |
| `basemap` | 预制地形底图：晕渲地形、河流、湖泊、海岸线，不画国界。底图数据用 `/*@inline basemaps/<名>.js*/` 拼在 geo.js 之后；见下表 | 同 `worldMap` | `unit`，`bounds`，`map`（底图名），`names`（默认只写干流名；数组时写列出的河，如 `['黄河', '淮河']`；`false` 不写），`avoid`（河名要避开的屏幕矩形 `[x0, y0, x1, y1]` 数组，如图例） | 同 `worldMap` |
| `route` | 航线：按进度或时间画到当前位置，带方向箭头；跨图的东西边时切开，两边各一个边缘箭头 | 同 `worldMap` | `unit`，`bounds`，`points`（`[经度, 纬度, 名称, 时间]`），`t`（0…1）或 `year`，`cls`，`plan`（虚线全程），`labels`（停靠点名称，自动避让），`placed`（几条航线共用的避让数组），`dim` | `head`，`started`，`done`，`progress`，`stops` |
| `globe` | 地球（正射）；夜半球用深一档的海陆色；画 `belts` 时整个球面铺满色带，不画海陆和经纬网（照图 3.10） | 球心 | `r`，`center`（朝向观众的 `[经度, 纬度]`），`sun`（晨昏线、夜半球、直射点），`belts`（直射点纬度：气压带色带和风向），`focus` | `project(lon, lat)`（背面为 `null`），`center`，`r` |
| `pressureBelts` | 地图上的七个气压带、六个风带，随直射点移动；色带不透明，盖住 `worldMap` 的海陆，只留灰色海岸线 | 同 `worldMap` | `unit`，`bounds`，`sunLat`，`labels`，`labelLon`，`focus`（`'pressure'` / `'wind'` / `'cells'`），`lines`（压在色带上的纬线，同 `worldMap`，默认 `['equator']`） | `belts`（各带纬度和纵坐标） |
| `circulation` | 三圈环流剖面：纬度竖排（北在上），高度向左，地面贴着地图西边 | 地面与赤道的交点 | `unit`（与地图相同），`depth`，`sunLat`，`labels`，`names`，`focus` | `ground`，`belts` |
| `timeAxis` | 年份轴：时段色条（航程、朝代）自动分行，事件点，当前年份竖线 | 轴的左端 | `width`，`from`，`to`，`step`，`spans`（`{ name, from, to, cls, dim, current }`），`events`（`{ at, name }`），`t`，`bc`（负数年份写「前 221」） | `X(year)`，`year(x)`，`y` |

不画图的工具：`beltModel(sunLat)` 各带纬度（地图、地球、剖面都用它，`sunLat` 夹在回归线之间，各带移动 `sunLat × 0.3`，极地高压带留在两极）；`sunLat(月, 日)` 直射点纬度；`sunPoint(月, 日, 世界时)` 直射点经纬度；`seaCheck(points, { allow })` 开发时查航线是否穿过陆地，返回空数组才算通过，窄海峡（麦哲伦海峡）写进 `allow`；`earthCanvas(宽)` 给 Three.js 地球用的贴图。

- **气压带风带**：颜色由函数固定，按人教版选择性必修 1 图 3.10、3.11：高压带绿（`cat-3`）、低压带浅紫（`geo-low`），风带浅米黄底，风向箭头和环流圈品红（`geo-wind`）。色带平涂不透明，画在 `worldMap` 之后会盖住海陆和纬线，只留海岸线；回归线、极圈用 `pressureBelts` 的 `lines` 画。页面不另配色，图例用同色短线 `.bd-key-cat-3` / `.bd-key-geo-low` / `.bd-key-geo-wind`。纬度由 `worldMap` 的经纬网标注（`labels`），气压带不另写。
- **航线**：航点只放在海上，绕过海角多放几个；港口、登陆点、海峡写名称和日期，同一地点停留写到达、离开两个点。写完运行 `seaCheck`。110m 海陆看不到的小岛（巴哈马、加那利、佛得角、关岛）已由小岛数据补上，更小的岛（霍蒙洪岛、蒂多雷岛）只画停靠点。
- **剖面和地图对齐**：两者用同一个 `unit`、同一个 `L.Y(0)`，同一纬度在同一高度。

### earth.js：光照图、太阳视运动

只画经纬网，不画海陆，不依赖 d3；拼入时 `inline.py` 自动带上 art.js。直射点纬度用 geo.js 的 `sunLat(月, 日)` 算好再传；黄赤交角常量 `EARTH_TILT`（23°26′）。

| 函数 | 画什么 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `lightingDiagram` | 教材样式光照图：浅蓝地球加经纬网，夜半球、晨昏线、直射点、平行的太阳光线；侧视或南北极上空俯视 | 球心 | `r`，`sunLat`，`view`（`'side'` / `'north'` / `'south'`），`tilt`（侧视时观众抬高的角度，0 时纬线是直线，15 同图 1.16），`graticule`，`parallels`，`lines`，`labels`，`rays`，`night`，`dayArcs`（纬度数组：昼弧、夜弧），`dayLength`（`true` 或纬度数组：写昼长），`noonAngle`（`true` 或纬度数组：写正午太阳高度），`zones`（五带），`highlight` | `center`，`r`，`sun`，`north` / `south`，`project(lat, 时角)`，`parts` |
| `sunPath` | 太阳视运动：地平圈和天穹，几天的太阳路径（上午实线、下午虚线），正午太阳高度，日出日落点和时刻，此刻的太阳和立杆影子 | 观测点（地平圈中心） | `r`，`depth`，`lat`，`paths`（`[{ sunLat, name }]`，默认夏至、二分、冬至），`focus`，`hour`（地方时），`shadow`，`labels` | `center`，`top`，`paths`（`noon`、`rise`、`set`、`altitude`、`day`），`sun`，`shadow`，`project(高度角, 方位角)` |

### geo-chart.js：气候图表

不依赖 d3；拼入时 `inline.py` 自动带上 art.js。

| 函数 | 画什么 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `climograph` | 气温曲线降水柱状图：左轴气温、右轴降水量，共用格线；几地并排时用同一套纵轴 | 图框左上角 | `temp`，`prec`（各 12 个月），`name`，`type`，`width`，`height`，`cells`，`tempRange`，`precRange`，`hide`（隐去气候类型），`month`（突出某月），`stations`（`[{ name, type, temp, prec }]` 并排），`gap`，`focus` | `box`，`X(月)`，`T(℃)`，`P(mm)`，`at`；并排时加 `boxes`、`panels` |

### geo-map.js：时区图、气候类型图

第一行 `@requires` 和 geo.js 相同，拼入时 `inline.py` 自动带上 d3-geo、topojson-client 和海陆数据；不依赖 geo.js。坐标和 `worldMap` 相同（`(x, y)` 是经度 0°、纬度 0°，`unit`，`bounds`），同页叠 `route`、`pin` 时位置对得上。

| 函数 | 画什么 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `timeZones` | 时区和国际日界线：海上蓝黄相间时区条，时区名一行、经度一行、地球自转方向，本初子午线、日界线（示意折线）；给世界时时在图下写区时和两个日期 | 同 `worldMap` | `unit`，`bounds`（默认 `[-202.5, -60, 202.5, 80]`），`utcHour`，`date`（`[月, 日]`：中时区的日期），`cities`（`[[经度, 纬度, 名称, 时区]]`），`zoneLabels`，`dateLine`，`meridian`，`rotation`，`focus`（时区序号数组） | `project`，`X`，`Y`，`box`，`top`，`bottom`，`zone(lon)` |
| `climateMap` | 世界气候类型分布（人教版 11 类，按教材图例填色，类型界线是示意，海岸是真实的），图例，代表地点 | 同 `worldMap` | `unit`，`bounds`（默认 `[-30, -60, 330, 80]`，太平洋居中），`focus`（类型名或数组），`legend`，`legendCols`，`stations`（`[[经度, 纬度, 编号]]`），`graticule`，`labels` | `project`，`box`，`bottom`，`stations`，`legend` |

### atmos.js：锋面、等压线、气旋、风带洋流模式

拼入时 `inline.py` 自动带上 art.js。名称就地写在图上，不用引线标注框。

| 函数 | 画什么 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `front` | 冷锋、暖锋、准静止锋剖面（冷气团、暖气团、锋面、云、雨）或平面锋线符号 | 左上角 | `type`: 'cold'/'warm'/'stationary'；`view`: 'section'/'plan'；`t` 锋面推进 0–1；`point` 观测点；`rain`；`width`=960、`height`；`labels`、`highlight`、`hidden` | `{parts, box, front, point?, state?, weather?}` |
| `isobars` | 等压线分布图，默认照图 3.5 的高、低、脊、槽、鞍模式图，可加锋线和风向判读 | 左上角 | `width`=960、`height`=680；`centers` [{x,y,p,r}]；`base`=1008、`interval`=2.5；`labels`、`marks`、`axes`、`fronts`；`probe` {at, friction}；`hemisphere`；`highlight` | `{parts, box, p(x,y), probe?}` |
| `cyclone` | 气旋或反气旋的平面图（等压线、气压梯度力、风向）和剖面图（气流、云、雨或晴） | 平面中心 | `type`: 'cyclone'/'anticyclone'；`hemisphere`: 'N'/'S'；`view`: 'plan'/'section'/'both'；`r`=200；`forces`、`wind`、`weather`、`labels`、`highlight`、`hidden` | `{parts, box, center, ground}` |
| `gyreModel` | 风带、气压带和大洋环流模式（图 4.11 的两个梭形） | 左上角 | `h`=640；`parts`: ['winds','currents']；`hemisphere`；`blank` 空白版；`labels`、`highlight`、`hidden` | `{parts, box, Y(lat), winds, currents}` |

### ocean.js：海平面气压、洋流

第一行 `@requires` 带上 geo.js 和 atmos.js；默认范围 `bounds = [-30, -70, 330, 80]`，太平洋居中。

| 函数 | 画什么 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `seaLevelPressure` | 1 月或 7 月海平面气压分级填色图（示意气压场），带等压线、高低中心和图例 | 左上角 | `month`: 1/7；`unit`=4.5；`bounds`；`fill`、`lines`、`labels`、`names`；`map` 传给 worldMap 的选项 | `{project, box, p(lon,lat), centers}` |
| `oceanCurrents` | 世界表层洋流（暖流红、寒流绿，一串箭头），可加北印度洋季风洋流和渔场 | 左上角 | `unit`；`bounds`；`season`: 'winter'/'summer'；`names`；`focus` 洋流名数组；`fisheries`；`labels`；`map` | `{project, box, currents, fisheries}` |

### landform.js：地貌剖面（岩层、板块边界、河谷、垂直带谱）

结构图，接口同生物结构图：共用 opts `scale`、`highlight`、`hidden`、`labels`，返回 `{ parts, box }`，名称用 callouts 画在两侧。拼入时自动带 art.js，不带 d3-geo 和海陆数据。颜色由函数固定（`--land-*`），页面不另配色。

| 函数 | 画什么 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `strata` | 岩层：褶皱剖面（七层，① 最老，左背斜右向斜，侵蚀后地形倒置，侵蚀掉的层画虚线）、斜视块体（挤压拱起、拉伸下凹）、断层块体（垂直位移、水平位移）。结构：背斜、向斜、山岭、谷地（拉伸时是岩层）；断层 | 正面底边中点 | `mode`（`'fold'` / `'fault'`），`view`（`'section'` / `'block'`），`layers`，`force`（褶皱 −1…1，>0 挤压、<0 拉伸；断层 0…1），`erosion`（0…1），`fault`（`'vertical'` / `'strike'`），`offsets`（各岩块升降 −1…1，默认 `[0, −1, 0]`），`arrows`，`numbers` | `parts`，`box`，`surface`（地表折线） |
| `plateBoundary` | 板块边界剖面：洋陆俯冲（海沟、地震、熔融、海岸山脉上的火山）、陆陆碰撞（褶皱山系、山根）、张裂（示意：裂谷 → 新洋壳和海水） | 剖面底边中点 | `type`（`'subduct'` / `'collide'` / `'rift'`），`t`（演变 0…1），`arrows` | `parts`（大洋板块、大陆板块、海沟、海岸山脉、软流层、地震、熔融、褶皱山系、裂谷、海洋），`box` |
| `riverValley` | 河谷演变块体：正面是河湾顶点的横剖面（左凹岸陡、右凸岸缓有堆积），顶面是弯曲的河道；t 从「V」形谷到槽形谷 | 正面底边中点 | `t`（0…1），`view`（`'block'` / `'section'` / `'plan'`），`arrows` | `parts`（河流；弯曲后有凹岸、凸岸；谷底变宽后有河漫滩），`box` |
| `altitudeZones` | 山地垂直带谱：两坡自然带沿坡面画成色带，分界写海拔，左边海拔轴；默认喜马拉雅山脉南北坡（图 5.12） | 山峰正下方海拔 0 m 处 | `unit`（每米像素，默认 0.09），`peak`（`{ name, height }`），`slopes`（两坡 `[{ name, base, zones: [{ name, from, to, cls }] }]`，左先右后），`axis` | `parts`（各自然带、两坡坡名），`box`，`Y(海拔)`，`peak` |

## 写法

### 用一个量联动两张图

适合：学生要看出同一个原因在两种视图里各造成什么，例如直射点移动时，光照图上的晨昏线和地图上的昼长一起变。

```js
var T = GEO_TROPIC, SEASON_LAT = [0, T, 0, -T];
var INIT = { sunLat: 0, lat: 40, season: 0 };
var state = Object.assign({}, INIT);
var SUN_LON = 120, MAP = [SUN_LON - 180, -90, SUN_LON + 180, 90];
var R = 112, GAP = 48, RAYS = 44;   // 光照图地球半径（按地图的经度单位）、两图间距、太阳光线长度

// 模型：纬度 φ 的昼长。cos H = −tan φ · tan δ，昼长 = 2H / 15°（小时）。
function model(lat, sunLat) {
  var k = Math.tan(lat * Math.PI / 180) * Math.tan(sunLat * Math.PI / 180);
  if (k >= 1) return { hours: 24, H: 180, state: '极昼' };
  if (k <= -1) return { hours: 0, H: 0, state: '极夜' };
  var H = Math.acos(-k) * 180 / Math.PI;
  return { hours: 2 * H / 15, H: H, state: null };
}

// 一张完整的图：两种视图共用一个 fit，主画面和对比都调它。
function scenePart(g, svg, sunLat, lat) {
  // 两图并排或上下叠放，取单位长度大的一种
  var a = fit(svg, [0, 0, 1, 1], { pad: 72 }).area, w = a.w - 144, h = a.h - 144;
  var side = [MAP[0] - GAP - 2 * R - RAYS, -R, MAP[2], R], stack = [MAP[0], -90, MAP[2], 90 + GAP + 2 * R];
  var wide = Math.min(w / (side[2] - side[0]), h / (side[3] - side[1])) >= Math.min(w / (stack[2] - stack[0]), h / (stack[3] - stack[1]));
  var L = fit(svg, wide ? side : stack, { pad: 72 });
  var cx = wide ? MAP[0] - GAP - R : SUN_LON, cy = wide ? 0 : 90 + GAP + R;
  var u = L.unit, m = model(lat, sunLat);
  var E = globe(g, L.X(cx), L.Y(cy), { r: R * u, center: [SUN_LON + 90, 0], sun: [SUN_LON, sunLat], lines: ['equator', 'tropics', 'polar'] });
  // … 光照图上的太阳光线、纬线 φ（E.project 取点）
  worldMap(g, L.X(0), L.Y(0), { unit: u, bounds: MAP, lines: ['equator', 'tropics', 'polar'], labels: 'right', sun: [SUN_LON, sunLat] });
  var ly = L.Y(lat);
  if (m.H > 0) svgEl(g, 'line', { x1: L.X(SUN_LON - m.H), y1: ly, x2: L.X(SUN_LON + m.H), y2: ly }, 'bd-main bd-cat-1');
  return L;
}

var svg = $('figure'), scene = $('scene'), L;
function clearSeason() { [].forEach.call($('season').children, function (b) { b.setAttribute('aria-checked', 'false'); }); }
var sun = handle(svg, 'observe', function (x, y) {
  state.sunLat = Math.max(-T, Math.min(T, Math.round((L.Y(0) - y) / L.unit)));
  if (Math.abs(state.sunLat) > T - 0.5) state.sunLat = Math.sign(state.sunLat) * T;
  clearSeason(); draw();
}, null, { axis: 'y' });

function draw() {
  scene.textContent = '';
  L = scenePart(scene, svg, state.sunLat, state.lat);
  sun.at(L.X(SUN_LON), L.Y(state.sunLat));
  sun.track([L.X(SUN_LON), L.Y(T)], [L.X(SUN_LON), L.Y(-T)]);
  var m = model(state.lat, state.sunLat);
  $('r-day').textContent = fmt(m.hours, 1);
  $('r-state').hidden = !m.state;
  $('r-state').textContent = m.state || '';
}
toggles($('season'), function (i) { state.season = i; if (i < 4) state.sunLat = SEASON_LAT[i]; draw(); });
```

- 两种视图用同一个 `fit`、同一个 `L.unit`，拖动点的位置用 `L.Y(纬度)` 换算。两张图各自调 `fit` 时，同一纬度不在同一高度，拖一处另一处对不上。
- 拖动点只改驱动量 `sunLat`，两张图都在 `draw()` 里从 `state` 重画，不在拖动回调里改图形。
- 拖到回归线附近时吸到 `GEO_TROPIC`，读数写成 23°26′，不写 23° 或 24°。
- 预设（春分、夏至……）只设 `state.sunLat`；拖动直射点时清掉预设的选中状态，读数和按钮才不矛盾。

### 拖分割线对比两种状态

适合：学生要比较同一张图在两个时刻的差别，例如冬至日和夏至日的昼夜分布。

```js
function latText(v) { return Math.abs(v) < 0.05 ? '0°' : Math.abs(Math.abs(v) - T) < 0.01 ? '23°26′' + (v > 0 ? 'N' : 'S') : fmt(Math.abs(v), Math.abs(v - Math.round(v)) < 0.05 ? 0 : 1) + '°' + (v > 0 ? 'N' : 'S'); }
var cmp = compare($('figure').parentElement,
  function (g, s) { scenePart(g, s, -T, state.lat); },
  function (g, s) { scenePart(g, s, T, state.lat); }, { mode: 'swipe', labels: ['冬至日', '夏至日'] });

function draw() {
  var both = state.season === 4;            // 预设组的最后一项是「冬夏对比」
  svg.style.display = both ? 'none' : '';
  cmp.show(both);
  if (both) cmp.draw();
  // … 不对比时照常画主画面
  var w = model(state.lat, -T), s = model(state.lat, T);
  $('r-sun').closest('.bd-reading').hidden = both;   // 对比时控件行已写明「冬夏对比」，直射点读数让出位置
  $('r-sun').textContent = latText(state.sunLat);
  $('r-day').textContent = both ? fmt(w.hours, 1) + ' / ' + fmt(s.hours, 1) : fmt(model(state.lat, state.sunLat).hours, 1);
}

// 按步推进：每一步设定直射点和观察的纬度，两张图跟着变
var STEPS = [
  { sunLat: 0, lat: 40, hint: '拖纬线，看各地昼长' },
  { sunLat: T, lat: 40, hint: '北半球昼长怎样变' },
  // …
];
stepper($('prev'), $('next'), $('hint'), STEPS, function (i) {
  var st = STEPS[i];
  state.season = SEASON_LAT.indexOf(st.sunLat); state.sunLat = st.sunLat; state.lat = st.lat;
  [].forEach.call($('season').children, function (b, k) { b.setAttribute('aria-checked', k === state.season ? 'true' : 'false'); });
  draw();
});
coverable($('r-day').closest('.bd-reading'));   // 老师点昼长读数可以遮住，让学生先猜
resetButton($('reset'), function () { Object.assign(state, INIT); draw(); });
```

- A、B 两边都调同一个 `scenePart`，只换状态参数；两边版面才完全一样，分割线两侧对得上。
- 对比时读数写两种状态各自的值（「冬 / 夏昼长」），不写当前拖动的值。
- 每一步在 `onStep` 里直接改 `state` 再 `draw()`，翻页时图和读数一起变，切换组的选中项也跟着改。
