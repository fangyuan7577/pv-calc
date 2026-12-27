# PROJECT_STATE — 项目当前状态（交接用）

> 初始化于自动改进循环启动时。**易腐烂字段（HEAD / 用例数）每轮前用命令重新核对。**
> 核对命令：`git log --oneline -1`、`cd src; ..\.venv\Scripts\python.exe -m pytest -q`

## 1. 项目定位

《光伏项目收益测算器（pv-calc）》：PySide6 Windows 桌面「售前快速估算工具」。
输入装机容量、日照/辐照、电价、投资等前期参数，测算 IRR / NPV / LCOE / 回收期 / 逐年现金流 / 光储模拟 / 蒙特卡洛 / HTML 报告。
**定位钉死为前期估算，不替代 PVsyst/SAM**（README 顶部 / 报告页眉 / 关于窗三处声明，勿删）。

## 2. 当前状态

| 项 | 值 |
|---|---|
| 版本 | `4.2.0`（`main_window.py::APP_VERSION` 与 `version_info.txt` 一致，以 `bump_version.py --check` 为准）；v4.2 已发布（tag `v4.2`），本轮改动累积至 Unreleased |
| 分支 | `main` |
| 测试 | 452 个 `def test_`，`pytest -q` 全绿（2026-12-27 实跑 452 passed） |
| 环境 | 项目内 `.venv/`（Python 3.13，`pip install -r src/requirements.txt -r src/requirements-dev.txt`）；测试在 `src/`，`pytest.ini` 也在 `src/`，conftest 已设 offscreen |
| CI | `.github/workflows/build-windows.yml`：push main 只跑 pytest；打 `v*` 才 build + Release |
| 基线自检 | `cd src; ..\.venv\Scripts\python.exe -m compileall .` 通过；中文源码无 `\ufffd` |

## 3. 关键指标 / 口径（详见 README §12 与 docs/FORMULAS.md）

- 电价：省级燃煤发电基准价（元/kWh，含税，上网侧），31 省约 357 市；河北拆冀北/冀南、内蒙拆蒙东/蒙西。
- ⚠ 待核：陕西 0.3545（多来源）、西藏（无常规燃煤基准价，留空）；**禁止自行估算/改价**。
- 温度两套口径：主界面「日均最高温×0.4%」近似；光储逐时 NOCT。
- 已知偏乐观项：储能无衰减/更换成本；LCOE 未含逆变器更换/保险/清洗。
- 可调口径（默认 = 不计，向后兼容）：电价/运维年增长、所得税率（折旧税盾）、期末残值、可折旧比例。开启后 IRR/NPV/回收期随之变化；不含融资杠杆、建设期利息与增值税等其它税种。

## 4. 目录 / 关键文件

```
src/calculator.py      财务核心（发电量/衰减/净收益/回收期/IRR/NPV/动态回收/LCOE）★禁改
src/solar_model.py     光伏物理（NOCT 温度、温度折损、逆变器容配比削峰、损失瀑布）★需授权
src/load_storage.py    光储逐时能量流、季节/离线年化、储能经济性、三策略 ★需授权
src/montecarlo.py      蒙特卡洛风险模拟 ★需授权
src/decision.py        绿证/碳收益、目标 IRR 反算
src/main_window.py     PySide6 界面（约 5600 行，禁止整读，grep 定位）
src/prices.py + pricing_data.json  电价数据层 ★禁改
src/report_generator.py  HTML/CSV 报告导出 ★禁改
src/validators.py      校验边界 ★禁改
src/preset_store.py    预设库 + 地区资源区/省份映射
src/batch_excel.py     批量测算
src/storage.py         SQLite 历史项目持久化 ★禁改
src/charts.py, style.qss, font_setup.py, applog.py  界面/样式/字体/日志
tests: src/test_*.py（17 个测试文件）
```

## 5. 自动改进循环结果

### 2026-12-27 第八轮（接入 powerpath-core，工程整合）
- **财务函数委托 powerpath-core**：`calculator.py` 的 `npv/static_payback/dynamic_payback/lcoe/cumulative_cashflow` 改为委托 vendor 的 `powerpath_core` 内核（`src/powerpath_core/`，逐字节复制自 core v0.1.0），公开签名/返回值不变；`opex_growth_pct` 在适配层展开成逐年数组；`None/inf/ValueError` 哨兵映射清楚；**`calculate_irr` 保持 `numpy_financial.irr` 不动**。新增 `test_vendor_core.py`（3 例：vendor 冒烟 + 委托等价 + 哨兵/非法 rate）。**452 测试逐值不变全绿**。

