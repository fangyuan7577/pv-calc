# NEXT_PROMPT — 下一轮唯一目标

> 规则：每轮结束前复盘摩擦点并重写本文件；删除已完成/过时项；硬约束永远保留；本文件 ≤ 60 行。

## 本轮（刚完成）复盘
- 主目标 D2「光储离线年值口径统一」已完成（缓存 `_year_result`，摘要/应用收益/导出 CSV 同源）。
- 第二轮（经用户授权）新增**电价/运维年增长率**（默认 0=多年不变，向后兼容），打通 calculator/decision/preset_store/main_window/report_generator；新增 `test_growth.py`。用例 397 → 410 全绿。
- 摩擦点：`report_generator.PARAM_LABELS` 扩键后，直接调用导出 API 且不传新键的旧测试会 KeyError → 已用 `_normalize_params` 兜底；DEFAULT_PRESETS 与 PRESET_KEYS 结构一致性由模块级 setdefault 补齐。改「参数键集合」时务必同步这三处（collect/sanitize/PARAM_LABELS）。

## 唯一主目标 — 降级可见（AGENTS.md 7.5）
把 `src/main_window.py` 关键路径里「吞异常」的 `except ...: pass` 补成可见日志（`applog.get_logger()`），避免静默失败。

- 做法：`grep -n "except" src/main_window.py` 定位，逐处判断是否属于「可静默」的 UI 装饰性代码；仅对**取数 / 模拟 / 导出 / 预设存取**等业务关键路径加日志（`warning`/`error`），纯样式/主题的 `pass` 保持不动。
- 验收：关键路径异常可通过 `app.log` 追溯；`pytest -q` 全绿（用例数不减少）；`compileall` 通过；无 `\ufffd`；仅改 `main_window.py`。
- 注意：不要为加日志改变任何计算口径或返回值。

## 次目标（最多 2 个）
- 次 1：补充离屏 GUI 用例，覆盖「目标 IRR 反算弹窗（带年增长）」「预设应用后自动计算」等主路径。
- 次 2：核对 README §12 / FORMULAS 中「电价·运维增长」描述与实现（含 g=0 退化）继续一致；如新增参数键，同步 collect/preset_store/report 三处。

## 待用户授权（不得擅自改）
- 审计报告 P2 其余项（无残值与税/融资、IRR 多解提示、离线正弦曲线、蒙特卡洛负相关经验系数）属**核心口径**，改前必须先问用户。
- 电价估改（`prices.py`/`pricing_data.json`）一律禁止；陕西/西藏待核项不得自行填值。

## 已知风险
- `main_window.py` 约 5600 行，禁止整读；`grep` 定位 + 局部读。
- 新增/删除参数键会牵动 `collect` / `_param_spins` / `_fill_form_from_params` / `preset_store` / `report_generator.PARAM_LABELS` / `validators`，务必成套同步并跑全量测试。

## 禁止事项（硬约束，不得删除）
- 不修改 wss-capopt、scada-platform；不整仓扫描无关目录。
- **main_window.py 约 5600 行，禁止整读；必须 grep 定位 + 局部读**；单文件 > 400 行先局部读。
- 中文源码 UTF-8；禁止 PowerShell 批量替换 / Set-Content 改中文；禁止 `\ufffd`；编码核对用 Python 读字节。
- **禁改核心（需用户授权）**：`calculator.py`、`storage.py`、`prices.py`+`pricing_data.json`、`report_generator.py`、`validators.py`；`solar_model.py`、`load_storage.py`、`montecarlo.py` 亦需授权。
- 不主动 git push、不自动发 Release / 打 tag / 升版本号（默认只本地 commit；v4.2 已发布，改动攒进下一版）。
- 测试不全绿不进入下一功能；失败只输出摘要并自修，最多 3 轮。
- 不引入重依赖；依赖以 `src/requirements*.txt` 为准。
- 只开 1 个主目标。
