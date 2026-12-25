# 计算公式 ↔ 源码 ↔ 测试 追溯对照表

> 目的：把 README「计算公式与模型假设」里的每条公式，对应到**实现它的源码函数**与**覆盖它的测试用例**，
> 便于审计、交接与回归定位。若改动某公式，请同步更新本表与对应测试。
>
> 定位：**售前快速估算工具**，税前·全自有资金·不含融资/税/残值；详细假设见 README §12。

---

## 一、财务模型（`src/calculator.py`）

| 编号 | 公式 | 源码实现 | 覆盖测试 |
|---|---|---|---|
| F1 | 首年发电量 `E₁ = C×H×PR` | `first_year_generation()` | `test_calculator.py::test_first_year_generation`、`test_capacity_lower_bound`、`test_capacity_upper_bound`、`test_invalid_inputs_raise` |
| F2 | 逐年发电量与衰减 `Eₙ = E₁×(1−d1)×(1−d2)^(n−2)` | `yearly_generation()` | `test_calculator.py::test_year1_no_decay`、`test_year2_decay`、`test_year3_decay`、`test_zero_decay_constant` |
| F3 | 温度折损（日均最高温近似，>25℃ 每度 0.4%，下限 0.5） | `yearly_generation(peak_temp_c=)`、`temperature_loss_factor()` | `test_calculator.py::test_temperature_loss_factor_*`、`test_yearly_generation_with_temp` |
| F4 | 逐年净收益 `netₙ = Eₙ×p×(1+g_p)^(n-1) − O×(1+g_o)^(n-1)`（默认 g_p=g_o=0 即 `Eₙ×p − O`） | `yearly_net_income(price_growth_pct=, opex_growth_pct=)` | `test_growth.py::test_yearly_net_income_default_equals_legacy`、`test_yearly_net_income_price_growth_formula`、`test_yearly_net_income_opex_growth_formula`；`test_calculator.py::test_compute_project_basic_fields` |
| F5 | 累计现金流 `cumₙ = −I + Σ net` | `cumulative_cashflow()` | `test_calculator.py::test_cumulative_cashflow_start_negative` |
| F6 | 静态回收期（线性插值） | `static_payback()` | `test_calculator.py::test_payback_interpolation`、`test_negative_income_payback_none` |
| F7 | IRR（NPV=0） | `calculate_irr()`（numpy_financial） | `test_calculator.py::test_irr_known_value`、`test_irr_zero_investment` |
| F7b | IRR 多解 / 无解诊断（x=1/(1+r) 多项式求根 + 符号变化 + NPV 残差校验；不改主口径数值） | `irr_diagnostics()`；`compute_project()` 输出 `irr_note`/`irr_roots_pct`/`irr_multi`/`sign_changes` | `test_irr_diagnostics.py::test_normal_cashflow_single_root_no_note`、`test_multiple_roots_detected`、`test_no_real_solution_all_negative`、`test_compute_project_irr_unchanged_and_fields_present`；`test_gui_smoke.py::test_normal_project_has_no_irr_multisol_note` |
| F8 | NPV `= −I + Σ net/(1+r)ⁿ` | `npv()` | `test_calculator.py::test_npv_zero_at_irr`、`test_npv_positive_when_return_exceeds_discount`、`test_npv_negative_when_investment_huge` |
| F9 | 动态回收期（折现，线性插值） | `dynamic_payback()` | `test_calculator.py::test_dynamic_payback_later_than_static` |
| F10 | LCOE `= (I + Σ O×(1+g_o)^(n-1)/(1+r)ⁿ)/(Σ Eₙ/(1+r)ⁿ)`（默认 g_o=0） | `lcoe(opex_growth_pct=)` | `test_calculator.py::test_lcoe_between_zero_and_price_and_decreasing_with_generation`；`test_growth.py::test_opex_growth_lowers_irr_and_raises_lcoe` |
| F10b | 电价/运维年增长（可选，默认 0=多年不变；净收益与 LCOE 同步） | `compute_project()`（读 `p["price_growth_pct"]`/`p["opex_growth_pct"]`） | `test_growth.py::test_compute_project_default_matches_no_growth_keys`、`test_price_growth_raises_irr_and_npv`、`test_opex_growth_lowers_irr_and_raises_lcoe`；`test_gui_smoke.py::test_growth_controls_wired_into_collect_and_result` |
| F4b | 折旧税盾 `税 = max(0, netₙ − 折旧ₙ)×税率`，税后 `= netₙ − 税`（默认税率 0=不计税） | `depreciation_schedule()`（直线）、`taxable_nets()` | `test_tax_residual.py::test_depreciation_schedule_straight_line`、`test_taxable_nets_tax_shield_formula`、`test_taxable_nets_zero_tax_is_identity`、`test_tax_shield_reduces_vs_no_depreciation` |
| F4c | 期末残值（默认 0）：残值 `= 投资×残值%`，计入末年现金流 `[-I, net..., net_N+残值]` | `cashflows_with_residual()`、`irr_from_cashflows()` | `test_tax_residual.py::test_cashflows_with_residual_appends_to_last_year`、`test_irr_from_cashflows_basic` |
| F4d | 税+残值综合口径（默认全 0 = 旧行为逐值一致） | `compute_project()`（读 `tax_rate_pct`/`residual_value_pct`/`depreciable_base_pct`） | `test_tax_residual.py::test_default_tax_residual_matches_legacy_irr_and_npv`、`test_tax_lowers_irr_and_npv`、`test_residual_raises_irr_and_npv`、`test_gui_smoke.py::test_tax_residual_controls_wired_into_collect_and_result` |
| F11 | 统一入口（聚合 F1–F10） | `compute_project()` | `test_calculator.py::test_compute_project_basic_fields`、`test_compute_project_irr_and_payback_consistent`、`test_compute_project_exposes_new_metrics_and_rate`、`test_model_fixes.py::test_compute_project_reads_peak_temp_from_params` |
| F12 | 目标 IRR 反算 `I_max`、`p_min`（含电价/运维增长；带税/残值时用二分求 `compute_project` 真实 IRR） | `decision.py::max_investment_for_target_irr`、`min_price_for_target_irr`、`verify_target_irr` | `test_decision.py`（反算自洽、NPV≤0 边界）；`test_growth.py::test_reverse_calc_*_consistent_with_growth`；`test_tax_residual.py::test_reverse_calc_*_consistent_with_tax_and_residual` |
| F13 | 电价敏感度（±20%，透传年增长） | `sensitivity_irr()` | `test_calculator.py::test_sensitivity_irr_monotonic_and_length`；`test_growth.py::test_sensitivity_irr_respects_price_growth` |
| F14 | 环保效益（CO₂ / 植树） | `environmental_benefit()` | `test_calculator.py` 相关；`test_decision.py`（绿证） |

