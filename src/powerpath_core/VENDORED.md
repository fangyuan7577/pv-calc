# vendored powerpath-core 0.2.0

来源：`<工作区>/powerpath-core/src/powerpath_core`（MIT, fangyuan7577）。
随 pv-calc 打包（PyInstaller exe 必须自包含，vendor 是**唯一**来源，不做外部 editable 回退）。

- 同步：把上游 `finance.py` / `units.py` / `__init__.py` / `LICENSE` 原样复制过来，**逐字节一致**。
- 守护：`tests/test_vendor_core.py` 校验 vendor 副本与上游 fixed 算例逐值等价。
- 唯一源 = `powerpath-core` v0.2.0（tag 所指提交）；**禁止在本仓单独改 vendor**。
