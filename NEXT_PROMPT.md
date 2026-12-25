# NEXT_PROMPT — 下一轮唯一目标

> 规则：每轮结束前复盘摩擦点并重写本文件；删除已完成/过时项；硬约束永远保留；本文件 ≤ 60 行。

## 本轮（刚完成）复盘
- 已新增**所得税（折旧税盾）+ 期末残值**（核心口径，经用户授权）：calculator/decision/preset_store/main_window/report_generator/validators 全线打通；默认 tax=0/残值=0/可折旧=100 跨口径向后兼容。新增 `test_tax_residual.py`。用例 410 → 427 全绿。
- 摩擦点①：带税/残值后净收益对投资/电价非线性，反算闭式解失效 → 已改为「默认走闭式解、带税/残值走二分求 compute_project 真实 IRR」，回代精确自洽。
- 摩擦点②：新增参数键牵动 6 处（collect/_param_spins/preset_store/sanitize/report PARAM_LABELS/_normalize_params/validators），本次成套同步；下次同样要成套。

## 唯一主目标 — IRR 多解 / 无解显式提示（审计 P2-9）
`numpy_financial.irr` 依赖迭代初值，现金流多次变号时可能多解或无解，当前无提示，极端项目可能得到误导性 IRR。

- 做法：在 `calculator` 增加一个稳健 IRR 求解 + 诊断函数（如 `irr_diagnostics(cashflows)`）：用多项式根（numpy.roots）或符号变化计数判断候选 IRR 个数；`compute_project` 输出 `irr_note`（如「多解，取最接近 r 的正解」「无实解」）。
- 验收：单符号变化正常项目行为完全不变（逐值一致）；构造多次变号用例能识别「多解/无解」并给出说明；`pytest -q` 全绿（用例数增加）；`compileall` + 无 `\ufffd`。
- 注意：**不得改变默认项目的既有 IRR 数值**；诊断信息只做提示，不改主口径。

## 次目标（最多 2 个）
- 次 1：`main_window.py` 关键路径 `except: pass` 补 `applog` 日志（降级可见，AGENTS.md 7.5）。
- 次 2：GUI 离屏用例覆盖「目标反算弹窗（带税/残值）」「预设应用」。

## 待用户授权（不得擅自改）
- 融资杠杆 / 增值税 / 加速折旧等更复杂税务口径属核心口径，改前先问用户。
- 电价估改（`prices.py`/`pricing_data.json`）一律禁止；陕西/西藏待核项不得自行填值。

## 已知风险
- `main_window.py` 约 5700 行，禁止整读；`grep` 定位 + 局部读。
- 新增/删除参数键务必成套同步（见上「摩擦点②」清单），并跑全量测试。

## 禁止事项（硬约束，不得删除）
- 不修改 wss-capopt、scada-platform；不整仓扫描无关目录。
- **main_window.py 禁止整读；必须 grep 定位 + 局部读**；单文件 > 400 行先局部读。
- 中文源码 UTF-8；禁止 PowerShell 批量替换 / Set-Content 改中文；禁止 `\ufffd`；编码核对用 Python 读字节。
- **禁改核心（需用户授权）**：`calculator.py`、`storage.py`、`prices.py`+`pricing_data.json`、`report_generator.py`、`validators.py`；`solar_model.py`、`load_storage.py`、`montecarlo.py` 亦需授权。
- 不主动 git push、不自动发 Release / 打 tag / 升版本号（默认只本地 commit；v4.2 已发布，改动攒进下一版）。
- 测试不全绿不进入下一功能；失败只输出摘要并自修，最多 3 轮。
- 不引入重依赖；依赖以 `src/requirements*.txt` 为准。
- 只开 1 个主目标。