### 2026-12-27 第七轮（图表模块测试补齐，非核心口径）
- **charts.py 补测**：新增 `test_charts_extra.py`（9 例），覆盖 Y 轴自适应（正数据留白不归零 / 全平 / 全 0 / 空输入）、双方案对比（两线+图例+回本竖线）、雷达图（N 维闭合 + 分数夹取 0~100、空标签不报错）、电价敏感度（None 跳过、X 刻度完整）、占位图（提示文字 + 轴隐藏）。不改任何绘图逻辑，仅补测试。用例 443 → 452 全绿。

### 2026-12-27 第六轮（工程化与测试，非核心口径）
- **GUI 主路径补测**：新增 `test_gui_main_paths.py`（4 例），覆盖应用预设回填并重算、套用地区按省回填等效小时并重算、未选省份友好返回、目标 IRR 反算对话框构建并调用反算核心。核心反算逻辑已由 `test_decision.py` 充分覆盖，本轮仅补 GUI 端到端接线，不改任何源代码。用例 439 → 443 全绿。

### 2026-12-27 第五轮（工程健壮性，非核心口径）
- **降级可见（AGENTS.md 7.5）**已完成：`main_window.py` 关键业务路径（风险模拟前参数校验、应用预设回填储能、读取储能配置、预设弹窗提示、风险模拟启动取参、自定义负荷曲线解析、读取装机容量、容配比浮层生成）中原本静默的 `except: pass` 改为 `applog.get_logger().warning(..., exc_info=True)`，异常可通过 `app.log` 追溯。**不改计算口径 / 回退逻辑 / 返回值**；纯样式·主题·草稿辅助等非关键路径保持 `pass`。新增 `test_degradation_visible.py`（4 例）。用例 435 → 439 全绿。

### 2026-12-25 第四轮（经用户授权，核心口径）
- **IRR 多解 / 无解显式提示**已完成：`calculator.irr_diagnostics()`（x=1/(1+r) 多项式求根 + NPV 残差校验 + 符号变化），`compute_project` 输出 `irr_note`/`irr_roots_pct`/`irr_multi`/`sign_changes`（**不改主口径 irr/irr_pct 数值**）；`main_window` 结果区与 IRR 徽标 tooltip、`report_generator` CSV 均给出提示。新增 `test_irr_diagnostics.py`（7 例）+ GUI 例。用例 427 → 435 全绿。

### 2026-12-25 第三轮（经用户授权，核心口径）
- **所得税（折旧税盾）+ 期末残值**已完成：`calculator`（`depreciation_schedule`/`taxable_nets`/`cashflows_with_residual`/`irr_from_cashflows` + `compute_project` 统一口径）、`decision`（带税/残值时二分求真实 IRR，回代精确自洽；无税无残值仍走闭式解）、`preset_store`（三新键 + 兜底）、`main_window`（三输入框 + collect/_param_spins）、`report_generator`（参数表 + CSV 税盾/残值行 + 假设卡片分档）、`validators`（区间）全线打通。默认 tax=0/残值=0/可折旧=100 = 旧口径逐值一致。新增 `test_tax_residual.py`（17 例）+ GUI 接线例。用例 410 → 427 全绿。

### 2026-12-23 前两轮
- **D2 离线年值口径统一**：光储页 `run()` 缓存 `_year_result`，应用收益/导出 CSV 与摘要复用同一份年值。新增 `test_gui_storage.py::test_light_storage_offline_year_value_consistent`。
- 次目标：联网取数日志 `print`→`applog`；README 游离反引号清理。
- **电价/运维年增长率**（核心口径，经授权）：calculator/decision/preset_store/main_window/report_generator 全线打通，默认 0=多年不变。新增 `test_growth.py`。
- 测试 396 → 410 全绿。

## 6. 功能实现程度（如实）

- 核心测算 / 报告 / 光储 / 蒙特卡洛 / 目标反算 / 电价·运维年增长 / 所得税·残值：已接入主流程。
- POA 倾斜面转换、负荷 CSV 导入、周末/节假日负荷、多变量相关蒙特卡洛、融资杠杆与增值税：**未实现/未接入**（见 README §12、交接说明 §8）。
  - 注：所得税/残值/折旧税盾已在「售前估算」口径实现（简化版），但不含融资利息、增值税、加速折旧等。

## 7. 待办 / 可继续方向

- 降级可见（AGENTS.md 7.5）：`main_window.py` 关键路径 `except: pass` 补 `applog` 日志。
- 多期电价曲线 / 逐年价表（当前为单一基值 + 年增长率）。
- 融资杠杆 / 增值税 / 加速折旧 等更完整税务口径（当前所得税+残值为售前简化版）。
- GUI 离屏测试补充（反算弹窗、预设应用等主路径）。
- 物理模型：POA 倾斜面、负荷模板增强——均需用户授权。