## 二、光伏物理（`src/solar_model.py`）

| 编号 | 公式 | 源码实现 | 覆盖测试 |
|---|---|---|---|
| S1 | 组件温度 NOCT/Ross `T_cell = T_amb + (NOCT−20)/800×G`（含风冷修正） | `cell_temperature()` | `test_solar_model.py::test_cell_temp_*` |
| S2 | 温度折损系数 `clamp(1+coeff/100×(T−25),0,1)` | `temperature_derate()` | `test_solar_model.py::test_derate_*` |
| S3 | 逐时直流出力 `理想×温度×(1−灰尘)` | `hourly_pv_dc()` | `test_solar_model.py::test_hourly_pv_dc_*`；`test_model_fixes.py::test_temp_loss_independent_of_soiling` |
| S4 | 逆变器容配比 `DC/AC` | `dc_ac_ratio()` | `test_solar_model.py::test_dc_ac_ratio_basic`、`test_dc_ac_ratio_invalid_or_zero_inverter` |
| S5 | 逐时削峰（限发） | `inverter_clipping()` | `test_solar_model.py::test_clipping_*` |
| S6 | 系统损失瀑布（依次连乘） | `loss_waterfall()` | `test_solar_model.py::test_waterfall_*`；`test_model_fixes.py::test_loss_waterfall_*` |

