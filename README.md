# auction_915_925_smooth_scanner

A股 **09:15–09:25 集合竞价平滑轨迹扫描插件**。

这个仓库用于在 **集合竞价阶段** 扫描沪深主板中小票，寻找价格分时轨迹相对平滑、波动较小、接近直线且具有基本成交参与度的候选股票。它更适合做：

- 盘前纯竞价筛选
- 09:15–09:25 风向观察
- 竞价轨迹复核
- 平滑型竞价形态扫描

它和 `auction_915_925_smooth_scanner_v2` 不同：

- 本仓更强调 **轨迹平滑度 / 指标打分 / 全池扫描**
- V2 更强调 **三安模式 / 金螳螂模式** 两种特定竞价形态

---

## 1. 核心功能

### 1.1 集合竞价平滑扫描
只使用 **09:15:00 ~ 09:25:00** 的竞价数据，对候选股票进行扫描与评分。

### 1.2 轨迹质量评估
围绕竞价轨迹计算多个指标，用于判断一只票在竞价阶段是否表现出：

- 波动小
- 跳点离散低
- 价格变化次数少
- 接近线性抬升/平稳轨迹
- 有基本成交参与度

### 1.3 股票池构建与筛选
仓库内包含股票池构建脚本，可以生成并过滤默认股票池，而不是只依赖手工列表。

### 1.4 输出多格式结果
默认输出：

- CSV
- JSON
- Markdown

方便盯盘、复盘和二次处理。

---

## 2. 扫描目标

从沪深主板中小票中找出：

- 竞价轨迹平滑
- 相邻跳点离散低
- 价格变化次数少
- 线性拟合残差小
- 具备基本成交参与度

---

## 3. 默认股票池范围

默认只扫描：

- **沪深主板里的中小票**
- 当前优先使用 **深市 00 开头主板票** 作为核心池

默认排除：

- 创业板（如 `300xxx` / `301xxx`）
- 科创板（如 `688xxx` / `689xxx`）
- 北交所（如 `8xxxxx` / `4xxxxx`）
- ST / *ST / 退市整理样式股票
- 上市未满 60 个交易日的新股 / 次新股
- ETF / 基金 / 可转债等非普通股票品种

---

## 4. 数据路线

### 当前锁定默认主路径
- **pytdx / 通达信协议**

### 默认主入口
- `pipeline/run.py`

### 历史备用/探测文件仍在仓库中
仓库里还保留了：

- 东方财富相关 datasource / feasibility 探测脚本
- 腾讯相关 probe
- 新浪 datasource

但当前正式口径是：

> **默认主入口锁定为 pytdx only**

不要把默认主流程随意改回公网抓取链路。

---

## 5. 仓库结构

```text
auction_915_925_smooth_scanner/
├─ SKILL.md
├─ config.py
├─ models.py
├─ core/
│  ├─ filters.py
│  ├─ metrics.py
│  └─ scoring.py
├─ datasource/
│  ├─ eastmoney.py
│  ├─ helpers.py
│  ├─ normalize.py
│  ├─ pytdx_snapshot.py
│  ├─ sina.py
│  └─ tencent.py
├─ output/
│  └─ writer.py
├─ outputs/
│  └─ (运行结果/股票池文件)
├─ pipeline/
│  ├─ build_universe.py
│  ├─ build_universe_liutong5yi_marketcap100_full.py
│  ├─ feasibility_check.py
│  ├─ probe_eastmoney_feasibility.py
│  ├─ probe_tencent_feasibility.py
│  ├─ run.py
│  └─ run_liutong5yi_marketcap100_scan.py
├─ references/
│  ├─ sz_mainboard_codes.txt
│  └─ universe_rules.txt
└─ tests/
   └─ test_metrics.py
```

---

## 6. 使用方法

### 6.1 默认扫描

```powershell
python pipeline\run.py --date auto_today
```

### 6.2 指定日期

```powershell
python pipeline\run.py --date 2026-04-20
```

### 6.3 仅扫描自定义股票

```powershell
python pipeline\run.py --date 2026-04-20 --universe-mode custom --symbols sh600703 sz000001
```

适合：

- 只想复核少数股票
- 临时观察特定票的竞价轨迹

---

## 7. 股票池功能

这个仓库**有股票池功能**，而且比 V2 更完整一些。

### 7.1 默认股票池文件
主入口 `pipeline/run.py` 默认读取：

- `outputs/sz_mainboard_00_universe.json`

### 7.2 股票池构建脚本
可用脚本包括：

#### 构建深市 00 主板基础池
```powershell
python pipeline\build_universe.py
```

会生成：

- `outputs/sz_mainboard_00_universe.json`
- `outputs/sz_mainboard_00_universe_stats.json`
- `outputs/listing_days_cache.json`

#### 构建“流通股本 + 市值约束”全量池
```powershell
python pipeline\build_universe_liutong5yi_marketcap100_full.py
```

会生成：

- `outputs/liutong5yi_marketcap100yi_universe_full.json`

### 7.3 股票池特点
这个仓库不只是“读取股票池”，还包含：

- 股票池基础代码来源
- 过滤规则
- 新股/次新股缓存辅助过滤
- 市值 / 流通股本口径筛选

所以它确实可以算有**股票池生成 + 使用**能力。

---

## 8. 输出结果

默认生成：

- `outputs/auction_smooth_YYYYMMDD.csv`
- `outputs/auction_smooth_YYYYMMDD.json`
- `outputs/auction_smooth_YYYYMMDD.md`

### 核心指标
- `range_ratio`
- `jump_std_ratio`
- `change_ratio`
- `rmse_ratio`
- `amt_float_ratio`
- `smooth_score`

### 输出原则
- 中文输出
- 明确标记数据源
- 明确标记失败原因
- 如果是降级数据，必须标明粒度与置信度下降

---

## 9. 硬约束

- 只使用 **09:15:00 ~ 09:25:00** 数据
- 禁止使用 **09:30 之后** 的任何数据
- 禁止用日 K 或普通盘中 K 线冒充竞价逐点数据
- 如果数据源只能提供分钟聚合，必须标记为 `minute_agg` 降级

---

## 10. 适用场景

适合：

- 集合竞价纯筛选
- 盘前风向确认
- 竞价平滑轨迹复核
- 主板中小票竞价形态观察

不适合：

- 收盘复盘总引擎
- 创业板 / 科创板高弹性玩法
- 盘后基本面选股
- 开盘后 09:30 以后的普通盘中趋势判断

---

## 11. 环境要求

建议环境：

- Windows
- Python 3.12
- 可访问 pytdx / 通达信行情
- 若使用股票池构建脚本，可能需要相关依赖（如 `akshare`、`pytdx`）已安装

---

## 12. 当前定位

这个仓库更像：

> **竞价阶段“平滑轨迹型”扫描底座 + 股票池构建工具**

如果你要的是：

- 竞价轨迹平滑度
- 量化指标打分
- 股票池批量扫描

优先看这个仓。

如果你要的是：

- 三安模式
- 金螳螂模式
- 09:24:30 最后一击

更适合看它的 V2 分支思路：

- `auction_915_925_smooth_scanner_v2`
