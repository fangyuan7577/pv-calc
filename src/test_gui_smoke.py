import pytest
from PySide6.QtWidgets import QApplication
from main_window import MainWindow


@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def win(app, tmp_path):
    return MainWindow(db_path=tmp_path / "smoke.db")


def test_default_calculation(win):
    win.on_calc()
    text = win.result.toPlainText()
    assert "48,000" in text, f"首年发电量错误：{text}"
    assert "22,000" in text, f"首年净收益错误：{text}"
    assert "无法" not in text, f"默认参数不应出现无法回收/无法计算：{text}"


def test_invalid_input_shows_error(win):
    win.investment.setValue(0)
    p = win.collect()
    p["investment"] = 0
    from validators import validate_inputs
    errors = validate_inputs(p)
    assert "investment" in errors


def test_gui_calls_calculator_not_inline():
    import inspect
    import main_window
    src = inspect.getsource(main_window)
    forbidden = ["capacity * hours", "capacity * eq_hours",
                 "price * ", "** (n - 2)", "cumsum"]
    for f in forbidden:
        assert f not in src, f"UI 层出现公式片段：{f}"


def test_growth_controls_wired_into_collect_and_result(win):
    """电价/运维年增长控件应进入 collect()，并实际改变结果（默认 0 不受影响）。"""
    p0 = win.collect()
    assert p0["price_growth_pct"] == 0.0
    assert p0["opex_growth_pct"] == 0.0

    win.on_calc()
    irr_flat = win.result.toPlainText()

    # 电价年增长 +3%：IRR 应变化（通常上升），结果文本随之不同
    win.price_growth.setValue(3.0)
    win.on_calc()
    irr_grown = win.result.toPlainText()
    assert irr_grown != irr_flat
    assert "IRR" in irr_grown

    # 运维年增长应体现在 collect 中
    win.opex_growth.setValue(2.0)
    assert win.collect()["opex_growth_pct"] == 2.0


def test_tax_residual_controls_wired_into_collect_and_result(win):
    """所得税/残值控件应进入 collect()，并实际改变结果（默认 0/0/100 不受影响）。"""
    p0 = win.collect()
    assert p0["tax_rate_pct"] == 0.0
    assert p0["residual_value_pct"] == 0.0
    assert p0["depreciable_base_pct"] == 100.0

    win.on_calc()
    flat = win.result.toPlainText()

    # 所得税率 25%：IRR 应变化（通常下降），结果文本随之不同
    win.tax_rate.setValue(25.0)
    win.on_calc()
    taxed = win.result.toPlainText()
    assert taxed != flat
    assert "IRR" in taxed

    # 残值 10% 进入 collect
    win.residual.setValue(10.0)
    assert win.collect()["residual_value_pct"] == 10.0


def test_normal_project_has_no_irr_multisol_note(win):
    """常规项目（单解）不应出现多解/无解提示，IRR 徽标无诊断 tooltip。"""
    win.on_calc()
    text = win.result.toPlainText()
    assert "多解" not in text
    assert "无实解" not in text
    assert "IRR：" in text