# -*- coding: utf-8 -*-
"""test_tax_residual.py —— 残值 + 折旧税盾（核心口径，经用户授权）回归测试。

本轮为财务模型新增三项可选输入（缺省 0 = 旧行为，完全向后兼容）：
  1) tax_rate_pct       所得税率（%，折旧×税率形成税盾抵税）
  2) residual_value_pct 期末残值占投资百分比（计入末年现金流）
  3) depreciable_base_pct 可折旧基数占投资百分比（默认 100）
锁定：
  - 默认 tax=0/残值=0 时，compute_project 输出与旧口径逐值一致；
  - 直线折旧、税后净收益、含残值现金流序列公式正确；
  - 税率升高压低 IRR/NPV；残值提高抬升 IRR/NPV；
  - 目标 IRR 反算在带税/残值时仍自洽（回代 IRR ≈ 目标）。
"""
import pytest

import calculator
import decision
import preset_store
from calculator import (
    depreciation_schedule, taxable_nets, cashflows_with_residual,
    irr_from_cashflows, compute_project, calculate_irr, npv,
    yearly_generation, yearly_net_income,
)


def _p(**over):
    base = dict(name="t", capacity=50, hours=1200, pr=0.80, d1=2.0, d2=0.55,
                price=0.5, opex=2000, investment=100000, years=25)
    base.update(over)
    return base


# ---------------- 1) 向后兼容 ----------------
def test_default_tax_residual_matches_legacy_irr_and_npv():
    p = _p()
    r = compute_project(p)
    # 手工按旧公式复算
    gens = yearly_generation(50, 1200, 0.8, 2, 0.55, 25)
    nets = [g * 0.5 - 2000 for g in gens]
    irr = calculate_irr(100000, nets)
    assert r["irr_pct"] == pytest.approx(irr * 100.0)
    assert r["npv"] == pytest.approx(npv(100000, nets, calculator.DEFAULT_DISCOUNT_RATE))
    assert r["payback"] == pytest.approx(calculator.static_payback(100000, nets))
    # 税后净收益默认应等于税前
    assert r["nets"] == pytest.approx(r["pre_tax_nets"])
    assert r["residual_value"] == 0.0
    assert r["tax_shield"] == 0.0


# ---------------- 2) 折旧/税后净收益公式 ----------------
def test_depreciation_schedule_straight_line():
    sch = depreciation_schedule(100000, 100, 10)
    assert len(sch) == 10
    assert all(x == pytest.approx(10000.0) for x in sch)
    # 可折旧比例 80%：基数 80000
    sch2 = depreciation_schedule(100000, 80, 10)
    assert all(x == pytest.approx(8000.0) for x in sch2)
    # 0 比例返回全 0
    assert depreciation_schedule(100000, 0, 10) == [0.0] * 10


def test_taxable_nets_tax_shield_formula():
    # 净收益 1000，折旧 400，税率 25% -> 税 = (1000-400)*25% = 150 -> 税后 850
    nets = [1000.0, 300.0]
    dep = [400.0, 400.0]
    out = taxable_nets(nets, dep, 25.0)
    assert out[0] == pytest.approx(850.0)
    # 第二年年 300 < 折旧400 -> 应税 0，不交税，税后仍 300
    assert out[1] == pytest.approx(300.0)


def test_taxable_nets_zero_tax_is_identity():
    nets = [1000.0, 500.0]
    assert taxable_nets(nets, [0.0, 0.0], 0.0) == nets


def test_tax_shield_reduces_vs_no_depreciation():
    """同税率下，有折旧（税盾）的税后净收益应 >= 无折旧。"""
    nets = [1000.0]
    no_dep = taxable_nets(nets, [0.0], 25.0)
    with_dep = taxable_nets(nets, [600.0], 25.0)
    assert with_dep[0] > no_dep[0]


# ---------------- 3) 含残值现金流 ----------------
def test_cashflows_with_residual_appends_to_last_year():
    cfs = cashflows_with_residual([100, 100, 100], 200, 50)
    assert cfs == [-200, 100, 100, 150]
    # 无残值时与旧序列一致
    assert cashflows_with_residual([100, 100, 100], 200, 0) == [-200, 100, 100, 100]


