# -*- coding: utf-8 -*-
"""test_irr_diagnostics.py —— IRR 多解 / 无解显式提示（审计 P2-9）回归测试。

目标：
  1) 正常（单次变号）项目：diagnostics 给出唯一解、note 为空，且主口径 IRR 数值不变；
  2) 多次变号（-100, 230, -132）能识别「多解」并给出 >=2 个候选根；
  3) 全负现金流识别「无实解」；
  4) compute_project 新增 irr_note / irr_roots_pct / irr_multi 字段，
     且默认项目 irr_pct 与既有口径逐值一致（诊断不改变主计算）。
"""
import pytest

import calculator
from calculator import (
    irr_diagnostics, irr_from_cashflows, compute_project, calculate_irr,
    yearly_generation, yearly_net_income,
)


def _p(**over):
    base = dict(name="t", capacity=50, hours=1200, pr=0.80, d1=2.0, d2=0.55,
                price=0.5, opex=2000, investment=100000, years=25)
    base.update(over)
    return base


# ---------------- 1) 正常单解 ----------------
def test_normal_cashflow_single_root_no_note():
    d = irr_diagnostics([-100, 110])
    assert d["n_roots"] == 1
    assert d["roots_pct"][0] == pytest.approx(10.0, abs=1e-4)
    assert d["note"] == ""
    assert d["sign_changes"] == 1


# ---------------- 2) 多解 ----------------
def test_multiple_roots_detected():
    # 经典双解：-100, 230, -132 -> IRR 10% 与 20%
    d = irr_diagnostics([-100.0, 230.0, -132.0])
    assert d["n_roots"] >= 2
    roots = d["roots_pct"]
    assert any(abs(r - 10.0) < 1e-2 for r in roots)
    assert any(abs(r - 20.0) < 1e-2 for r in roots)
    assert "多解" in d["note"]
    assert d["sign_changes"] == 2


# ---------------- 3) 无解 ----------------
def test_no_real_solution_all_negative():
    d = irr_diagnostics([-100.0, -50.0, -30.0])
    assert d["n_roots"] == 0
    assert d["note"] != ""
    assert "无实解" in d["note"]


# ---------------- 4) 主口径不被改变（回归锁定） ----------------
def test_compute_project_irr_unchanged_and_fields_present():
    p = _p()
    r = compute_project(p)
    # 手算旧口径 IRR，应逐值一致
    gens = yearly_generation(50, 1200, 0.8, 2, 0.55, 25)
    nets = yearly_net_income(gens, 0.5, 2000)
    assert r["irr_pct"] == pytest.approx(calculate_irr(100000, nets) * 100.0)
    # 新增诊断字段
    for k in ("irr_note", "irr_roots_pct", "irr_multi", "sign_changes"):
        assert k in r
    # 正常项目：单解、无提示
    assert r["irr_note"] == ""
    assert r["irr_multi"] is False


def test_compute_project_with_tax_residual_irr_single_and_consistent():
    """带税/残值的常规项目仍是单解、note 为空，且 NPV@IRR≈0。"""
    p = _p(tax_rate_pct=25.0, residual_value_pct=10.0)
    r = compute_project(p)
    assert r["irr_note"] == ""
    cfs_no_inv = r["cashflows"][1:]
    assert calculator.npv(100000, cfs_no_inv, r["irr"]) == pytest.approx(0.0, abs=1e-4)


def test_default_cashflow_single_sign_change_after_year1():
    """常规光伏现金流：第0年负、之后全正 => 符号变化 1 次、单解。"""
    p = _p()
    r = compute_project(p)
    assert r["sign_changes"] == 1
    assert len(r["irr_roots_pct"]) == 1


# ---------------- 5) 空/异常输入兜底 ----------------
def test_diagnostics_empty_and_single():
    d = irr_diagnostics([])
    assert d["n_roots"] == 0
    d2 = irr_diagnostics([-100.0])
    # 只有投资、无回报：NPV 恒为负，无正根
    assert d2["n_roots"] == 0
