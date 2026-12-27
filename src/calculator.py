
from typing import Optional
import numpy_financial as npf

# PowerPath 共享财务口径内核（vendor 副本，随包分发）
from powerpath_core import cumulative_cashflow as _core_cumulative_cashflow
from powerpath_core import discounted_payback as _core_discounted_payback
from powerpath_core import lcoe as _core_lcoe
from powerpath_core import npv as _core_npv
from powerpath_core import payback as _core_payback


def first_year_generation(capacity_kw: float, eq_hours: float, pr: float) -> float:
    """首年发电量(kWh) = 容量(kW) × 等效满发小时(h) × PR(0~1)"""
    if capacity_kw <= 0:
        raise ValueError("装机容量必须 > 0")
    if eq_hours <= 0:
        raise ValueError("等效满发小时必须 > 0")
    if not (0 < pr <= 1):
        raise ValueError("PR 必须在 (0, 1] 区间，传 0.8 不是 80")
    return capacity_kw * eq_hours * pr


def yearly_generation(capacity_kw, eq_hours, pr,
                      first_year_loss_pct, later_loss_pct, years,
                      peak_temp_c=None) -> list[float]:
    """
    逐年发电量。
    第1年 = 首年发电量
    第N年 = 首年 × (1-δ1) × (1-δ2)^(N-2)，N>=2
    衰减率单位：百分数，2 表示 2%

    温度折损（可选）：peak_temp_c 为当地日均最高温(℃)。
    - 当 peak_temp_c > 25℃ 时，每升高 1℃，发电效率按 0.4% 折损（35℃ -> 折损 4%）。
    - peak_temp_c 为 None 时不折损（保持旧行为，向后兼容原有单元测试）。
    折损系数统一作用在“首年发电量”基线上，等效于整体发电量按比例下调。
    """
    if years < 1:
        raise ValueError("测算年限必须 >= 1")
    first = first_year_generation(capacity_kw, eq_hours, pr)
    # 温度折损系数：>25℃ 每升 1℃ 折损 0.4%
    if peak_temp_c is not None:
        try:
            t = float(peak_temp_c)
        except (TypeError, ValueError):
            t = None
        if t is not None and t > 25.0:
            loss = (t - 25.0) * 0.004   # 0.4% per ℃
            first *= max(0.5, 1.0 - loss)  # 下限 0.5，避免极端高温折没
    d1 = first_year_loss_pct / 100.0
    d2 = later_loss_pct / 100.0
    gens = [first]
    for n in range(2, years + 1):
        gens.append(first * (1 - d1) * (1 - d2) ** (n - 2))
    return gens


def yearly_net_income(generations, price, opex,
                      price_growth_pct: float = 0.0,
                      opex_growth_pct: float = 0.0) -> list[float]:
    """逐年净收益(元) = 发电量ₙ × 电价ₙ − 运维ₙ。

    price_growth_pct / opex_growth_pct 为**年增长率（百分数，如 2 表示每年 +2%）**，
    默认 0 表示电价与运维多年不变（与旧行为完全一致，向后兼容）。
    第 n 年（n 从 1 起）：
        电价ₙ = price × (1+g_p)^(n-1)
        运维ₙ = opex  × (1+g_o)^(n-1)
    典型用法：电价随通胀/购电协议上涨、运维随物价上涨时给正增长。
    """
    gp = float(price_growth_pct or 0.0) / 100.0
    go = float(opex_growth_pct or 0.0) / 100.0
    out = []
    for n, g in enumerate(generations, start=1):
        pf = (1.0 + gp) ** (n - 1)
        of = (1.0 + go) ** (n - 1)
        out.append(g * price * pf - opex * of)
    return out


def static_payback(investment, net_incomes) -> Optional[float]:
    """静态回收期(年)：累计净收益首次 >= 投资，线性插值。无法回收返回 None。

    委托 powerpath-core 内核（cashflows[0]=-投资）；未回本 inf → None。
    """
    if investment <= 0:
        return None
    cf = [-float(investment)] + [float(ni) for ni in net_incomes]
    r = _core_payback(cf)
    return None if r == float("inf") else r


