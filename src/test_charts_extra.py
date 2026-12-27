"""charts.py 补充测试：Y 轴自适应、双方案对比、雷达图、敏感度、占位图。

补齐此前未覆盖的纯绘图函数（只验证绘图结构与不变量，不依赖显示环境）。
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pytest

import charts


def _close(fig):
    plt.close(fig)


def test_fit_y_axis_positive_margin():
    """全正数据：Y 轴下限收在 min 下方（不强制到 0），上下各留约 8% 余量。"""
    fig, ax = plt.subplots()
    charts._fit_y_axis_to_data(ax, [48000, 47500, 47000])
    lo, hi = ax.get_ylim()
    span = hi - lo
    assert lo < 47000 and hi > 48000
    assert lo > 0                      # 不强制从 0 起（放大细微差异）
    _close(fig)


def test_fit_y_axis_flat_has_padding():
    """完全平坦数据：Y 轴不退化为一条线（上下各留余量）。"""
    fig, ax = plt.subplots()
    charts._fit_y_axis_to_data(ax, [1000, 1000, 1000])
    lo, hi = ax.get_ylim()
    assert lo < 1000 < hi
    _close(fig)


def test_fit_y_axis_all_zero_keeps_default():
    """全 0 数据：pad 用 1.0 兜底（不因乘 0 退化）。"""
    fig, ax = plt.subplots()
    charts._fit_y_axis_to_data(ax, [0, 0, 0])
    lo, hi = ax.get_ylim()
    assert lo < hi
    _close(fig)


def test_fit_y_axis_empty_is_noop():
    """空 / 全 None：不抛异常，Y 轴保持默认。"""
    fig, ax = plt.subplots()
    before = ax.get_ylim()
    charts._fit_y_axis_to_data(ax, [])
    charts._fit_y_axis_to_data(ax, [None, None])
    assert ax.get_ylim() == before
    _close(fig)


def test_compare_chart_two_lines_and_legend():
    """双方案对比：两条数据线 + 图例 + 回本参考竖线。"""
    fig, ax = plt.subplots()
    cum_a = [-1000, -400, 200, 900]
    cum_b = [-1000, -700, -100, 500]
    charts.draw_compare_chart(ax, "方案A", cum_a, "方案B", cum_b)
    # 两条数据线
    data_lines = [ln for ln in ax.lines if len(ln.get_ydata()) == 4]
    assert len(data_lines) >= 2
    legend = ax.get_legend()
    assert legend is not None
    labels = [t.get_text() for t in legend.get_texts()]
    assert "方案A" in labels and "方案B" in labels
    _close(fig)


def test_radar_chart_closes_polygon_and_clamps():
    """雷达图：N 维输入生成闭合折线（N+1 点），且分数被夹到 0~100。"""
    fig = plt.figure()
    ax = fig.add_subplot(111, polar=True)
    labels = ["收益", "风险", "稳定", "成长", "合规"]
    values = [80, 150, -5, 60, 40]     # 含越界值，验证夹取
    charts.draw_radar_chart(ax, labels, values)
    line = ax.lines[0]
    ys = list(line.get_ydata())
    assert len(ys) == len(labels) + 1   # 闭合
    assert ys[0] == ys[-1]
    assert max(ys) <= 100.0 and min(ys) >= 0.0
    _close(fig)


def test_radar_chart_empty_returns_without_error():
    """空标签：直接返回，不抛异常。"""
    fig = plt.figure()
    ax = fig.add_subplot(111, polar=True)
    charts.draw_radar_chart(ax, [], [])
    _close(fig)


def test_sensitivity_skips_none_points():
    """敏感度图：None 点被跳过，X 轴刻度等于完整输入序列。"""
    fig, ax = plt.subplots()
    xs = [-20, -10, 0, 10, 20]
    ys = [3.0, 5.0, None, 9.0, 11.0]
    charts.plot_sensitivity(ax, xs, ys)
    line = [ln for ln in ax.lines if len(ln.get_xdata()) == 4][0]
    assert list(line.get_xdata()) == pytest.approx([-20, -10, 10, 20])
    assert list(ax.get_xticks()) == pytest.approx(xs)
    _close(fig)


def test_placeholder_chart_sets_text():
    """占位图：写入提示文本，且坐标轴刻度与边框隐藏。"""
    fig, ax = plt.subplots()
    charts.draw_placeholder(ax, text="等待计算…")
    texts = [t.get_text() for t in ax.texts]
    assert any("等待计算" in t for t in texts)
    assert all(not s.get_visible() for s in ax.spines.values())
    assert len(ax.get_xticks()) == 0 and len(ax.get_yticks()) == 0
    _close(fig)
