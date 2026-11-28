"""实时曲线的窗口与中断指示：跑一下午也不该越来越卡、越来越假。

对应 specs/ui/live-curve 的"滚动曲线点数有界"与"采集中断状态可见"。
这里刻意构造真实 MainWindow（offscreen），因为要断言的正是 QLineSeries 本身。
"""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCharts import QChart, QDateTimeAxis
from PySide6.QtCore import QDateTime, QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent, QWheelEvent
from PySide6.QtWidgets import QApplication

from views.main_window import MainWindow
from views.live_chart_view import LiveChartView
from views.theme import tokens


BASE_TIME_MS = 1_700_000_000_000
SAMPLE_INTERVAL_MS = 500
WINDOW_MS = 180_000


@pytest.fixture(scope="module", autouse=True)
def qapp():
    return QApplication.instance() or QApplication([])


class StubPresenter:
    """视图构造期只用到这些方法；信号槽接线需要它们存在。"""

    def get_available_ports(self):
        return [], None

    def auto_connect_enabled(self):
        return False

    def set_auto_connect(self, enabled):
        return True

    def open_device(self):
        pass

    def close_device(self):
        pass

    def set_voltage(self, value):
        pass

    def toggle_output(self):
        pass

    # 记录页在 _mount_record_tab 阶段就引用它们，桩件缺一个就构造不出窗口。
    def set_recording_enabled(self, enabled):
        return True

    def recording_status(self):
        return {}

    def stop_recording(self):
        pass


@pytest.fixture
def window(qapp):
    return MainWindow(presenter=StubPresenter())


def chart_snapshot(window):
    return (
        window.voltage_data_count,
        window.current_data_count,
        list(window.voltage_data),
        list(window.current_data),
        [(point.x(), point.y()) for point in window.voltage_series.pointsVector()],
        [(point.x(), point.y()) for point in window.current_series.pointsVector()],
        window.voltage_chart_view._axis_x_range(),
        window.current_chart_view._axis_x_range(),
    )


def viewport_position(view, data_position):
    """把 chart 图元坐标转换为 viewport 事件坐标。"""
    chart_position = view.chart().mapToPosition(data_position, view.series)
    scene_position = view.chart().mapToScene(chart_position)
    return QPointF(view.mapFromScene(scene_position))