DEFAULT_DISCOUNT_RATE = 0.06   # 默认折现率（用于 NPV / 动态回收期），可在界面/报告调整


def npv(investment, net_incomes, rate: float = DEFAULT_DISCOUNT_RATE) -> Optional[float]:
    """净现值 NPV(元)：-I + Σ net_t/(1+r)^t，t 从 1 开始（年末）。

    委托 powerpath-core 内核；rate<=-1 或类型非法返回 None（与原行为一致）。
    """
    try:
        r = float(rate)
    except (TypeError, ValueError):
        return None
    if r <= -1.0:
        return None
    cf = [-float(investment)] + [float(ni) for ni in net_incomes]
    try:
        return _core_npv(cf, r)
    except ValueError:
        return None


def dynamic_payback(investment, net_incomes,
                    rate: float = DEFAULT_DISCOUNT_RATE) -> Optional[float]:
    """动态回收期(年)：折现后累计现金流首次 ≥ 投资，线性插值。无法回收返回 None。

    委托 powerpath-core 内核；rate<=-1 / investment<=0 返回 None。
    """
    try:
        r = float(rate)
    except (TypeError, ValueError):
        return None
    if investment <= 0 or r <= -1.0:
        return None
    cf = [-float(investment)] + [float(ni) for ni in net_incomes]
    try:
        pb = _core_discounted_payback(cf, r)
    except ValueError:
        return None
    return None if pb == float("inf") else pb


def lcoe(investment, opex, generations,
         rate: float = DEFAULT_DISCOUNT_RATE,
         opex_growth_pct: float = 0.0) -> Optional[float]:
    """平准化度电成本 LCOE(元/kWh)。

    LCOE = (投资 + Σ 运维ₜ/(1+r)^t) / (Σ 发电量ₜ/(1+r)^t)
    运维按每年 opex 计，可带年增长率 opex_growth_pct（百分数，默认 0 表示恒定）。
    发电量折现之和 <= 0 时返回 None。

    委托 powerpath-core 内核；opex_growth_pct 在本适配层展开成逐年数组。
    """
    try:
        r = float(rate)
    except (TypeError, ValueError):
        return None
    if r <= -1.0 or investment < 0:
        return None
    go = float(opex_growth_pct or 0.0) / 100.0
    n = len(generations)
    # 适配层：把运维年增长展开成逐年数组（core 不处理增长）
    opex_yearly = [float(opex) * (1.0 + go) ** (t - 1) for t in range(1, n + 1)]
    try:
        v = _core_lcoe(float(investment), opex_yearly,
                       [float(g) for g in generations], r)
    except ValueError:
        return None
    return None if v == float("inf") else v


def calculate_irr(investment, net_incomes) -> Optional[float]:
    """IRR，无法求解返回 None"""
    if investment <= 0 or not net_incomes:
        return None
    cashflows = [-investment] + list(net_incomes)
    try:
        r = npf.irr(cashflows)
    except Exception:
        return None
    if r is None or r != r:  # NaN
        return None
    return float(r)
# calculator.py 追加
def cumulative_cashflow(investment, net_incomes):
    """累计现金流：第 n 年 = -总投资 + Σ_{t=1..n} 净收益_t（委托 powerpath-core）。"""
    cf = [-float(investment)] + [float(ni) for ni in net_incomes]
    # core 的 cumulative 含 year0；原实现只返回运营年（去掉第 0 位）
    return list(_core_cumulative_cashflow(cf))[1:]


def depreciation_schedule(investment: float, depreciable_base_pct: float,
                          years: int) -> list[float]:
    """直线折旧：可折旧基数 = 投资 × 可折旧比例；按测算年限平均摊到每年。

    返回长度 = years 的列表，每项为该年折旧额（元）。比例为 0 或年限非法时返回全 0，
    即「不计折旧」。用于所得税税盾（折旧×税率 视为抵税收益）。
    """
    base = max(0.0, float(investment)) * max(0.0, float(depreciable_base_pct)) / 100.0
    n = int(years)
    if base <= 0 or n <= 0:
        return [0.0] * max(0, n)
    per = base / n
    return [per] * n


