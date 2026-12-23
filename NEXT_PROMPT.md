# NEXT_PROMPT — 下一轮唯一目标

> 初始化于自动改进循环启动时（种子文档，由只读审计生成）。
> 规则：每轮结束前复盘摩擦点并重写本文件；删除已完成/过时项；硬约束永远保留；本文件 ≤ 60 行。

## 唯一主目标
**离线年值口径统一（D2）**：修复无联网气象时，光储面板「应用收益」与导出 CSV 与面板摘要口径不一致的问题。

- 现状：`src/main_window.py::LightStoragePanel._apply_income`（约 L5517-5520）与导出 CSV（约 L5584）离线分支用 `load_storage.annualize(单日)×365`（SOC 不跨日结转）；而面板摘要 / 三策略 / 对比用 `annualize_days`（SOC 结转）。
- 后果：离线时「应用收益」折算的等效电价、导出 CSV 与面板「综合年收益」不一致，偏高约 20–25%。

## 验收标准（可量化）
1. 离线分支统一改用 `annualize_days(...)`，或把 `_run` 的年值缓存为 `self._year_result` 供三处复用；三处（摘要 / 应用收益 / 导出 CSV）年值一致。
2. 新增离屏用例：离线时「面板综合年收益」= 「应用收益」折算基准（同一份年值），断言误差 < 1 元 或严格相等（按实现口径定）。
3. `cd src; ..\.venv\Scripts\python.exe -m pytest -q` 全绿，用例数 ≥ 现有基线；`compileall` 通过；无 `\ufffd`。
4. 仅动 `src/main_window.py`（允许清单内），不碰核心计算层。

## 次目标（最多 2 个）
- 次 1：删除 `src/main_window.py:2293` 残留调试 `print("[Open-Meteo] ...")`（改 `applog.get_logger().info`）。
- 次 2：删 README.md:477 末尾游离反引号。

## 已知风险
- `_apply_income` / 导出分支可能有独立的离线/联网判定逻辑，改动需确认三条路径都走到统一年值来源。
- 若统一后数值变化较大，须在输出中说明「改前→改后」及原因，不得为对齐而改断言凑数。

## 禁止事项（硬约束，不得删除）
- 不修改 wss-capopt、scada-platform；不整仓扫描无关目录。
- **main_window.py 约 5600 行，禁止整读；必须 grep 定位 + 局部读**；单文件 > 400 行先局部读。
- 中文源码 UTF-8；禁止 PowerShell 批量替换 / Set-Content 改中文；禁止 `\ufffd`；编码核对用 Python 读字节。
- **禁改核心（需用户授权）**：`calculator.py`、`storage.py`、`prices.py`+`pricing_data.json`、`report_generator.py`、`validators.py`；`solar_model.py`、`load_storage.py`、`montecarlo.py` 亦需授权。
- 不主动 git push、不自动发 Release（默认只本地 commit）。
- 测试不全绿不进入下一功能；失败只输出摘要并自修，最多 3 轮。
- 不引入重依赖；依赖以 `src/requirements*.txt` 为准。
- 只开 1 个主目标。
