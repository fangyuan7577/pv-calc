# -*- coding: utf-8 -*-
"""test_growth.py —— 电价 / 运维年增长（escalation）口径的回归测试。

本轮（经用户授权）为核心财务模型新增「电价、运维年增长率」两项可选输入：
  1) 默认 0 = 多年不变，必须与旧口径逐值一致（向后兼容，不改变既有默认结果）；
  2) 逐年净收益按 (1+g)^(n-1) 增长；电价正增长抬 IRR/NPV，运维正增长压 IRR；
  3) LCOE 随运维增长而上升；
  4) 目标 IRR 反算在带增长时仍自洽（反算结果代回，IRR ≈ 目标值）；
  5) 预设 sanitize 缺省 0 且能透传。
"""
import pytest

import calculator
import decision
import preset_store


def _p(**over):
    base = dict(name="t", capacity=50, hours=1200, pr=0.80, d1=2.0, d2=0.55,
                price=0.5, opex=2000, investment=100000, years=25)
    base.update(over)
    return base


def _p100(**over):
    base = dict(name="t", capacity=100.0, hours=1100.0, pr=0.82, d1=2.0,
                d2=0.55, price=0.60, investment=350_000.0, opex=4_000.0,
                years=25)
    base.update(over)
    return base


# ---------------- 1) 向后兼容：默认 0 与旧口径一致 ----------------
def test_yearly_net_income_default_equals_legacy():
    gens = [48000.0, 47040.0, 46099.2]
    legacy = [g * 0.5 - 2000 for g in gens]
    assert calculator.yearly_net_income(gens, 0.5, 2000) == pytest.approx(legacy)
    # 显式传 0 亦一致
    assert calculator.yearly_net_income(
        gens, 0.5, 2000, price_growth_pct=0, opex_growth_pct=0
    ) == pytest.approx(legacy)


def test_compute_project_default_matches_no_growth_keys():
    base = calculator.compute_project(_p())
    zero = calculator.compute_project(_p(price_growth_pct=0.0, opex_growth_pct=0.0))
    assert base["first_net"] == pytest.approx(zero["first_net"])
    assert base["irr_pct"] == pytest.approx(zero["irr_pct"])
    assert base["npv"] == pytest.approx(zero["npv"])
    assert base["lcoe"] == pytest.approx(zero["lcoe"])


# ---------------- 2) 逐年公式正确 ----------------
def test_yearly_net_income_price_growth_formula():
    gens = [1000.0, 1000.0, 1000.0]
    nets = calculator.yearly_net_income(
        gens, 1.0, 0.0, price_growth_pct=10.0, opex_growth_pct=0.0)
    assert nets == pytest.approx([1000.0, 1100.0, 1210.0])   # 1.1^(n-1)


def test_yearly_net_income_opex_growth_formula():
    gens = [1000.0, 1000.0, 1000.0]
    # 收入恒 1000，运维 100→110→121
    nets = calculator.yearly_net_income(
        gens, 1.0, 100.0, price_growth_pct=0.0, opex_growth_pct=10.0)
    assert nets == pytest.approx([900.0, 890.0, 879.0])


# ---------------- 3) 方向性：电价涨抬 IRR、运维涨压 IRR ----------------
def test_price_growth_raises_irr_and_npv():
    base = calculator.compute_project(_p(price_growth_pct=0.0))
    grown = calculator.compute_project(_p(price_growth_pct=3.0))
    assert grown["irr_pct"] > base["irr_pct"]
    assert grown["npv"] > base["npv"]
    assert grown["total_net"] > base["total_net"]


def test_opex_growth_lowers_irr_and_raises_lcoe():
    base = calculator.compute_project(_p(opex_growth_pct=0.0))
    grown = calculator.compute_project(_p(opex_growth_pct=4.0))
    assert grown["irr_pct"] < base["irr_pct"]
    assert grown["npv"] < base["npv"]
    # LCOE 随运维增长而上升
    assert grown["lcoe"] > base["lcoe"]


# ---------------- 4) 敏感度透传增长 ----------------
def test_sensitivity_irr_respects_price_growth():
    kwargs = dict(capacity_kw=50, eq_hours=1200, pr=0.80, d1=2.0, d2=0.55,
                  years=25, base_price=0.5, opex=2000, investment=100000)
    flat = calculator.sensitivity_irr(**kwargs)
    grown = calculator.sensitivity_irr(**kwargs, price_growth_pct=3.0)
    # 同电价档位下，电价增长使各点 IRR 不降（取两端均为有效的点比较）
    pairs = [(a, b) for a, b in zip(flat, grown)
             if a is not None and b is not None]
    assert pairs
    assert all(b >= a - 1e-9 for a, b in pairs)


# ---------------- 5) 目标 IRR 反算在带增长时自洽 ----------------
def test_reverse_calc_investment_consistent_with_growth():
    p = _p100(price_growth_pct=2.5, opex_growth_pct=3.0)
    target = 8.0
    irr = decision.verify_target_irr(p, target, "investment")
    assert irr == pytest.approx(target, abs=1e-4)


def test_reverse_calc_price_consistent_with_growth():
    p = _p100(price_growth_pct=2.5, opex_growth_pct=3.0)
    target = 9.0
    irr = decision.verify_target_irr(p, target, "price")
    assert irr == pytest.approx(target, abs=1e-4)


def test_reverse_calc_growth_changes_limits():
    """电价正增长时，达标的「最高总投资」应更高（PV 更大）。"""
    flat = decision.max_investment_for_target_irr(_p100(), 8.0)
    grown = decision.max_investment_for_target_irr(
        _p100(price_growth_pct=3.0), 8.0)
    assert grown > flat


# ---------------- 6) 预设 sanitize ----------------
def test_sanitize_growth_defaults_to_zero():
    p = preset_store.sanitize_params({"capacity": 50, "hours": 1200})
    assert p["price_growth_pct"] == 0.0
    assert p["opex_growth_pct"] == 0.0


def test_sanitize_growth_passthrough_and_clamp():
    p = preset_store.sanitize_params({"price_growth_pct": 2.5,
                                      "opex_growth_pct": 99.0})
    assert p["price_growth_pct"] == pytest.approx(2.5)
    assert p["opex_growth_pct"] == pytest.approx(20.0)   # 夹到上限