def send_wheel(view, data_position, modifiers, delta=120, pixel_delta=0):
    """把数据坐标对应的 viewport 位置交给 Qt 滚轮事件。"""
    position = viewport_position(view, data_position)
    event = QWheelEvent(
        position,
        position,
        QPoint(0, pixel_delta),
        QPoint(0, delta),
        Qt.MouseButton.NoButton,
        modifiers,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    QApplication.sendEvent(view.viewport(), event)


def prepared_chart(qapp, *, title="电压曲线", color="#e5534b", unit="V"):
    view = LiveChartView(title, color, unit)
    view.resize(640, 360)
    view.show()
    view.replace_points([QPointF(index, 10.0) for index in range(100)])
    view.follow_latest(99)
    qapp.processEvents()
    return view


def prepared_time_chart(qapp, *, title="电压曲线", color="#e5534b", unit="V"):
    view = LiveChartView(
        title,
        color,
        unit,
        time_axis=True,
        window_seconds=180,
        x_title="时间",
    )
    view.resize(640, 360)
    view.show()
    points = [
        QPointF(BASE_TIME_MS - WINDOW_MS + offset * SAMPLE_INTERVAL_MS, 10.0)
        for offset in range(361)
    ]
    view.replace_points(points)
    view.follow_latest(BASE_TIME_MS)
    qapp.processEvents()
    return view


def feed_samples(window, count, *, start_ms=BASE_TIME_MS):
    for index in range(count):
        sampled_at_ms = start_ms + index * SAMPLE_INTERVAL_MS
        window.update_voltage(10.0 + index / 100.0, sampled_at_ms=sampled_at_ms)
        window.update_current(1.0 + index / 1000.0, sampled_at_ms=sampled_at_ms)


def middle_sample(view):
    points = view.series.pointsVector()
    return points[len(points) // 2]


def double_click(view):
    position = view.viewport().rect().center()
    event = QMouseEvent(
        QEvent.Type.MouseButtonDblClick,
        position,
        position,
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    QApplication.sendEvent(view.viewport(), event)


def move_mouse(view, position):
    event = QMouseEvent(
        QEvent.Type.MouseMove,
        position,
        position,
        Qt.MouseButton.NoButton,
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
    )
    QApplication.sendEvent(view.viewport(), event)


def drag_select(view, start_data, end_data):
    """用 viewport 坐标模拟左键拖出缩放框。"""
    drag_positions(
        view,
        viewport_position(view, start_data),
        viewport_position(view, end_data),
    )


def drag_positions(view, start, end):
    events = (
        (QEvent.Type.MouseButtonPress, start, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton),
        (QEvent.Type.MouseMove, end, Qt.MouseButton.NoButton, Qt.MouseButton.LeftButton),
        (QEvent.Type.MouseButtonRelease, end, Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton),
    )
    for event_type, position, button, buttons in events:
        event = QMouseEvent(
            event_type,
            position,
            position,
            button,
            buttons,
            Qt.KeyboardModifier.NoModifier,
        )
        QApplication.sendEvent(view.viewport(), event)


def chart_ranges(view):
    return (
        view._axis_x_range(),
        (view.axis_y.min(), view.axis_y.max()),
    )


class TestLiveChartTheme:
    def test_live_series_updates_have_no_animation(self, qapp):
        palette = tokens("dark")
        view = LiveChartView("电压曲线", palette["danger"], "V")

        assert view.chart().animationOptions() == QChart.AnimationOption.NoAnimation

    def test_chart_and_view_share_the_dark_plate(self, qapp):
        palette = tokens("dark")
        view = LiveChartView("电压曲线", palette["danger"], "V")

        assert view.chart().backgroundBrush().color().name() == palette["plate"]
        assert view.backgroundBrush().color().name() == palette["plate"]

    def test_title_axes_and_series_use_theme_colors(self, qapp):
        palette = tokens("dark")
        view = LiveChartView("电流曲线", palette["primary"], "A")

        assert view.chart().titleBrush().color().name() == palette["text"]
        assert view.axis_x.linePenColor().name() == palette["border"]
        assert view.axis_x.gridLineColor().name() == palette["border"]
        assert view.axis_x.labelsColor().name() == palette["text_dim"]
        assert view.axis_y.labelsColor().name() == palette["primary"]
        assert view.axis_y.gridLineColor().name() == palette["border"]
        assert view.series.color().name() == palette["primary"]


class TestLiveChartData:
    def test_initial_ranges_match_the_live_window(self, qapp):
        view = LiveChartView("电压曲线", "#e5534b", "V", y_range=(0.0, 20.0))

        assert (view.axis_x.min(), view.axis_x.max()) == (0.0, 99.0)
        assert (view.axis_y.min(), view.axis_y.max()) == (0.0, 20.0)
        assert view.auto_follow

    def test_replace_points_and_follow_latest_keep_global_indices(self, qapp):
        view = LiveChartView("电压曲线", "#e5534b", "V")
        points = [QPointF(4901 + offset, 10.0 + offset / 10) for offset in range(100)]

        view.replace_points(points)
        view.follow_latest(5000)

        assert view.series.count() == 100
        assert view.series.at(0).x() == 4901
        assert view.series.at(99).x() == 5000
        assert (view.axis_x.min(), view.axis_x.max()) == (4900.0, 5000.0)
        assert (view.axis_y.min(), view.axis_y.max()) == (0.0, 20.0)

    def test_append_point_preserves_existing_points_and_bounds_window(self, qapp):
        view = LiveChartView("电压曲线", "#e5534b", "V")
        checkpoints = {0, 1, 9, 98, 99, 100}

        for index in range(101):
            previous = [(point.x(), point.y()) for point in view.series.pointsVector()]
            value = float(index % 20)
            view.append_point(index, value)
            points = [(point.x(), point.y()) for point in view.series.pointsVector()]
            expected_previous = previous[1:] if len(previous) == view._window_size else previous

            assert points == expected_previous + [(float(index), value)]
            assert view.series.count() == min(index + 1, view._window_size)
            assert not view.series.pointsVisible()
            if index in checkpoints:
                assert points[0][0] == float(max(0, index - view._window_size + 1))
                assert points[-1] == (float(index), value)


class TestLiveChartTimeAxis:
    def test_time_axis_uses_clock_labels_and_full_three_minute_window(self, qapp):
        view = LiveChartView("电压曲线", "#e5534b", "V", time_axis=True, x_title="时间")

        assert isinstance(view.axis_x, QDateTimeAxis)
        assert view.axis_x.titleText() == "时间"
        assert view.axis_x.format() == "HH:mm:ss"
        lower, upper = view._axis_x_range()
        assert upper - lower == WINDOW_MS

    def test_append_prunes_points_older_than_three_minutes(self, qapp):
        view = LiveChartView("电压曲线", "#e5534b", "V", time_axis=True)

        view.append_point(BASE_TIME_MS - WINDOW_MS, 1.0)
        view.append_point(BASE_TIME_MS, 2.0)
        view.follow_latest(BASE_TIME_MS)

        assert [point.x() for point in view.series.pointsVector()] == [
            BASE_TIME_MS - WINDOW_MS,
            BASE_TIME_MS,
        ]

        view.append_point(BASE_TIME_MS + 1, 3.0)

        assert [point.x() for point in view.series.pointsVector()] == [
            BASE_TIME_MS,
            BASE_TIME_MS + 1,
        ]

    def test_sparse_sample_removes_the_previous_window(self, qapp):
        view = LiveChartView("电压曲线", "#e5534b", "V", time_axis=True)
        view.append_point(BASE_TIME_MS, 1.0)
        view.follow_latest(BASE_TIME_MS)

        view.append_point(BASE_TIME_MS + WINDOW_MS + 1, 2.0)
        view.follow_latest(BASE_TIME_MS + WINDOW_MS + 1)

        assert view.series.count() == 1
        assert view.series.at(0).x() == BASE_TIME_MS + WINDOW_MS + 1
        assert view._axis_x_range() == (
            BASE_TIME_MS + 1,
            BASE_TIME_MS + WINDOW_MS + 1,
        )

    def test_tooltip_shows_sampling_time_value_and_unit(self, qapp):
        view = prepared_time_chart(qapp)
        point = middle_sample(view)

        move_mouse(view, viewport_position(view, point))

        expected_time = QDateTime.fromMSecsSinceEpoch(int(point.x())).toString("HH:mm:ss")
        assert view.tooltip.isVisible()
        assert view.tooltip.text() == f"时间 {expected_time}\n{point.y():.2f} V"

    def test_time_axis_zoom_pauses_follow_and_double_click_restores_window(self, qapp):
        view = prepared_time_chart(qapp)
        point = middle_sample(view)

        send_wheel(view, point, Qt.KeyboardModifier.ControlModifier)

        assert view.axis_x.max().toMSecsSinceEpoch() - view.axis_x.min().toMSecsSinceEpoch() < WINDOW_MS
        assert (view.axis_y.min(), view.axis_y.max()) == (0.0, 20.0)
        assert not view.auto_follow

        double_click(view)

        assert view._axis_x_range() == (BASE_TIME_MS - WINDOW_MS, BASE_TIME_MS)
        assert (view.axis_y.min(), view.axis_y.max()) == (0.0, 20.0)
        assert view.auto_follow


class TestLiveChartZoom:
    def test_ctrl_wheel_zooms_only_x_around_pointer(self, qapp):
        view = prepared_chart(qapp)

        send_wheel(view, QPointF(25.0, 10.0), Qt.KeyboardModifier.ControlModifier)

        # viewport 坐标按像素取整，允许不到一个横向像素对应的数据偏差。
        assert (view.axis_x.min(), view.axis_x.max()) == pytest.approx(
            (4.166666666666664, 87.5), abs=0.02
        )
        assert (view.axis_y.min(), view.axis_y.max()) == (0.0, 20.0)
        assert not view.auto_follow

    def test_shift_wheel_zooms_only_y_around_pointer(self, qapp):
        view = prepared_chart(qapp)

        send_wheel(view, QPointF(25.0, 5.0), Qt.KeyboardModifier.ShiftModifier)

        assert (view.axis_x.min(), view.axis_x.max()) == (0.0, 100.0)
        assert (view.axis_y.min(), view.axis_y.max()) == pytest.approx((5.0 - 0.25 * (20.0 / 1.2), 5.0 + 0.75 * (20.0 / 1.2)))
        assert view.auto_follow

    def test_wheel_direction_and_control_priority(self, qapp):
        view = prepared_chart(qapp)
        both = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier

        send_wheel(view, QPointF(25.0, 5.0), both, delta=120)
        zoomed = (view.axis_x.min(), view.axis_x.max())
        send_wheel(view, QPointF(25.0, 5.0), both, delta=-120)

        assert (view.axis_x.min(), view.axis_x.max()) == pytest.approx((0.0, 99.0))
        assert zoomed[1] - zoomed[0] < 100.0
        assert (view.axis_y.min(), view.axis_y.max()) == (0.0, 20.0)

    def test_plain_wheel_and_outside_plot_leave_ranges_unchanged(self, qapp):
        view = prepared_chart(qapp)
        original = ((view.axis_x.min(), view.axis_x.max()), (view.axis_y.min(), view.axis_y.max()))

        send_wheel(view, QPointF(25.0, 5.0), Qt.KeyboardModifier.NoModifier)
        event = QWheelEvent(QPointF(1, 1), QPointF(1, 1), QPoint(0, 0), QPoint(0, 120), Qt.MouseButton.NoButton, Qt.KeyboardModifier.ControlModifier, Qt.ScrollPhase.NoScrollPhase, False)
        QApplication.sendEvent(view.viewport(), event)

        assert ((view.axis_x.min(), view.axis_x.max()), (view.axis_y.min(), view.axis_y.max())) == original

    def test_pixel_only_wheel_zooms_requested_axis(self, qapp):
        view = prepared_chart(qapp)
        original = ((view.axis_x.min(), view.axis_x.max()), (view.axis_y.min(), view.axis_y.max()))

        send_wheel(
            view,
            QPointF(25.0, 10.0),
            Qt.KeyboardModifier.ControlModifier,
            delta=0,
            pixel_delta=20,
        )

        ctrl_range = ((view.axis_x.min(), view.axis_x.max()), (view.axis_y.min(), view.axis_y.max()))
        assert ctrl_range[0][1] - ctrl_range[0][0] == pytest.approx(100.0 / 1.2)
        assert ctrl_range[1] == original[1]
        assert not view.auto_follow

        view.reset_view()
        send_wheel(
            view,
            QPointF(25.0, 5.0),
            Qt.KeyboardModifier.ShiftModifier,
            delta=0,
            pixel_delta=20,
        )

        shift_range = ((view.axis_x.min(), view.axis_x.max()), (view.axis_y.min(), view.axis_y.max()))
        assert shift_range[1][1] - shift_range[1][0] == pytest.approx(20.0 / 1.2)
        assert shift_range[0] == original[0]
        assert view.auto_follow

    def test_angle_delta_takes_priority_over_pixel_delta(self, qapp):
        view = prepared_chart(qapp)

        send_wheel(
            view,
            QPointF(25.0, 10.0),
            Qt.KeyboardModifier.ControlModifier,
            delta=120,
            pixel_delta=-20,
        )

        assert view.axis_x.max() - view.axis_x.min() == pytest.approx(100.0 / 1.2)

    def test_zero_wheel_delta_leaves_ranges_unchanged(self, qapp):
        view = prepared_chart(qapp)
        original = ((view.axis_x.min(), view.axis_x.max()), (view.axis_y.min(), view.axis_y.max()))

        send_wheel(view, QPointF(25.0, 5.0), Qt.KeyboardModifier.ControlModifier, delta=0)
        send_wheel(view, QPointF(25.0, 5.0), Qt.KeyboardModifier.ShiftModifier, delta=0)

        assert ((view.axis_x.min(), view.axis_x.max()), (view.axis_y.min(), view.axis_y.max())) == original
        assert view.auto_follow

    def test_repeated_zoom_stays_bounded_and_does_not_invert_axes(self, qapp):
        view = prepared_chart(qapp)
        for _ in range(100):
            send_wheel(view, QPointF(50.0, 10.0), Qt.KeyboardModifier.ControlModifier)
        for _ in range(100):
            send_wheel(view, QPointF(50.0, 10.0), Qt.KeyboardModifier.ShiftModifier)

        assert 2.0 <= view.axis_x.max() - view.axis_x.min() <= 99.0
        assert 0.0 <= view.axis_x.min() < view.axis_x.max() <= 99.0
        assert 0.4 <= view.axis_y.max() - view.axis_y.min() <= 20.0
        assert 0.0 <= view.axis_y.min() < view.axis_y.max() <= 20.0

    def test_left_drag_box_zooms_both_axes_and_pauses_follow(self, qapp):
        view = prepared_chart(qapp)

        drag_select(view, QPointF(25.0, 5.0), QPointF(75.0, 15.0))

        x_range, y_range = chart_ranges(view)
        assert x_range == pytest.approx((25.0, 75.0), abs=0.2)
        assert y_range == pytest.approx((5.0, 15.0), abs=0.2)
        assert not view.auto_follow
        assert not view._selection_band.isVisible()

    def test_box_selection_ignores_invalid_or_disabled_drag(self, qapp):
        view = prepared_chart(qapp)
        original = chart_ranges(view)

        drag_select(view, QPointF(25.0, 10.0), QPointF(25.01, 10.01))
        assert chart_ranges(view) == original

        drag_positions(view, QPointF(1.0, 1.0), QPointF(100.0, 100.0))
        assert chart_ranges(view) == original

        view.setEnabled(False)
        drag_select(view, QPointF(25.0, 5.0), QPointF(75.0, 15.0))
        assert chart_ranges(view) == original

        view.setEnabled(True)
        view.replace_points([])
        drag_select(view, QPointF(25.0, 5.0), QPointF(75.0, 15.0))
        assert chart_ranges(view) == original

    def test_box_selection_is_independent_and_resettable(self, qapp):
        voltage = prepared_chart(qapp, title="电压", color="#e5534b", unit="V")
        current = prepared_chart(qapp, title="电流", color="#4b9fea", unit="A")
        current_range = chart_ranges(current)

        drag_select(voltage, QPointF(25.0, 5.0), QPointF(75.0, 15.0))

        assert chart_ranges(current) == current_range
        assert current.auto_follow
        double_click(voltage)
        assert chart_ranges(voltage) == ((0.0, 100.0), (0.0, 20.0))
        assert voltage.auto_follow

    def test_box_selection_hides_tooltip_and_keeps_follow_paused(self, qapp):
        view = prepared_chart(qapp)
        move_mouse(view, viewport_position(view, QPointF(42.0, 10.0)))
        assert view.tooltip.isVisible()

        start = viewport_position(view, QPointF(25.0, 5.0))
        press = QMouseEvent(
            QEvent.Type.MouseButtonPress,
            start,
            start,
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        QApplication.sendEvent(view.viewport(), press)
        assert not view.tooltip.isVisible()
        assert view._selection_band.isVisible()

        end = viewport_position(view, QPointF(75.0, 15.0))
        move = QMouseEvent(
            QEvent.Type.MouseMove,
            end,
            end,
            Qt.MouseButton.NoButton,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        QApplication.sendEvent(view.viewport(), move)
        release = QMouseEvent(
            QEvent.Type.MouseButtonRelease,
            end,
            end,
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
        )
        QApplication.sendEvent(view.viewport(), release)
        selected_range = chart_ranges(view)[0]

        for index in range(100, 200):
            view.append_point(index, 10.0)
        view.follow_latest(199)

        assert chart_ranges(view)[0] == selected_range
        assert not view.auto_follow
        assert view.series.at(0).x() == 100.0
        assert view.series.at(99).x() == 199.0


class TestLiveChartViewport:
    def test_chart_item_offset_keeps_viewport_anchor(self, qapp):
        view = prepared_chart(qapp)
        chart = view.chart()
        chart.setPos(QPointF(37.0, 19.0))
        qapp.processEvents()
        target = QPointF(25.0, 10.0)
        position = viewport_position(view, target)

        value = view._value_at(position)

        assert value is not None
        assert (value.x(), value.y()) == pytest.approx((target.x(), target.y()), abs=0.1)
        original = ((view.axis_x.min(), view.axis_x.max()), (view.axis_y.min(), view.axis_y.max()))
        send_wheel(view, target, Qt.KeyboardModifier.ControlModifier)
        assert view.axis_x.max() - view.axis_x.min() < original[0][1] - original[0][0]
        assert (view.axis_y.min(), view.axis_y.max()) == original[1]

    def test_charts_zoom_independently(self, qapp):
        voltage = prepared_chart(qapp, title="电压", color="#e5534b", unit="V")
        current = prepared_chart(qapp, title="电流", color="#4b9fea", unit="A")
        current_range = ((current.axis_x.min(), current.axis_x.max()), (current.axis_y.min(), current.axis_y.max()))

        send_wheel(voltage, QPointF(25.0, 5.0), Qt.KeyboardModifier.ControlModifier)
        send_wheel(voltage, QPointF(25.0, 5.0), Qt.KeyboardModifier.ShiftModifier)

        assert ((current.axis_x.min(), current.axis_x.max()), (current.axis_y.min(), current.axis_y.max())) == current_range
        assert current.auto_follow

    def test_x_zoom_pauses_follow_but_keeps_updating_points(self, qapp):
        view = prepared_chart(qapp)
        send_wheel(view, QPointF(25.0, 10.0), Qt.KeyboardModifier.ControlModifier)
        viewport = (view.axis_x.min(), view.axis_x.max())

        for index in range(100, 200):
            view.append_point(index, 10.0)
        view.follow_latest(199)

        assert (view.axis_x.min(), view.axis_x.max()) == viewport
        assert view.series.count() == 100
        assert view.series.at(0).x() == 100
        assert view.series.at(99).x() == 199

    def test_y_zoom_preserves_x_follow(self, qapp):
        view = prepared_chart(qapp)
        send_wheel(view, QPointF(25.0, 5.0), Qt.KeyboardModifier.ShiftModifier)
        y_range = (view.axis_y.min(), view.axis_y.max())

        for index in range(100, 200):
            view.append_point(index, 10.0)
        view.follow_latest(199)

        assert (view.axis_y.min(), view.axis_y.max()) == y_range
        assert (view.axis_x.min(), view.axis_x.max()) == (99.0, 199.0)
        assert view.auto_follow

    def test_double_click_resets_both_axes_and_resumes_follow(self, qapp):
        view = prepared_chart(qapp)
        send_wheel(view, QPointF(25.0, 5.0), Qt.KeyboardModifier.ControlModifier)
        send_wheel(view, QPointF(25.0, 5.0), Qt.KeyboardModifier.ShiftModifier)

        double_click(view)

        assert (view.axis_x.min(), view.axis_x.max()) == (0.0, 100.0)
        assert (view.axis_y.min(), view.axis_y.max()) == (0.0, 20.0)
        assert view.auto_follow
        for index in range(100, 300):
            view.append_point(index, 10.0)
            view.follow_latest(index)
        assert (view.axis_x.min(), view.axis_x.max()) == (199.0, 299.0)
        assert view.series.at(0).x() == 200.0
        assert view.series.at(99).x() == 299.0


class TestLiveChartTooltip:
    def test_appending_point_hides_stale_tooltip(self, qapp):
        view = prepared_chart(qapp)
        move_mouse(view, viewport_position(view, QPointF(42.0, 10.0)))
        assert view.tooltip.isVisible()

        view.append_point(100, 11.0)

        assert not view.tooltip.isVisible()
        assert view.series.count() == 100
        assert view.series.at(0).x() == 1.0
        assert view.series.at(99).x() == 100.0

    def test_near_sample_shows_index_value_and_unit(self, qapp):
        view = prepared_chart(qapp)
        position = viewport_position(view, QPointF(42.0, 10.0)) + QPointF(2.0, 0.0)

        move_mouse(view, position)

        assert view.tooltip.isVisible()
        assert view.tooltip.text() == "采样点 42\n10.00 V"
        assert view.tooltip.styleSheet().find(tokens("dark")["surface"]) >= 0

    def test_chart_item_offset_keeps_tooltip_hit_and_viewport_position(self, qapp):
        view = prepared_chart(qapp)
        view.resize(700, 400)
        view.chart().setPos(QPointF(37.0, 19.0))
        qapp.processEvents()
        position = viewport_position(view, QPointF(42.0, 10.0)) + QPointF(2.0, 0.0)

        move_mouse(view, position)

        assert view.tooltip.isVisible()
        assert view.tooltip.text() == "采样点 42\n10.00 V"
        assert view.tooltip.x() >= 0
        assert view.tooltip.y() >= 0
        assert view.tooltip.x() + view.tooltip.width() <= view.viewport().width()
        assert view.tooltip.y() + view.tooltip.height() <= view.viewport().height()

    def test_far_from_samples_hides_tooltip(self, qapp):
        view = prepared_chart(qapp)
        point = viewport_position(view, QPointF(42.0, 10.0))
        move_mouse(view, point)
        assert view.tooltip.isVisible()

        move_mouse(view, point + QPointF(30.0, 30.0))

        assert not view.tooltip.isVisible()

    def test_leaving_plot_hides_tooltip(self, qapp):
        view = prepared_chart(qapp)
        move_mouse(view, viewport_position(view, QPointF(42.0, 10.0)))
        assert view.tooltip.isVisible()

        move_mouse(view, QPointF(1.0, 1.0))

        assert not view.tooltip.isVisible()

    def test_data_replacement_and_disable_hide_tooltip(self, qapp):
        view = prepared_chart(qapp)
        move_mouse(view, viewport_position(view, QPointF(42.0, 10.0)))
        assert view.tooltip.isVisible()

        view.replace_points([QPointF(index, 10.0) for index in range(100)])
        assert not view.tooltip.isVisible()
        move_mouse(view, viewport_position(view, QPointF(42.0, 10.0)))
        assert view.tooltip.isVisible()

        view.setEnabled(False)
        assert not view.tooltip.isVisible()
        ranges = ((view.axis_x.min(), view.axis_x.max()), (view.axis_y.min(), view.axis_y.max()))
        move_mouse(view, viewport_position(view, QPointF(42.0, 10.0)))
        send_wheel(view, QPointF(42.0, 10.0), Qt.KeyboardModifier.ControlModifier)
        assert not view.tooltip.isVisible()
        assert ((view.axis_x.min(), view.axis_x.max()), (view.axis_y.min(), view.axis_y.max())) == ranges


class TestRollingWindow:
    @pytest.fixture(autouse=True)
    def enable_waveform(self, window):
        window.ui.groupBox_8.setChecked(True)

    def test_sampling_appends_without_replacing_series(self, window, monkeypatch):
        def reject_replacement(*args):
            pytest.fail("实时采样不得整段替换曲线")

        monkeypatch.setattr(window.voltage_chart_view, "replace_points", reject_replacement)
        monkeypatch.setattr(window.current_chart_view, "replace_points", reject_replacement)

        feed_samples(window, 101)

        for view, data, timestamps, count in (
            (window.voltage_chart_view, window.voltage_data, window.voltage_timestamps, window.voltage_data_count),
            (window.current_chart_view, window.current_data, window.current_timestamps, window.current_data_count),
        ):
            points = [(point.x(), point.y()) for point in view.series.pointsVector()]
            assert count == 101
            assert data == [point[1] for point in points]
            assert timestamps == [point[0] for point in points]
            assert len(points) == 101
            assert points[0][0] == BASE_TIME_MS
            assert points[-1][0] == BASE_TIME_MS + 100 * SAMPLE_INTERVAL_MS
            assert view._axis_x_range() == (
                points[-1][0] - WINDOW_MS,
                points[-1][0],
            )

    def test_series_stays_bounded_after_a_long_run(self, window):
        feed_samples(window, 5000)

        assert window.voltage_series.count() == 361
        assert window.current_series.count() == 361
        cutoff = BASE_TIME_MS + 4999 * SAMPLE_INTERVAL_MS - WINDOW_MS
        assert window.voltage_timestamps[0] == cutoff
        assert window.current_timestamps[0] == cutoff

    def test_window_slides_instead_of_growing(self, window):
        feed_samples(window, 5000)

        x_min, x_max = window.voltage_chart_view._axis_x_range()

        assert x_max - x_min == WINDOW_MS
        assert x_min > BASE_TIME_MS

    def test_newest_point_is_kept(self, window):
        feed_samples(window, 500)

        points = window.voltage_series.pointsVector()

        assert points[-1].y() == pytest.approx(10.0 + 499 / 100.0)
        assert points[0].y() == pytest.approx(10.0 + 139 / 100.0)

    def test_sparse_sampling_clears_the_old_window(self, window):
        window.update_voltage(10.0, sampled_at_ms=BASE_TIME_MS)
        window.update_current(1.0, sampled_at_ms=BASE_TIME_MS)
        window.update_voltage(11.0, sampled_at_ms=BASE_TIME_MS + WINDOW_MS + 1)
        window.update_current(1.1, sampled_at_ms=BASE_TIME_MS + WINDOW_MS + 1)

        assert window.voltage_data == [11.0]
        assert window.current_data == [1.1]
        assert window.voltage_series.count() == 1
        assert window.current_series.count() == 1
        assert window.voltage_chart_view._axis_x_range() == (
            BASE_TIME_MS + 1,
            BASE_TIME_MS + WINDOW_MS + 1,
        )

    def test_explicit_timestamp_is_shared_by_both_curves(self, window):
        window.update_voltage(12.0, sampled_at_ms=BASE_TIME_MS)
        window.update_current(1.2, sampled_at_ms=BASE_TIME_MS)

        assert window.voltage_series.at(0).x() == BASE_TIME_MS
        assert window.current_series.at(0).x() == BASE_TIME_MS
        assert window.voltage_timestamps == [BASE_TIME_MS]
        assert window.current_timestamps == [BASE_TIME_MS]


class TestWaveformDisplayToggle:
    def test_default_unchecked_disables_charts_but_keeps_toggle_enabled(self, window):
        assert not window.ui.groupBox_8.isChecked()
        assert window.ui.groupBox_8.isEnabled()
        assert not window.voltage_chart_view.isEnabled()
        assert not window.current_chart_view.isEnabled()

    def test_unchecked_ignores_samples_but_updates_readouts(self, window):
        before = chart_snapshot(window)

        window.update_voltage(12.34)
        window.update_current(1.23)

        assert chart_snapshot(window) == before
        assert window.ui.volatage_label.text() == "12.34 V"
        assert window.ui.current_label.text() == "1.23 A"
        assert window.floating_window.ui.voltage_label.text() == "12.34 V"
        assert window.floating_window.ui.current_label.text() == "1.23 A"

    def test_pause_keeps_snapshot_and_resume_skips_hidden_samples(self, window):
        window.ui.groupBox_8.setChecked(True)
        window.update_voltage(10.0)
        window.update_current(1.0)
        before = chart_snapshot(window)

        window.ui.groupBox_8.setChecked(False)
        assert not window.voltage_chart_view.isEnabled()
        assert not window.current_chart_view.isEnabled()

        window.update_voltage(20.0)
        window.update_current(2.0)
        window.update_voltage(30.0)
        window.update_current(3.0)

        assert chart_snapshot(window) == before
        assert window.ui.volatage_label.text() == "30.00 V"
        assert window.ui.current_label.text() == "3.00 A"

        window.ui.groupBox_8.setChecked(True)
        assert window.voltage_chart_view.isEnabled()
        assert window.current_chart_view.isEnabled()
        assert chart_snapshot(window) == before

        window.update_voltage(11.0)
        window.update_current(1.5)

        assert window.voltage_data_count == 2
        assert window.current_data_count == 2
        assert window.voltage_data == [10.0, 11.0]
        assert window.current_data == [1.0, 1.5]
        voltage_points = window.voltage_series.pointsVector()
        current_points = window.current_series.pointsVector()
        assert [point.y() for point in voltage_points] == [10.0, 11.0]
        assert [point.y() for point in current_points] == [1.0, 1.5]


class TestMainWindowChartInteraction:
    def test_main_window_uses_live_views_without_legacy_tooltips(self, window):
        assert isinstance(window.voltage_chart_view, LiveChartView)
        assert isinstance(window.current_chart_view, LiveChartView)
        assert window.voltage_chart is window.voltage_chart_view.chart()
        assert window.voltage_series is window.voltage_chart_view.series
        assert window.current_axis_x is window.current_chart_view.axis_x
        assert isinstance(window.voltage_axis_x, QDateTimeAxis)
        assert isinstance(window.current_axis_x, QDateTimeAxis)
        assert window.voltage_axis_x.titleText() == "时间"
        assert window.current_axis_x.titleText() == "时间"
        assert not hasattr(window, "voltage_tooltip_label")
        assert not hasattr(window, "current_tooltip_label")

    def test_both_live_charts_zoom_from_main_window_layout(self, qapp, window):
        window.ui.tabWidget.setCurrentWidget(window.ui.tab_wave)
        window.ui.groupBox_8.setChecked(True)
        window.show()
        feed_samples(window, 250)
        qapp.processEvents()

        for view in (window.voltage_chart_view, window.current_chart_view):
            original = chart_ranges(view)
            target = middle_sample(view)

            send_wheel(view, target, Qt.KeyboardModifier.ControlModifier)

            assert view.axis_x.max().toMSecsSinceEpoch() - view.axis_x.min().toMSecsSinceEpoch() < original[0][1] - original[0][0]
            assert (view.axis_y.min(), view.axis_y.max()) == original[1]
            assert not view.auto_follow

            view.reset_view()
            send_wheel(view, target, Qt.KeyboardModifier.ShiftModifier)

            assert view.axis_y.max() - view.axis_y.min() < original[1][1] - original[1][0]
            assert view._axis_x_range() == original[0]
            assert view.auto_follow

    def test_both_live_charts_box_zoom_from_main_window_layout(self, qapp, window):
        window.ui.tabWidget.setCurrentWidget(window.ui.tab_wave)
        window.ui.groupBox_8.setChecked(True)
        window.show()
        feed_samples(window, 250)
        qapp.processEvents()

        for view in (window.voltage_chart_view, window.current_chart_view):
            original = chart_ranges(view)
            x_min, x_max = original[0]
            x_span = x_max - x_min
            start_x = x_min + x_span * 0.55
            end_x = x_min + x_span * 0.65

            drag_select(view, QPointF(start_x, 1.0), QPointF(end_x, 4.0))

            x_range, y_range = chart_ranges(view)
            assert x_range == pytest.approx((start_x, end_x), abs=1000.0)
            assert y_range == pytest.approx((1.0, 4.0), abs=0.3)
            assert not view.auto_follow
            assert x_range != original[0]
            assert y_range != original[1]

    def test_interactions_preserve_readouts_counts_and_bounded_curves(self, qapp, window):
        window.ui.tabWidget.setCurrentWidget(window.ui.tab_wave)
        window.ui.groupBox_8.setChecked(True)
        window.show()
        feed_samples(window, 250)
        qapp.processEvents()
        readouts = (
            window.ui.volatage_label.text(),
            window.ui.current_label.text(),
            window.floating_window.ui.voltage_label.text(),
            window.floating_window.ui.current_label.text(),
        )
        counts = (window.voltage_data_count, window.current_data_count)
        view = window.voltage_chart_view
        target = middle_sample(view)

        send_wheel(view, target, Qt.KeyboardModifier.ControlModifier)
        send_wheel(view, target, Qt.KeyboardModifier.ShiftModifier)
        move_mouse(view, viewport_position(view, target))

        assert view.tooltip.isVisible()
        assert readouts == (
            window.ui.volatage_label.text(),
            window.ui.current_label.text(),
            window.floating_window.ui.voltage_label.text(),
            window.floating_window.ui.current_label.text(),
        )
        assert counts == (window.voltage_data_count, window.current_data_count)
        assert window.voltage_series.count() == 250
        assert window.current_series.count() == 250

        viewport = view._axis_x_range()
        feed_samples(window, 20, start_ms=BASE_TIME_MS + 250 * SAMPLE_INTERVAL_MS)
        assert view._axis_x_range() == viewport
        assert not view.tooltip.isVisible()
        assert window.voltage_series.count() == 270
        assert window.current_series.count() == 270

        double_click(view)

        latest = BASE_TIME_MS + 269 * SAMPLE_INTERVAL_MS
        assert view.auto_follow
        assert not view.tooltip.isVisible()
        assert view._axis_x_range() == (latest - WINDOW_MS, latest)
        assert (view.axis_y.min(), view.axis_y.max()) == (0.0, 20.0)
        assert window.voltage_data_count == 270
        assert window.current_data_count == 270


class TestStaleReadoutIndicator:
    def test_status_bar_and_floating_window_show_the_break(self, window):
        window.update_voltage(12.34)
        window.update_current(1.23)

        window.update_sampling_error("TimeoutError: ")

        assert "TimeoutError" in window.ui.statusbar.currentMessage()
        assert window.floating_window.ui.voltage_label.text() == "-- V"
        assert window.floating_window.ui.current_label.text() == "-- A"

    def test_readouts_come_back_with_the_first_success(self, window):
        window.update_output_state(True)
        window.update_voltage(12.34)
        window.update_current(1.23)
        window.update_sampling_error("TimeoutError: ")

        window.update_sampling_error(None)

        assert window.floating_window.ui.voltage_label.text() == "12.34 V"
        assert window.floating_window.ui.current_label.text() == "1.23 A"
        assert window.floating_window.ui.output_status_label.text() == "ON"
        assert window.ui.statusbar.currentMessage() == ""

    def test_a_late_sample_does_not_mask_the_break(self, window):
        window.update_output_state(True)
        window.update_voltage(12.34)
        window.update_current(1.23)
        window.update_sampling_error("TimeoutError: ")

        window.update_voltage(11.0)
        window.update_current(0.42)

        floating = window.floating_window
        assert floating.ui.voltage_label.text() == "-- V"
        assert floating.ui.current_label.text() == "-- A"
        assert floating.ui.output_status_label.text() == "ON"

        window.update_sampling_error(None)

        assert floating.ui.voltage_label.text() == "11.00 V"
        assert floating.ui.current_label.text() == "0.42 A"
        assert floating.ui.output_status_label.text() == "ON"
