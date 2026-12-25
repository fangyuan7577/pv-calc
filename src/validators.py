
def validate_inputs(p: dict) -> dict[str, str]:
    """返回 {字段名: 错误信息}，空 dict 表示全部通过"""
    errors = {}

    def check(key, cond, msg):
        if not cond:
            errors[key] = msg

    check("capacity", 0.5 <= p["capacity"] <= 50000, "装机容量需在 0.5–50000 kW")
    check("hours", 800 <= p["hours"] <= 2600, "等效满发小时需在 800–2600 h")
    check("pr", 0.60 <= p["pr"] <= 0.95, "PR 需在 0.60–0.95，传 0.8 不是 80")
    check("d1", 0 <= p["d1"] <= 10, "首年衰减率需在 0–10%")
    check("d2", 0 <= p["d2"] <= 5, "后续年衰减率需在 0–5%")
    check("price", 0.1 <= p["price"] <= 10.0, "电价需在 0.1–10 元/kWh")
    check("investment", p["investment"] > 0, "总投资必须 > 0")
    check("opex", p["opex"] >= 0, "年运维成本不能为负")
    check("years", 1 <= p["years"] <= 30, "测算年限需在 1–30 年")
    # 电价/运维年增长率（可选键，缺省视为 0）：允许小幅负增长，上限 20%/年
    if "price_growth_pct" in p:
        check("price_growth_pct", -10 <= p["price_growth_pct"] <= 20,
              "电价年增长率需在 -10%–20%")
    if "opex_growth_pct" in p:
        check("opex_growth_pct", -10 <= p["opex_growth_pct"] <= 20,
              "运维年增长率需在 -10%–20%")
    # 所得税 / 残值 / 可折旧比例（可选键，缺省 0/0/100）
    if "tax_rate_pct" in p:
        check("tax_rate_pct", 0 <= p["tax_rate_pct"] <= 50,
              "所得税率需在 0–50%")
    if "residual_value_pct" in p:
        check("residual_value_pct", 0 <= p["residual_value_pct"] <= 100,
              "残值比例需在 0–100%")
    if "depreciable_base_pct" in p:
        check("depreciable_base_pct", 0 <= p["depreciable_base_pct"] <= 100,
              "可折旧比例需在 0–100%")
    return errors