def taxable_nets(nets: list[float], depreciation: list[float],
                 tax_rate_pct: float) -> list[float]:
    """把「税前净收益」换算为「税后净收益（含折旧税盾）」。

    所得税 = max(0, 税前净收益 − 折旧) × 税率；税后 = 税前净收益 − 所得税。
    折旧×税率 即税盾抵减的税负；tax_rate_pct=0 时原样返回（向后兼容）。
    """
    tr = float(tax_rate_pct or 0.0) / 100.0
    if tr <= 0:
        return list(nets)
    out = []
    for i, ni in enumerate(nets):
        dep = depreciation[i] if i < len(depreciation) else 0.0
        taxable = max(0.0, float(ni) - dep)
        out.append(float(ni) - taxable * tr)
    return out


def cashflows_with_residual(nets: list[float], investment: float,
                            residual_value: float) -> list[float]:
    """构造用于 IRR/NPV 的现金流序列：[−投资, 年净收益..., 末年+残值]。

    残值计入最后一年（期末回收）。residual_value=0 且 nets 为原值的情况下，
    序列与旧的 [-I, net1..netN] 完全一致（向后兼容）。
    """
    cfs = [-float(investment)] + list(nets)
    if residual_value:
        cfs[-1] += float(residual_value)
    return cfs


def irr_from_cashflows(cashflows: list[float]) -> Optional[float]:
    """对任意现金流序列求 IRR（内部收益率），无法求解返回 None。"""
    if not cashflows:
        return None
    try:
        r = npf.irr(cashflows)
    except Exception:
        return None
    if r is None or r != r:
        return None
    return float(r)


def _sign_changes(cfs: list[float]) -> int:
    """现金流序列的符号变化次数（忽略 0；用于推断 IRR 可能的多解个数）。"""
    signs = [1 if c > 0 else (-1 if c < 0 else 0) for c in cfs]
    nz = [s for s in signs if s != 0]
    return sum(1 for a, b in zip(nz, nz[1:]) if a != b)


def irr_diagnostics(cashflows: list[float]) -> dict:
    """诊断现金流的 IRR 结构：候选解个数、是否为多解/无解，并给出提示文案。

    原理：令 x = 1/(1+r)，则 NPV=0 化为多项式 Σ cfs[t]·x^t = 0。其正实根 x>0
    对应 r>−1 的合法内部收益率。符号变化次数 >=2 时可能存在多个正根（多解）。

    返回 dict：
      irr       : 主解（委托 numpy_financial.irr，保持与既有主口径一致，可能为 None）
      n_roots   : 合法候选 IRR 个数（去重、NPV 残差校验后）
      roots_pct : 候选 IRR 百分数列表（升序）
      sign_changes : 现金流符号变化次数
      note      : 人类可读提示（唯一/正常解为空串；多解/无解给出说明）
    说明：本函数只做诊断，不改变主计算使用的 IRR 数值。
    """
    cfs = [float(c) for c in cashflows]
    sc = _sign_changes(cfs)
    main_irr = irr_from_cashflows(cfs)
    roots_pct: list[float] = []
    if cfs:
        try:
            import numpy as np
            # np.roots 需高次在前：P(x)=cfs[0] + cfs[1]·x + ... => 反转系数
            coeffs = cfs[::-1]
            # 去掉前导 0（最高次）避免 np.roots 报错
            while len(coeffs) > 1 and coeffs[0] == 0:
                coeffs = coeffs[1:]
            if len(coeffs) > 1:
                roots_x = np.roots(coeffs)
                scale = max(1.0, sum(abs(c) for c in cfs))
                cand = []
                for z in roots_x:
                    if abs(z.imag) > 1e-7:
                        continue
                    x = float(z.real)
                    if x <= 0:
                        continue
                    r = 1.0 / x - 1.0
                    if not (r == r) or r <= -1.0:
                        continue
                    # NPV 残差校验，剔除数值噪声根
                    npv_at = sum(c / (1.0 + r) ** t for t, c in enumerate(cfs))
                    if abs(npv_at) > 1e-4 * scale:
                        continue
                    cand.append(r)
                cand.sort()
                # 去重（相邻 <1e-6 视为同根）
                for r in cand:
                    if not roots_pct or abs(r * 100.0 - roots_pct[-1]) > 1e-3:
                        roots_pct.append(r * 100.0)
        except Exception:
            roots_pct = []
    n_roots = len(roots_pct)
    if n_roots == 0:
        note = "无实解：现金流无法求得合法的内部收益率（IRR 无法计算）"
    elif n_roots >= 2:
        shown = "、".join(f"{v:.2f}%" for v in roots_pct)
        note = (f"多解：存在 {n_roots} 个内部收益率候选（{shown}）；"
                f"现金流多次变号时 IRR 不唯一，结果仅供参考，请结合 NPV 判断")
    else:
        note = ""
    return {
        "irr": main_irr,
        "n_roots": n_roots,
        "roots_pct": roots_pct,
        "sign_changes": sc,
        "note": note,
    }


