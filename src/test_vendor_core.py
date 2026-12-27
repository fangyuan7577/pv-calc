"""powerpath-core vendor 副本的守护测试（pv-calc 接入用）。

背景：pv-calc 通过 `src/powerpath_core/` vendor 一份 powerpath-core 0.2.0，
`calculator.npv/static_payback/dynamic_payback/lcoe/cumulative_cashflow` 委托其内核。
本文件守护：
  1. vendor 副本存在、可导入、版本 0.2.0、纯原语冒烟通过；
  2. calculator 的公开函数委托 vendor 后结果一致（含哨兵映射 None/inf）；
  3. vendor 副本与 `VENDORED.sha256` 清单逐字节一致（防漂移）。

注：pv-calc 的 vendor 采用顶层包名 `powerpath_core`（PyInstaller exe 自包含，唯一来源），
与外部 editable core 同名，故本仓不做「外部 vs vendor」对比——那项由 wss-capopt 的
独立命名空间 vendor 承担；vendor 副本逐字节一致性由 `VENDORED.sha256` + 本测试守护。
"""
import hashlib
from pathlib import Path

import numpy as np
import pytest

VENDOR_DIR = Path(__file__).resolve().parent / "powerpath_core"
MANIFEST = VENDOR_DIR / "VENDORED.sha256"


def test_vendor_bytes_identical_to_manifest():
    """vendor 的 4 个文件与 VENDORED.sha256 清单逐字节一致。"""
    assert MANIFEST.exists(), "缺少 VENDORED.sha256（由 powerpath-core scripts/sync_vendor.py 生成）"
    expected = {}
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        if line.strip():
            h, name = line.split()
            expected[name] = h

    assert set(expected) == {"finance.py", "units.py", "__init__.py", "LICENSE"}
    for name, want in expected.items():
        # 与 sync_vendor.py 的 sha256 口径一致：CRLF 归一化为 LF 再算 hash
        got = hashlib.sha256(
            (VENDOR_DIR / name).read_bytes().replace(b"\r\n", b"\n")
        ).hexdigest()
        assert got == want, f"{name} 与清单不一致（vendor 被改动？请从 powerpath-core 重新同步）"


def test_vendor_copy_is_importable():
    import powerpath_core as v

    assert v.__version__ == "0.2.0"
    # 纯原语冒烟（与 core 测试一致的固定算例）
    assert v.npv([-100.0, 60.0, 60.0], 0.1) == pytest.approx(4.132231404958667)
    assert v.payback([-100.0, 60.0, 60.0]) == pytest.approx(1.6666666, rel=1e-5)
    assert v.lcoe(100.0, [5.0], [10.0], 0.07) > 0


def test_calculator_adapter_delegates_to_core():
    """calculator 的公开函数委托 vendor 后，结果与直接调用 vendor 一致。"""
    import calculator as c
    import powerpath_core as v

    nets = [22000.0, 21500.0, 21000.0]
    inv = 100000.0

    # 数值一致
    assert c.npv(inv, nets, 0.06) == pytest.approx(
        v.npv([-inv] + nets, 0.06), rel=1e-12)
    assert c.lcoe(inv, 300.0, [48000.0, 47000.0, 46000.0], 0.06) == pytest.approx(
        v.lcoe(inv, [300.0, 300.0, 300.0], [48000.0, 47000.0, 46000.0], 0.06), rel=1e-12)
    assert c.cumulative_cashflow(inv, nets) == pytest.approx(
        list(v.cumulative_cashflow([-inv] + nets))[1:], rel=1e-12)

    # 未回本：adapter 映射为 None，vendor 返回 inf（哨兵等价）
    assert c.static_payback(inv, nets) is None
    assert v.payback([-inv] + nets) == float("inf")
    assert c.dynamic_payback(inv, nets, 0.06) is None
    assert v.discounted_payback([-inv] + nets, 0.06) == float("inf")


def test_adapter_sentinel_and_invalid_rate():
    """哨兵与非法 rate 映射：None/inf/ValueError 语义与原实现一致。"""
    import calculator as c

    # rate<=-1 → None（core 会抛 ValueError，适配层兜住）
    assert c.npv(100000.0, [22000.0], -1.0) is None
    assert c.dynamic_payback(100000.0, [22000.0], -1.0) is None
    assert c.lcoe(100000.0, 300.0, [48000.0], -1.0) is None
    # investment<=0 → None
    assert c.static_payback(0.0, [22000.0]) is None
    assert c.dynamic_payback(0.0, [22000.0], 0.06) is None
    assert c.lcoe(-1.0, 300.0, [48000.0], 0.06) is None
    # 零发电量 → LCOE None
    assert c.lcoe(100000.0, 300.0, [0.0, 0.0], 0.06) is None
