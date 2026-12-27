"""GUI 主路径补测（离屏）：预设应用、地区套参、目标反算对话框。

补齐此前缺失的 GUI 端到端接线覆盖（不改核心口径，仅补测试）。
"""
import pytest
from PySide6.QtWidgets import QApplication

import main_window as mw
from main_window import MainWindow


@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def win(app, tmp_path):
    return MainWindow(db_path=tmp_path / "mainpaths.db")


def test_apply_preset_populates_form_and_calculates(win):
    """应用预设：回填参数到表单并立即计算（结果区出现 IRR）。"""
    win.preset_combo.setCurrentIndex(0)          # 默认预设「户用·华东（浙江）」
    win.on_apply_preset()
    p = win.collect()
    assert p["capacity"] == pytest.approx(10)
    assert p["hours"] == pytest.approx(1150)
    assert win.result.toPlainText() != ""
    assert "IRR" in win.result.toPlainText()


def test_apply_region_sets_hours_and_calculates(win):
    """套用地区：按省份回填等效满发小时并重算。"""
    win.region_combo.setCurrentText("甘肃省")
    win.on_apply_region()
    assert win.hours.value() == 1600             # 甘肃推荐 1600h
    assert win.collect()["hours"] == pytest.approx(1600)
    assert "IRR" in win.result.toPlainText()


def test_apply_region_placeholder_does_not_crash(win):
    """未选省份时应友好返回、不改动参数、不抛异常。"""
    before = win.hours.value()
    win.region_combo.setCurrentIndex(0)          # 「（选择省份）」占位
    win.on_apply_region()                        # 不应抛出
    assert win.hours.value() == before


def test_target_irr_dialog_builds_and_computes(win, monkeypatch):
    """目标反算对话框：构建时调用反算核心并回显（不阻塞、可重复构建）。"""
    from PySide6.QtWidgets import QDialog

    calls = {}
    real = mw.target_irr_analysis

    def spy(p, target, peak_temp_c=None):
        calls["target"] = target
        return real(p, target, peak_temp_c=peak_temp_c)

    monkeypatch.setattr(mw, "target_irr_analysis", spy)
    monkeypatch.setattr(QDialog, "exec", lambda self: 0)   # 不阻塞

    win.on_target_irr_dialog()

    assert "target" in calls                     # 反算核心被调用
    assert calls["target"] == pytest.approx(8.0)  # 默认目标 8%
    assert isinstance(win._target_irr_default, float)