def temperature_loss_factor(peak_temp_c: float,
                            threshold_c: float = 25.0,
                            loss_per_degree_pct: float = 0.4) -> float:
    """温度折损系数。

    规则：日均最高气温超过阈值(默认 25℃)时，每升高 1℃ 发电量折损 0.4%。
    返回发电量的保留系数（0~1），例如 30℃ 时返回 1-5*0.4% = 0.98
    - 若温度 <= 阈值，返回 1.0（无折损）
    - 若传入 None 或非数值，返回 1.0（不做折损，保持向后兼容）
    """
    try:
        t = float(peak_temp_c)
    except (TypeError, ValueError):
        return 1.0
    if t <= threshold_c:
        return 1.0
    loss = (t - threshold_c) * (loss_per_degree_pct / 100.0)
    # 系数最低限制到 0.5，避免极端高温把发电量折没
    return max(0.5, 1.0 - loss)


# 电价敏感度分析的默认浮动档位：-20% ~ +20%，步长 5%，共 9 个点（含基准 0%）
DEFAULT_PRICE_PCTS = [-20, -15, -10, -5, 0, 5, 10, 15, 20]


def sensitivity_irr(capacity_kw, eq_hours, pr, d1, d2, years,
                    base_price, opex, investment,
                    price_pcts=None, peak_temp_c=None,
                    price_growth_pct: float = 0.0,
                    opex_growth_pct: float = 0.0) -> list[Optional[float]]:
    """电价敏感度分析：对每个电价浮动百分比，重算逐年净收益并求 IRR。

    price_pcts: 电价浮动百分比列表（如 -20..20）；None 时用 DEFAULT_PRICE_PCTS。
    peak_temp_c: 透传给 yearly_generation 的当地日均最高温，保持与主计算一致。
    price_growth_pct / opex_growth_pct: 年增率（百分数），透传保持口径一致。
    返回: IRR 百分比列表（如 12.34 表示 12.34%）；无法求解的点返回 None，
          与 price_pcts 一一对应，便于绘图时跳过缺失点。
    """
    if price_pcts is None:
        price_pcts = DEFAULT_PRICE_PCTS
    out: list[Optional[float]] = []
    for pct in price_pcts:
        price = base_price * (1 + pct / 100.0)
        gens = yearly_generation(capacity_kw, eq_hours, pr, d1, d2, years,
                                 peak_temp_c=peak_temp_c)
        nets = yearly_net_income(gens, price, opex,
                                 price_growth_pct=price_growth_pct,
                                 opex_growth_pct=opex_growth_pct)
        irr = calculate_irr(investment, nets)
        out.append(None if irr is None else irr * 100.0)
    return out


