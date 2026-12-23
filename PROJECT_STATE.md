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
| 测试 | 410 个 `def test_`，`pytest -q` 全绿（2026-12-23 实跑 410 passed） |
| 环境 | 项目内 `.venv/`（Python 3.13，`pip install -r src/requirements.txt -r src/requirements-dev.txt`）；测试在 `src/`，`pytest.ini` 也在 `src/`，conftest 已设 offscreen |
| CI | `.github/workflows/build-windows.yml`：push main 只跑 pytest；打 `v*` 才 build + Release |
| 基线自检 | `cd src; ..\.venv\Scripts\python.exe -m compileall .` 通过；中文源码无 `\ufffd` |

## 3. 关键指标 / 口径（详见 README §12 与 docs/FORMULAS.md）

- 电价：省级燃煤发电基准价（元/kWh，含税，上网侧），31 省约 357 市；河北拆冀北/冀南、内蒙拆蒙东/蒙西。
- ⚠ 待核：陕西 0.3545（多来源）、西藏（无常规燃煤基准价，留空）；**禁止自行估算/改价**。
- 温度两套口径：主界面「日均最高温×0.4%」近似；光储逐时 NOCT。
- 已知偏乐观项：储能无衰减/更换成本；LCOE 未含逆变器更换/保险/清洗；税前、全自有资金。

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

## 5. 上一轮自动改进循环结果（2026-12-23）

- **D2 离线年值口径统一（已完成）**：光储页 `run()` 缓存 `_year_result`，`_apply_income`（应用收益）与 `_export_csv` 复用同一份年值；此前二者用 `annualize(单日)×365`（SOC 不跨日结转）比面板摘要（`annualize_days` 连续 365 天 SOC 结转）偏高，「应用收益」折算等效电价与摘要「综合套利收益」对不上。新增回归 `test_gui_storage.py::test_light_storage_offline_year_value_consistent`。
- 次目标完成：`main_window.py` 联网取数日志 `print`→`applog`；README 容配比问答游离反引号清理。
- **第二轮（经用户授权改核心口径）：电价/运维年增长率**。`calculator`（`yearly_net_income`/`lcoe`/`sensitivity_irr`/`compute_project`）、`decision`（反算三函数）、`preset_store`（PRESET_KEYS/sanitize）、`main_window`（高级选项两输入框 + collect/_param_spins/敏感度透传/假设提示）、`report_generator`（参数表 + 假设卡片）全线打通；默认 0 = 多年不变，向后兼容，所有既有默认结果不变。新增 `test_growth.py`（15 例）与 GUI 接线例。
- 测试 396 → 410 全绿；`compileall` 通过；中文源码无 `\ufffd`。

## 6. 功能实现程度（如实）

- 核心测算 / 报告 / 光储 / 蒙特卡洛 / 目标反算 / 电价·运维年增长：已接入主流程。
- POA 倾斜面转换、负荷 CSV 导入、周末/节假日负荷、多变量相关蒙特卡洛、税务/融资：**未实现/未接入**（见 README §12、交接说明 §8）。

## 7. 待办 / 可继续方向

- 降级可见（AGENTS.md 7.5）：`main_window.py` 关键路径 `except: pass` 补 `applog` 日志（下一轮主目标）。
- GUI 离屏测试补充（反算弹窗、预设应用等主路径）。
- 物理/财务模型增强（POA、负荷模板、蒙特卡洛相关性、税务）——均需用户授权。
