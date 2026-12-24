# 空间计算与SQL交付

用户要单一空间判定时严格限于查询、结果和要求的断言，不添加地址清洗、地图服务、建表、缓存或生产架构。工具验证只在隔离测试范围进行，不能顺手改生产库。

## 语义和坐标

核对坐标来源、SRID、经纬顺序、合法范围、缺失/非有限值及单位。不能自动交换错位经纬度或接受数据库强制归一化来“修复”数据错误。`ST_SetSRID` 是声明坐标系，不是变换坐标；投影变换与坐标标注分开。

根据目标版本的 [ST_DWithin](https://postgis.net/docs/ST_DWithin.html) 和 [ST_Distance](https://postgis.net/docs/ST_Distance.html) 核对重载：geography 用米且默认椭球模型；4326 geometry 的单位不是米。若任务笼统说球面而指定默认 geography 接口，应说明默认语义，不擅自设 `use_spheroid=false` 改变预期数值。

包含边界与距离模型保持一致。使用未舍入的距离/空间谓词分类，展示时才舍入到0.1米等要求精度；不能先四舍五入再判临界点。空间半径范围不等于车辆路网可达范围，但用户定义就是半径时不得更换问题。

## 必须在构点表达式外保护错误行

不要假设 WHERE、普通CTE或 LATERAL 的书写顺序能保证错误坐标永远不进入构点/转换；优化器可能重排。对逐行非聚合构点，用数据相关 CASE 将整个构点及 geography 转换放入合法分支：

```sql
CASE
  WHEN lon IS NOT NULL AND lat IS NOT NULL
       AND lon BETWEEN -180 AND 180
       AND lat BETWEEN -90 AND 90
  THEN ST_SetSRID(ST_MakePoint(lon, lat), 4326)::geography
  ELSE NULL::geography
END
```

随后从该安全值计算距离与范围；保留所有输入行，错误状态与NULL距离对应。CASE不应被泛化为对常量折叠、聚合或任意表达式的万能执行顺序保证；需要时查 [PostgreSQL表达式求值规则](https://www.postgresql.org/docs/16/sql-expressions.html#SYNTAX-EXPRESS-EVAL)。

## 可执行断言

普通 SQL 的 CTE 内不能写 PL/pgSQL `EXECUTE`。需动态执行时使用合法的 `EXECUTE ... INTO` 等语法，或优先用普通CTE一次定义结果并生成各断言。参见 [PL/pgSQL动态命令](https://www.postgresql.org/docs/16/plpgsql-statements.html#PLPGSQL-STATEMENTS-EXECUTING-DYN)。不要为复用查询引入无效语法。

断言需验证完整集合及多重性，而非只对筛出的剩余行 `bool_and`：总行数、唯一键/重复、预期分类映射、错误行集合和NULL距离均应受检。可用排序数组精确比较，或双向 `EXCEPT ALL` 加必要字段检查；仅单向包含检查会漏掉额外行。

避免空集/NULL被当通过，特别是缺失边界点时的标量子查询。断言布尔值用明确的 `IS TRUE` 或等价失败机制；若使用 PL/pgSQL ASSERT，确认测试环境未禁用断言，或用明确条件抛异常。

有边界测试时比较原始距离/谓词，同时要求目标ID存在且唯一。做有意义的反例验证：删一行、加重复/额外错误行、交换一项分类、改变近边界点，预期断言应失败。测试结果与主查询共用同一逻辑，避免三份查询漂移。

## 验证状态

具备环境时记录 PostgreSQL/PostGIS 版本、SQL执行、输出和 NOTICE/WARNING；有效结果碰巧正确，但错误坐标产生强制修正提示，仍可能违反题目要求。没有目标数据库时可给代码和独立复算的预期值，但明确未在指定引擎执行；其他语言近似计算不能冒充PostGIS验证通过。
