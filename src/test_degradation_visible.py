"""降级可见（AGENTS.md 7.5）回归测试。

验证 main_window.py 关键业务路径上的「except 吞异常」已改为写 applog 日志，
并且不改变任何计算口径 / 返回值（回退行为保持不变）。
"""
import logging

import pytest
from PySide6.QtWidgets import QApplication

import applog
from main_window import MainWindow, PresetManagerDialog


@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def win(app, tmp_path):
    return MainWindow(db_path=tmp_path / "logvis.db")


class _Capture(logging.Handler):
    """直接挂到 applog logger 上捕获记录，避免 propagate 设置影响。"""

    def __init__(self):
        super().__init__()
        self.records = []

    def emit(self, record):
        self.records.append(record)


@pytest.fixture
def logs():
    logger = applog.get_logger()
    handler = _Capture()
    old_prop, old_level = logger.propagate, logger.level
    logger.addHandler(handler)
    logger.propagate = False
    logger.setLevel(logging.DEBUG)
    try:
        yield handler.records
    finally:
        logger.removeHandler(handler)
        logger.propagate = old_prop
        logger.setLevel(old_level)


def _messages(records):
    return [r.getMessage() for r in records]


def test_load_curve_parse_error_visible(win, logs):
    """非法自定义负荷曲线：回退模板（行为不变），且写 warning 日志（可见）。"""
    panel = win.ls_panel
    panel.edit_load.setText("1,2,3,abc")
    hourly, daily = panel._get_load_curve()
    assert len(hourly) == 24                    # 回退到模板仍为 24 点
    assert any("自定义负荷曲线解析失败" in m for m in _messages(logs))


def test_load_curve_wrong_point_count_visible(win, logs):
    """点数非 24/96：回退模板并写 warning，不再静默。"""
    panel = win.ls_panel
    panel.edit_load.setText(",".join(["10"] * 30))
    hourly, daily = panel._get_load_curve()
    assert len(hourly) == 24
    assert any("非 24/96" in m for m in _messages(logs))
    assert any(r.levelno >= logging.WARNING for r in logs)


def test_refresh_dcac_collect_failure_visible(win, logs, monkeypatch):
    """容配比：owner.collect() 抛错时回退 cap=0（不抛出），并写 warning。"""
    panel = win.ls_panel

    def boom():
        raise RuntimeError("collect failed")

    monkeypatch.setattr(win, "collect", boom)
    panel._refresh_dcac()                        # 不得抛出
    assert any("读取装机容量失败" in m for m in _messages(logs))


def test_current_storage_failure_visible(win, logs):
    """预设：collect_storage 抛错时回退空配置（不抛出），并写 warning。"""
    dlg = PresetManagerDialog(win)

    class _BadPanel:
        def collect_storage(self):
            raise RuntimeError("boom")

    win.ls_panel = _BadPanel()
    st = dlg._current_storage()                  # 不得抛出
    assert isinstance(st, dict)                  # 回退为空配置仍是 dict
    assert any("读取储能配置失败" in m for m in _messages(logs))
