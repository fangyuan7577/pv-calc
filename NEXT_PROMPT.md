# NEXT_PROMPT — 下一轮唯一目标

> 规则：每轮结束前复盘摩擦点并重写本文件；删除已完成/过时项；硬约束永远保留；本文件 ≤ 60 行。

## 本轮（刚完成）复盘
- 已完成**IRR 多解 / 无解显式提示**（核心口径，经授权）：`calculator.irr_diagnostics()`（x=1/(1+r) 多项式求根 + NPV 残差校验 + 符号变化），`compute_project` 输出 `irr_note`/`irr_roots_pct`/`irr_multi`/`sign_changes`，**不改主口径 irr/irr_pct**；main_window 结果区/IRR 徽标 tooltip、report CSV 给出提示。新增 `test_irr_diagnostics.py`。用例 427 → 435 全绿。
- 摩擦点：`np.roots` 对高次多项式数值根可能带虚部/噪声 → 已用「虚部阈值 + x>0 + r>−1 + NPV 残差校验 + 相邻去重」过滤；常规单解项目诊断走 1 次 `npf.irr` + 1 次 `np.roots`，性能可接受（2000 次蒙特卡洛各多一次求根，实测全量测试仍 ~3.5 分钟）。

## 唯一主目标 — 降级可见（AGENTS.md 7.5）
把 `src/main_window.py` 关键路径里「吞异常」的 `except ...: pass` 补成可见日志（`applog.get_logger()`），避免静默失败。

- 做法：`grep -n "except" src/main_window.py` 定位，逐处判断是否属于「可静默」的 UI 装饰性代码；仅对**取数 / 模拟 / 导出 / 预设存取**等业务关键路径加 `warning`/`error` 日志，纯样式/主题的 `pass` 保持不动。
- 验收：关键路径异常可通过 `app.log` 追溯；`pytest -q` 全绿（用例数不减少）；`compileall` 通过；无 `\ufffd`；仅改 `main_window.py`。
- 注意：不要为加日志改变任何计算口径或返回值。

## 次目标（最多 2 个）
- 次 1：多期电价曲线 / 逐年价表（当前单一基值 + 年增长率）——若做需作为核心口径先确认。
- 次 2：GUI 离屏用例覆盖「目标反算弹窗（带税/残值）」「预设应用后自动计算」。

## 待用户授权（不得擅自改）
- 融资杠杆 / 增值税 / 加速折旧等更复杂税务口径属核心口径，改前先问用户。
- 电价估改（`prices.py`/`pricing_data.json`）一律禁止；陕西/西藏待核项不得自行填值。

## 已知风险
- `main_window.py` 约 5700 行，禁止整读；`grep` 定位 + 局部读。
- 新增/删除参数键务必成套同步：collect / _param_spins / _fill_form_from_params /
  preset_store.sanitize_params+PRESET_KEYS / report_generator.PARAM_LABELS+_normalize_params / validators。
- `irr_diagnostics` 依赖 `np.roots`，改主计算后要复核「默认项目 irr_pct 逐值不变」的回归用例。

## 禁止事项（硬约束，不得删除）
- 不修改 wss-capopt、scada-platform；不整仓扫描无关目录。
- **main_window.py 禁止整读；必须 grep 定位 + 局部读**；单文件 > 400 行先局部读。
- 中文源码 UTF-8；禁止 PowerShell 批量替换 / Set-Content 改中文；禁止 `\ufffd`；编码核对用 Python 读字节。
- **禁改核心（需用户授权）**：`calculator.py`、`storage.py`、`prices.py`+`pricing_data.json`、`report_generator.py`、`validators.py`；`solar_model.py`、`load_storage.py`、`montecarlo.py` 亦需授权。
- 不主动 git push、不自动发 Release / 打 tag / 升版本号（默认只本地 commit；v4.2 已发布，改动攒进下一版）。
- 测试不全绿不进入下一功能；失败只输出摘要并自修，最多 3 轮。
- 不引入重依赖；依赖以 `src/requirements*.txt` 为准。
- 只开 1 个主目标。
