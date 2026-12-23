# NEXT_PROMPT — 下一轮唯一目标

> 规则：每轮结束前复盘摩擦点并重写本文件；删除已完成/过时项；硬约束永远保留；本文件 ≤ 60 行。

## 本轮（刚完成）复盘
- 主目标 D2「离线年值口径统一」已完成：`run()` 缓存 `_year_result`，摘要 / 应用收益 / 导出 CSV 复用同一份年值；新增离屏回归 `test_gui_storage.py::test_light_storage_offline_year_value_consistent`。用例 396 → 397 全绿。
- 次目标：`main_window.py` 联网取数日志由 `print` 改为 `applog`；README:477 游离反引号已删。
- 摩擦点：光储离线两口径差异只在「小电池相对日循环」时显著（大电池趋于日固定点两者相等），写回归用例要挑对参数并放宽 `price` 上限才体现。

## 唯一主目标 — 降级可见（AGENTS.md 7.5）
把 `src/main_window.py` 关键路径里「吞异常」的 `except ...: pass` 补成可见日志（`applog.get_logger()`），避免静默失败。

- 做法：`grep -n "except" src/main_window.py` 定位，逐处判断是否属于「可静默」的 UI 装饰性代码；仅对**取数 / 模拟 / 导出 / 预设存取**等业务关键路径加日志（`warning`/`error` 级别），纯样式/主题的 `pass` 保持不动。
- 验收：关键路径异常可通过 `app.log` 追溯；`pytest -q` 全绿（用例数不减少）；`compileall` 通过；无 `\ufffd`；仅改 `main_window.py`。
- 注意：不要为了加日志改变任何计算口径或返回值；日志文案不得含大段中文以外的拼接风险。

## 次目标（最多 2 个）
- 次 1：补充若干离屏 GUI 用例（`test_gui_*.py`），覆盖「目标 IRR 反算弹窗」「预设应用后自动计算」等主路径。
- 次 2：检查 `README.md` / `docs/FORMULAS.md` 中与「离线口径 / 联网口径」描述是否与当前实现（连续 365 天 SOC 结转、季节逐时）措辞一致，必要时订正。

## 待用户授权（不得擅自改）
- 审计报告 P2 项（财务简化：无残值/税/融资、单一年份电价、IRR 多解、离线正弦曲线、蒙特卡洛负相关系数）属**核心口径**，改前必须先问用户。
- 电价估改（`prices.py`/`pricing_data.json`）一律禁止；陕西/西藏待核项不得自行填值。

## 已知风险
- `main_window.py` 约 5600 行，禁止整读；`grep` 定位 + 局部读。
- 别把「纯样式 try/except pass」也加日志刷屏；只加业务关键路径。

## 禁止事项（硬约束，不得删除）
- 不修改 wss-capopt、scada-platform；不整仓扫描无关目录。
- **main_window.py 约 5600 行，禁止整读；必须 grep 定位 + 局部读**；单文件 > 400 行先局部读。
- 中文源码 UTF-8；禁止 PowerShell 批量替换 / Set-Content 改中文；禁止 `\ufffd`；编码核对用 Python 读字节。
- **禁改核心（需用户授权）**：`calculator.py`、`storage.py`、`prices.py`+`pricing_data.json`、`report_generator.py`、`validators.py`；`solar_model.py`、`load_storage.py`、`montecarlo.py` 亦需授权。
- 不主动 git push、不自动发 Release / 打 tag / 升版本号（默认只本地 commit；v4.2 已发布，改动攒进下一版）。
- 测试不全绿不进入下一功能；失败只输出摘要并自修，最多 3 轮。
- 不引入重依赖；依赖以 `src/requirements*.txt` 为准。
- 只开 1 个主目标。