# ---------------- 装机容量智能联动用的估算系数 ----------------
# 单价默认 3.0 元/W（= 3000 元/kW），可在界面上由用户调整
DEFAULT_UNIT_PRICE_PER_W = 3.0
# 运维成本默认 40 元/kW/年
DEFAULT_OPEX_PER_KW_YEAR = 40.0


def estimate_investment(capacity_kw: float,
                        unit_price_per_w: float = DEFAULT_UNIT_PRICE_PER_W) -> float:
    """按每瓦单价估算总投资（元）。

    capacity_kw 千瓦 × 1000 = 瓦数，再乘「元/W」单价。
    例：50 kW × 3.0 元/W × 1000 = 150000 元。
    """
    if capacity_kw <= 0:
        return 0.0
    if unit_price_per_w <= 0:
        return 0.0
    return capacity_kw * 1000.0 * unit_price_per_w


def estimate_opex(capacity_kw: float,
                  opex_per_kw_year: float = DEFAULT_OPEX_PER_KW_YEAR) -> float:
    """按每 kW 年运维单价估算年运维成本（元/年）。

    例：50 kW × 40 元/kW/年 = 2000 元/年（与原默认值一致）。
    """
    if capacity_kw <= 0:
        return 0.0
    if opex_per_kw_year <= 0:
        return 0.0
    return capacity_kw * opex_per_kw_year


# IRR 评级阈值（百分数）：>= 10 极佳，6~10 良好，< 6 偏低
IRR_RATING_EXCELLENT = 10.0
IRR_RATING_GOOD = 6.0


def rate_irr(irr_pct: Optional[float]) -> tuple[str, str]:
    """按 IRR 百分比给出（等级, 说明），供界面红绿灯标签使用。

    返回等级取值：'excellent' / 'good' / 'low' / 'unknown'
    irr_pct 为 None（无法计算）时返回 unknown。
    """
    if irr_pct is None:
        return "unknown", "收益率无法计算"
    if irr_pct >= IRR_RATING_EXCELLENT:
        return "excellent", "极佳项目，强烈推荐"
    if irr_pct >= IRR_RATING_GOOD:
        return "good", "收益良好，可投资"
    return "low", "收益偏低，需谨慎"


