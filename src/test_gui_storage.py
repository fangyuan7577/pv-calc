import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from main_window import MainWindow
from storage import list_projects, load_project


@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def win(app, tmp_path):
    return MainWindow(db_path=tmp_path / "gui.db")


def test_save_button_persists(app, win, tmp_path):
    win.name.setText("GUI保存项目")
    win.capacity.setValue(80)
    win.on_save()
    rows = list_projects(db_path=tmp_path / "gui.db")
    assert len(rows) == 1
    assert rows[0]["name"] == "GUI保存项目"
    assert win.hist_list.count() == 1


def test_load_button_populates_form(app, win, tmp_path):
    win.name.setText("待加载")
    win.capacity.setValue(120)
    win.on_save()
    win.on_reset()
    assert win.name.text() == "示例项目"

    win.hist_list.setCurrentRow(0)
    win.on_load()
    assert win.name.text() == "待加载"
    assert win.capacity.value() == pytest.approx(120)


def test_delete_button_removes(app, win, tmp_path):
    win.on_save()
    assert win.hist_list.count() == 1
    win.hist_list.setCurrentRow(0)
    win.on_delete()
    assert win.hist_list.count() == 0
    assert list_projects(db_path=tmp_path / "gui.db") == []


def test_export_csv_to_writes_file(app, win, tmp_path):
    out = win.export_csv_to(tmp_path / "gui.csv")
    assert out.exists()
    assert out.read_bytes()[:3] == b"\xef\xbb\xbf"


def test_export_html_to_writes_file(app, win, tmp_path):
    out = win.export_html_to(tmp_path / "gui.html")
    text = out.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in text
    assert "48,000" in text


def test_light_storage_offline_year_value_consistent(app, win, tmp_path,
                                                     monkeypatch):
    """D2 回归：离线时光储面板「摘要 / 应用收益 / 导出 CSV」复用同一份年值。

    此前 _apply_income 与导出 CSV 用 annualize(单日)×365（SOC 不跨日结转），
    比面板摘要（annualize_days 连续 365 天 SOC 结转）偏高约 20–25%，导致
    「应用收益」折算的等效电价与面板综合年收益对不上。修复后三者必须一致。
    """
    import load_storage
    from PySide6.QtWidgets import QMessageBox, QFileDialog

    panel = win.ls_panel
    panel._weather_months = []          # 强制走离线路径
    panel.chk_batt.setChecked(True)
    # 该组合下 SOC 残余逐日累积、两种口径差异明显（约 +5.8%），用来暴露旧 bug
    win.capacity.setValue(30)
    panel.sp_daily.setValue(240)
    panel.sp_batt_cap.setValue(3000)
    panel.sp_batt_pw.setValue(40)
    panel.sp_peak.setValue(1.30)
    panel.sp_valley.setValue(0.25)
    panel.sp_feedin.setValue(0.30)
    panel.run()

    assert panel._months_result is None
    yr = panel._year_result
    assert yr is not None and yr.get("year_days") == pytest.approx(365.0)

    # 面板摘要显示的「综合套利收益」即为该缓存年值
    assert f"{yr['arbitrage']:,.0f}" in panel.lbl_summary.text()

    # 旧口径（单日×365，SOC 不跨日结转）明显更高——证明修复确有必要
    naive = load_storage.annualize(panel._day_result)
    assert naive["arbitrage"] > yr["arbitrage"] + 1.0

    # 应用收益：等效电价 = 缓存年值 / 首年发电量（与摘要同源，而非旧口径）
    p = win.collect()
    first_gen = float(p["capacity"]) * float(p["hours"]) * float(p["pr"])
    expected_equiv = round(yr["arbitrage"] / first_gen, 2)
    old_equiv = round(naive["arbitrage"] / first_gen, 2)
    assert expected_equiv != old_equiv            # 两种口径可区分
    win.price.setMaximum(10.0)                    # 等效电价可能 >1.5，放宽上限以便应用
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda *a, **k: QMessageBox.Yes))
    panel._apply_income()
    assert win.price.value() == pytest.approx(expected_equiv, abs=0.01)

    # 导出 CSV：年化汇总的「综合套利收益」也等于同一份缓存年值
    out_csv = tmp_path / "ls.csv"
    monkeypatch.setattr(
        QFileDialog, "getSaveFileName",
        staticmethod(lambda *a, **k: (str(out_csv), "CSV (*.csv)")))
    panel._export_csv()
    text = out_csv.read_text(encoding="utf-8-sig")
    row = [ln for ln in text.splitlines() if ln.startswith("综合套利收益")][0]
    got = float(row.split(",")[1])
    assert got == pytest.approx(yr["arbitrage"], abs=1.0)
    assert got != pytest.approx(naive["arbitrage"], abs=1.0)


def test_gui_calls_storage_not_inline():
    """纪律测试：main_window 不得直接写 SQL"""
    import inspect
    import main_window
    src = inspect.getsource(main_window)
    forbidden = ["INSERT INTO", "SELECT ", "DELETE FROM", "sqlite3"]
    for f in forbidden:
        assert f not in src, f"UI 层出现 SQL 片段：{f}"