## 三、光储能量流与经济性（`src/load_storage.py`）

| 编号 | 公式 | 源码实现 | 覆盖测试 |
|---|---|---|---|
| L1 | 24h 能量流（自用/上网/充电/放电/SOC） | `simulate_day()` | `test_load_storage.py::test_day_*`、`test_soc_*`、`test_tou_*`、`test_surplus_*` |
| L2 | 离线年化（SOC 跨日结转 ×365） | `annualize_days()` | `test_model_fixes.py::test_annualize_days_*` |
| L3 | 季节年化（逐月典型日加权，SOC 结转，施加 PR） | `simulate_months()` | `test_load_storage.py::test_simulate_months_*`；`test_model_fixes.py::test_simulate_months_pr_scales_linearly`、`test_clipping_ratio_uses_preclip_denominator` |
| L4 | 储能经济性（循环/寿命/静态回本） | `battery_economics()` | `test_load_storage.py::test_battery_economics_*` |
| L5 | 纯光伏 vs 加储能对比（等效电价 → IRR） | `_compare_payload()` / `compare_pv_vs_storage()` | `test_load_storage.py::test_compare_pv_vs_storage_*`；`test_load_storage.py::test_compare_strategies_*` |

## 四、风险与决策（`src/montecarlo.py`、`src/decision.py`）

| 编号 | 公式 | 源码实现 | 覆盖测试 |
|---|---|---|---|
| M1 | 单因素抽样（三角/均匀，基准×(1±幅度)） | `_sample()` | `test_montecarlo.py`（`_sample` 相关） |
| M2 | 分位数 P10/P50/P90 | `_percentile()` | `test_montecarlo.py`（分位相关） |
| M3 | 达标/亏损概率、均值 | `run_simulation()` | `test_montecarlo.py::test_run_simulation_*` |
| M4 | 单因素敏感度扫描（非全局） | `sensitivity_ranking()` | `test_montecarlo.py::test_sensitivity_*` |

## 五、UI 层纯逻辑（`src/main_window.py`，可离屏测试）

| 编号 | 逻辑 | 源码实现 | 覆盖测试 |
|---|---|---|---|
| U1 | 负荷曲线解析（24 点 / 96 点聚合 / 模板回落） | `LightStoragePanel._get_load_curve` | `test_load_curve.py::test_96_points_aggregated_to_24`、`test_24_points_used_directly`、`test_empty_falls_back_to_profile` |
| U2 | 口径提示（容配比极端/峰谷价差/电池偏大/等效小时越界） | `LightStoragePanel._collect_advisories` | `test_advisories.py::*` |
| U3 | 光储年值三处统一（摘要=应用收益=导出 CSV，E7 口径一致） | `LightStoragePanel.run` 缓存 `_year_result` → `_apply_income` / `_export_csv` 复用 | `test_gui_storage.py::test_light_storage_offline_year_value_consistent` |

## 六、边界回归清单（当前已知边界值）

| 参数 | 合法区间（validators） | 边界测试 |
|---|---|---|
| capacity | 0.5–50000 kW | `test_calculator.py::test_capacity_lower_bound`/`upper_bound` |
| hours | 800–2600 h | `test_calculator.py`（首年发电量用例含 800） |
| pr | 0.60–0.95 | `test_calculator.py::test_invalid_inputs_raise`（>1 抛错） |
| years | 1–30 | `test_calculator.py::test_zero_decay_constant`（25 年） |
| price | 0.1–10 元/kWh | `test_validators.py` |
| investment | > 0 | `test_calculator.py::test_irr_zero_investment`；`test_model_fixes.py`（零投资） |
| 零/负收益 | — | `test_calculator.py::test_negative_income_payback_none` |

> 维护约定：新增/修改任一公式时，本表对应行的「源码」与「测试」两列必须同步更新，并在 PR 说明中标注变更了哪些公式。