def test_irr_from_cashflows_basic():
    assert irr_from_cashflows([-100, 110]) == pytest.approx(0.10, rel=1e-3)
    assert irr_from_cashflows([]) is None


# ---------------- 4) 方向性 ----------------
def test_tax_lowers_irr_and_npv():
    base = compute_project(_p())
    taxed = compute_project(_p(tax_rate_pct=25.0))
    assert taxed["irr_pct"] < base["irr_pct"]
    assert taxed["npv"] < base["npv"]
    assert taxed["tax_shield"] > 0


def test_residual_raises_irr_and_npv():
    base = compute_project(_p())
    res = compute_project(_p(residual_value_pct=10.0))
    assert res["irr_pct"] > base["irr_pct"]
    assert res["npv"] > base["npv"]
    assert res["residual_value"] == pytest.approx(10000.0)


def test_tax_and_residual_exposed_keys_and_consistency():
    r = compute_project(_p(tax_rate_pct=25.0, residual_value_pct=10.0))
    for k in ("cashflows", "pre_tax_nets", "tax_shield", "depreciation",
              "residual_value", "depreciable_base"):
        assert k in r
    # IRR 的 NPV≈0（用含残值的现金流序列）
    assert npv(100000, r["cashflows"][1:], r["irr"]) == pytest.approx(0.0, abs=1e-4)


# ---------------- 5) 目标 IRR 反算自洽（带税/残值） ----------------
def test_reverse_calc_investment_consistent_with_tax_and_residual():
    p = _p(tax_rate_pct=25.0, residual_value_pct=10.0)
    irr = decision.verify_target_irr(p, 8.0, "investment")
    assert irr == pytest.approx(8.0, abs=1e-3)


def test_reverse_calc_price_consistent_with_tax_and_residual():
    p = _p(tax_rate_pct=25.0, residual_value_pct=10.0)
    irr = decision.verify_target_irr(p, 8.0, "price")
    assert irr == pytest.approx(8.0, abs=1e-3)


def test_reverse_calc_closed_form_still_exact_without_tax():
    """无税无残值时仍走闭式解，回代必须精确。"""
    p = _p()
    assert decision.verify_target_irr(p, 8.0, "investment") == pytest.approx(
        8.0, abs=1e-5)
    assert decision.verify_target_irr(p, 8.0, "price") == pytest.approx(
        8.0, abs=1e-5)


def test_residual_raises_max_investment():
    """有残值时，达标允许的最高总投资应更高（期末回收增加价值）。"""
    flat = decision.max_investment_for_target_irr(_p(tax_rate_pct=25.0), 8.0)
    with_res = decision.max_investment_for_target_irr(
        _p(tax_rate_pct=25.0, residual_value_pct=10.0), 8.0)
    assert with_res > flat


# ---------------- 6) 预设 sanitize ----------------
def test_sanitize_tax_residual_defaults():
    p = preset_store.sanitize_params({"capacity": 50, "hours": 1200})
    assert p["tax_rate_pct"] == 0.0
    assert p["residual_value_pct"] == 0.0
    assert p["depreciable_base_pct"] == 100.0


def test_sanitize_tax_residual_passthrough_and_clamp():
    p = preset_store.sanitize_params({
        "tax_rate_pct": 25.0, "residual_value_pct": 10.0,
        "depreciable_base_pct": 80.0})
    assert p["tax_rate_pct"] == pytest.approx(25.0)
    assert p["residual_value_pct"] == pytest.approx(10.0)
    assert p["depreciable_base_pct"] == pytest.approx(80.0)
    # 越界夹取
    p2 = preset_store.sanitize_params({"tax_rate_pct": 99.0,
                                       "residual_value_pct": 200.0})
    assert p2["tax_rate_pct"] == pytest.approx(50.0)
    assert p2["residual_value_pct"] == pytest.approx(100.0)