# ---------------- 统一测算入口 ----------------
def compute_project(p: dict, peak_temp_c: Optional[float] = None) -> dict:
    """一次性算出项目全部核心指标。

    这是 UI、报告导出、Excel 批量三条路径共用的唯一计算入口，
    取代此前三处各自重复的「发电量→净收益→回收期→IRR→现金流」五步流程。

    p 需含：capacity/hours/pr/d1/d2/years/price/opex/investment
    peak_temp_c: 当地日均最高温(℃)，用于温度折损。调用方显式传入时优先；
                 未传(默认 None)时回退读取 p.get("peak_temp_c")，
                 使主页面/报告导出/蒙特卡洛等多入口温度口径一致。
    折现率：取 p.get("discount_rate")，缺省 DEFAULT_DISCOUNT_RATE（用于 NPV/动态回收期/LCOE）。
    电价/运维年增长：取 p.get("price_growth_pct") / p.get("opex_growth_pct")（百分数，
                 缺省 0 = 多年恒定，保持旧行为）。用于逐年净收益与 LCOE。
    残值与所得税（可选，缺省 0 = 旧行为）：
                 p.get("residual_value_pct") — 期末残值占投资百分比；
                 p.get("tax_rate_pct")       — 所得税率（折旧×税率形成税盾）；
                 p.get("depreciable_base_pct")— 可折旧基数占投资百分比（默认 100）。
                 tax_rate_pct=0 且 residual_value_pct=0 时，所有输出与旧版逐值一致。
    返回：gens / nets（税后）/ cum / payback / irr / irr_pct / npv / dynamic_payback / lcoe
          / cashflows / residual_value / depreciation / tax_rate_pct 等派生值。
    """
    if peak_temp_c is None:
        peak_temp_c = p.get("peak_temp_c")
    price_growth = p.get("price_growth_pct") or 0.0
    opex_growth = p.get("opex_growth_pct") or 0.0
    residual_pct = p.get("residual_value_pct") or 0.0
    tax_rate = p.get("tax_rate_pct") or 0.0
    dep_base_pct = p.get("depreciable_base_pct")
    dep_base_pct = 100.0 if dep_base_pct is None else dep_base_pct

    investment = float(p["investment"])
    years = int(p["years"])
    gens = yearly_generation(
        p["capacity"], p["hours"], p["pr"], p["d1"], p["d2"], years,
        peak_temp_c=peak_temp_c)
    pre_tax = yearly_net_income(gens, p["price"], p["opex"],
                                price_growth_pct=price_growth,
                                opex_growth_pct=opex_growth)
    depreciable_base = investment * max(0.0, float(dep_base_pct)) / 100.0
    depreciation = depreciation_schedule(investment, dep_base_pct, years)
    tax_shield = sum(d * float(tax_rate) / 100.0 for d in depreciation)
    nets = taxable_nets(pre_tax, depreciation, tax_rate)   # 税后净收益
    residual_value = investment * max(0.0, float(residual_pct)) / 100.0
    cashflows = cashflows_with_residual(nets, investment, residual_value)
    # 含残值的「逐年净收益」（残值计入末年），用于回收期/累计现金流的统一口径
    nets_pb = list(nets)
    if residual_value and nets_pb:
        nets_pb[-1] += residual_value
    # IRR：折算残值；无残值时与旧 [-I, net...] 完全一致
    irr = irr_from_cashflows(cashflows)
    irr_pct = None if irr is None else irr * 100.0
    # IRR 诊断（多解/无解提示）：只做提示，不改变上面 irr/irr_pct 主口径
    diag = irr_diagnostics(cashflows)
    # 终端价值单独按折现率折现（NPV）；等于 cfs 的净现值（残值在末年折现）
    rate = p.get("discount_rate")
    rate = DEFAULT_DISCOUNT_RATE if rate is None else rate
    cum = cumulative_cashflow(investment, nets_pb)
    payback = static_payback(investment, nets_pb)
    return {
        "gens": gens,
        "nets": nets,
        "pre_tax_nets": pre_tax,
        "cashflows": cashflows,
        "cum": cum,
        "payback": payback,
        "irr": irr,
        "irr_pct": irr_pct,
        "npv": npv(investment, nets_pb, rate),
        "dynamic_payback": dynamic_payback(investment, nets_pb, rate),
        "lcoe": lcoe(investment, p["opex"], gens, rate,
                     opex_growth_pct=opex_growth),
        "discount_rate": rate,
        "price_growth_pct": price_growth,
        "opex_growth_pct": opex_growth,
        "residual_value": residual_value,
        "residual_value_pct": residual_pct,
        "tax_rate_pct": tax_rate,
        "depreciable_base": depreciable_base,
        "depreciation": depreciation,
        "tax_shield": tax_shield,
        "first_gen": gens[0],
        "total_gen": sum(gens),
        "first_net": nets[0],
        "total_net": sum(nets),
        "final_cum": cum[-1],
        # IRR 诊断（多解/无解提示）：正常项目 note 为空串，不影响主口径数值
        "irr_note": diag["note"],
        "irr_roots_pct": diag["roots_pct"],
        "irr_multi": diag["n_roots"] >= 2,
        "sign_changes": diag["sign_changes"],
    }


# ---------------- 环保效益换算系数 ----------------
# 火电平均排放系数：约 0.785 kg CO₂ / kWh（度电）
CO2_KG_PER_KWH = 0.785
# 一棵树一年约吸收 18 kg CO₂
CO2_KG_PER_TREE_YEAR = 18.0


