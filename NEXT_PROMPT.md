# NEXT_PROMPT — 下一轮唯一目标

> 规则：每轮结束前复盘摩擦点并重写本文件；删除已完成/过时项；硬约束永远保留；本文件 ≤ 60 行。

## 本轮（已完成，2026-12-27 连续三轮，均非核心口径）
- **第五轮 降级可见**：`main_window.py` 关键业务路径静默 `except: pass` → `applog.get_logger().warning(..., exc_info=True)`；不改口径/回退/返回值。新增 `test_degradation_visible.py`（4 例）。
- **第六轮 GUI 主路径补测**：新增 `test_gui_main_paths.py`（4 例）覆盖 应用预设 / 套用地区 / 未选省份 / 目标反算对话框。仅补测试，不改源码。
- **第七轮 charts 补测**：新增 `test_charts_extra.py`（9 例）覆盖 Y 轴自适应 / 双方案对比 / 雷达图 / 敏感度 / 占位图。仅补测试，不改源码。
- 用例 435 → 452 全绿；compileall 通过；无编码损坏。三轮均本地 commit，未 push、未升版。
- 摩擦点：并发 pytest（他仓 wss-capopt）会经 BLAS 线程超订把本仓全套拖到 12 分钟 → 建议跑全套时设 `OMP_NUM_THREADS=1` 等单线程环境变量。

## 唯一主目标 — 文档与口径一致性（AGENTS.md 7.3 / 改进方向优先级 1）
核对 `README.md`、`docs/FORMULAS.md`、交接说明与当前代码是否对齐，重点：
- 确认 README/ FORMULAS 已覆盖 电价/运维年增长、所得税(折旧税盾)+残值、IRR 多解诊断 三项口径（与 `calculator.compute_project` 输出字段一致）。
- 修正过时描述、游离反引号、口径提示缺失；补必要的 FAQ / 已知局限表述。
- 验收：仅改文档（`.md`）；无明显与代码矛盾处；不引入新口径；`git diff` 仅文档；不删「定位钉死前期估算」三处免责声明。

## 次目标（最多 2 个）
- 次 1：多期电价曲线 / 逐年价表（当前单一基值 + 年增长率）——若做须作为核心口径先**问用户授权**。
- 次 2：GUI 离屏用例再补（批量 CSV 导入主路径、报告导出口径行一致性）。

## 待用户授权（不得擅自改）
- 核心口径文件：`calculator.py`、`storage.py`、`prices.py`+`pricing_data.json`、`report_generator.py`、`validators.py`；`solar_model.py`、`load_storage.py`、`montecarlo.py` 亦需授权。
- 电价估改一律禁止；陕西/西藏待核项不得自行填值。
- 已登记待授权缺陷（未经授权不得改）：`main_window.py` 离线时 `_apply_income`/导出 CSV 用 `annualize`×365 而面板用 `annualize_days`（SOC 结转）→ 等效电价偏高约 20–25%（注：D2 轮已就缓存年值统一，需复核是否仍存在）。

## 已知风险
- `main_window.py` 约 5740 行，禁止整读；`grep` 定位 + 局部读。
- 新增/删除参数键务必成套同步：collect / _param_spins / _fill_form_from_params / preset_store.sanitize_params+PRESET_KEYS / report_generator.PARAM_LABELS+_normalize_params / validators。

## 禁止事项（硬约束，不得删除）
- 不修改 wss-capopt、scada-platform；不整仓扫描无关目录。
- **main_window.py 禁止整读；必须 grep 定位 + 局部读**；单文件 > 400 行先局部读。
- 中文源码 UTF-8；禁止 PowerShell 批量替换 / Set-Content 改中文；禁止 `\ufffd`；编码核对用 Python 读字节。
- **禁改核心（需用户授权）**：见上「待用户授权」。
- 不主动 git push、不自动发 Release / 打 tag / 升版本号（默认只本地 commit；v4.2 已发布，改动攒进下一版）。
- 测试不全绿不进入下一功能；失败只输出摘要并自修，最多 3 轮。
- 不引入重依赖；依赖以 `src/requirements*.txt` 为准。
- 只开 1 个主目标。
