# AGENTS.md · pv-calc 项目专属约束

> 通用协作纪律（编辑 / 编码铁律 / 验证 / 缺陷 / Git）见工作区根 `AGENTS.md`，会自动加载，本文件不再重复。
> 本文件只写「本项目专属」内容与和通用规范的差异；两者冲突时，以本文件更具体的条款为准。

本项目为基于 PySide6 的 Windows 桌面《光伏项目收益测算器》，代码位于 `src`。

## 1. 允许改动 / 禁改清单

- ✅ **只改**：`src/main_window.py`、`src/style.qss`、`src/charts.py`、`src/font_setup.py`
- ⛔ **禁改（核心业务逻辑，改动须用户授权并注明「本次经授权改动了 `<文件>`」）**：
  `src/calculator.py`、`src/storage.py`、`src/report_generator.py`、`src/validators.py`
- ⛔ **另需授权**：`src/prices.py` + `src/pricing_data.json`（电价口径，禁止自行估算 / 改价）、`src/solar_model.py`、`src/load_storage.py`、`src/montecarlo.py`
- `style.qss` 只做增量优化，保留现有选择器结构，不许整表重写。
- 中文字体统一走 `font_setup.py`，QSS 里不写死字体名。
- 图表配色从 `style.qss` 提取主色，与界面同色系，主色不超过 3 个。

## 2. 环境与命令

- 项目内 `.venv/`（Python 3.13，已装 `src/requirements.txt` + `src/requirements-dev.txt`）。测试在 `src/`，`pytest.ini` 也在 `src/`，`conftest.py` 已设 offscreen。
- 测试：`cd src; ..\.venv\Scripts\python.exe -m pytest -q`（当前 **455 passed**）
- 打包：`.\.venv\Scripts\python.exe -m PyInstaller --clean --noconfirm pyinstaller.spec`
- 升版本：`.\.venv\Scripts\python.exe bump_version.py <x.y.z>`（同步 `main_window.py` 与 `version_info.txt`）

## 3. 与通用规范的差异（重要，覆盖通用条款）

- **测试运行**：AI **可以**自跑 `pytest -q` 作门禁（通用规范亦允许）；核心口径变更的**最终判定由用户拍板**。
- **长文件**：`src/main_window.py` 约 5600 行，**禁止整读**，必须 grep 定位 + 局部读。
- **电价数据**：`pricing_data.json` 为省级燃煤发电基准价（元/kWh，含税，上网侧）；**陕西 0.3545、西藏**为待核项，**禁止自行估算或改价**。

## 4. 数据口径（详见 README §12 与 `docs/FORMULAS.md`）

- 温度两套口径：主界面「日均最高温×0.4%」近似；光储逐时 NOCT。
- 已知偏乐观：储能无衰减/更换成本；LCOE 未含逆变器更换/保险/清洗；税前、全自有资金。
- 定位钉死「售前快速估算」，不替代 PVsyst/SAM（README 顶部 / 报告页眉 / 关于窗三处声明，勿删）。