def environmental_benefit(annual_kwh: float) -> dict:
    """按年发电量估算环保效益。

    - co2_kg  : 年减排 CO₂ 重量（千克）
    - co2_ton : 年减排 CO₂ 重量（吨）
    - trees   : 等效植树棵数（按每棵每年吸收 18kg CO₂）

    例：年发电 48000 度 -> CO₂ 减少 37680 kg = 37.68 吨 -> 等效植树 2093 棵
    """
    if annual_kwh is None or annual_kwh <= 0:
        return {"co2_kg": 0.0, "co2_ton": 0.0, "trees": 0.0}
    co2_kg = annual_kwh * CO2_KG_PER_KWH
    return {
        "co2_kg": co2_kg,
        "co2_ton": co2_kg / 1000.0,
        "trees": co2_kg / CO2_KG_PER_TREE_YEAR,
    }


# ---------------- 项目健康度雷达图（五维评分） ----------------
# 每个维度统一折算到 0~100 分，便于雷达图直接绘制。
HEALTH_DIMENSIONS = ["收益率", "回本速度", "成本抗压", "发电能力", "衰减表现"]


def _score_band(value, low, high, invert: bool = False) -> float:
    """把 value 线性映射到 0~100 分，low/high 为 0 分/100 分基准。

    invert=True 表示 value 越小越好（如回收期）。
    """
    if value is None:
        return 0.0
    try:
        v = float(value)
    except (TypeError, ValueError):
        return 0.0
    if high == low:
        return 50.0
    if invert:
        ratio = (high - v) / (high - low)
    else:
        ratio = (v - low) / (high - low)
    return max(0.0, min(100.0, ratio * 100.0))


def project_health_scores(capacity_kw, hours, pr, d1, d2, years,
                          price, opex, investment, irr_pct,
                          payback_years) -> dict[str, float]:
    """把项目各项指标折算成五维健康度评分（0~100）。

    - 收益率  : 以 IRR 8%~20% 映射 0~100（>=20% 满分）
    - 回本速度: 以静态回收期 15 年~3 年反向映射（3 年满分，>15 年 0 分）
    - 成本抗压: 用「年运维成本 / 年毛收入」占比衡量，占比越低越抗压
    - 发电能力: 用等效满发小时 800~1600h 映射（越接近资源上限越高）
    - 衰减表现: 用首年衰减 + 后续衰减综合，衰减越小分越高

    返回 {维度名: 分数}，顺序与 HEALTH_DIMENSIONS 一致。
    """
    # 1) 收益率：8% 起评，20% 满分
    s_irr = _score_band(irr_pct, 8.0, 20.0)

    # 2) 回本速度：15 年 0 分，3 年 100 分（反向）
    s_payback = _score_band(payback_years, 3.0, 15.0, invert=True)

    # 3) 成本抗压：运维占毛收入比例，>=30% 得 0 分，<=5% 满分（反向）
    gross_income = (capacity_kw or 0) * (hours or 0) * (pr or 0) * (price or 0)
    if gross_income > 0 and opex is not None:
        opex_ratio_pct = float(opex) / gross_income * 100.0
        s_cost = _score_band(opex_ratio_pct, 5.0, 30.0, invert=True)
    else:
        s_cost = 0.0

    # 4) 发电能力：等效满发小时 800~1600 映射
    s_hours = _score_band(hours, 800.0, 1600.0)

    # 5) 衰减表现：首年衰减+后续衰减折算成「25 年总衰减率」后反向评分
    #    近似：总衰减 ≈ d1 + d2*(years-1)，8% 以内满分，25% 以上 0 分
    try:
        total_decay = float(d1) + float(d2) * max(0, int(years) - 1)
    except (TypeError, ValueError):
        total_decay = 100.0
    s_decay = _score_band(total_decay, 8.0, 25.0, invert=True)

    return {
        "收益率": round(s_irr, 1),
        "回本速度": round(s_payback, 1),
        "成本抗压": round(s_cost, 1),
        "发电能力": round(s_hours, 1),
        "衰减表现": round(s_decay, 1),
    }