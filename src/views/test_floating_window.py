"""悬浮窗卡片布局与状态回归。"""
import ctypes
import math
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QEnterEvent, QImage, QMouseEvent, QPalette
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QApplication, QGroupBox, QWidget

from views.floating_window import DEFAULT_SIZE, FloatingWindow
from views.theme import build_palette, build_qss, tokens


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    app.setStyle("Fusion")
    app.setPalette(build_palette("dark"))
    app.setStyleSheet(build_qss("dark"))
    return app


@pytest.fixture
def window(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(
        "views.window_geometry.geometry_file_path",
        lambda *a, **k: tmp_path / "window_geometry.json",
    )
    win = FloatingWindow()
    win.show()
    qapp.processEvents()
    yield win
    win.close()


def test_semantic_labels_and_units_are_visible(window):
    assert window.ui.output_caption.text() == "输出"
    assert window.ui.voltage_caption.text() == "电压"
    assert window.ui.current_caption.text() == "电流"
    assert window.ui.output_status_label.text() == "未知"
    assert window.ui.voltage_label.text() == "12.00 V"
    assert window.ui.current_label.text() == "0.00 A"
    assert window.ui.voltage_label.toolTip() == "当前电压"
    assert window.ui.current_label.toolTip() == "当前电流"


def test_default_card_is_fixed_and_has_no_group_box_geometry(window):
    assert window.size() == DEFAULT_SIZE
    assert window.minimumSize() == DEFAULT_SIZE
    assert window.maximumSize() == DEFAULT_SIZE
    assert not window.findChildren(QGroupBox)
    margins = window._central_widget.layout().contentsMargins()
    assert (margins.left(), margins.top(), margins.right(), margins.bottom()) == (
        14, 10, 14, 10,
    )


def test_readout_and_status_fonts_are_set_in_python(window):
    assert window.ui.voltage_caption.font().pointSize() == 10
    assert window.ui.current_caption.font().pointSize() == 10
    assert window.ui.output_status_label.font().pointSize() == 10
    assert window.ui.voltage_label.font().pointSize() == 30
    assert window.ui.current_label.font().pointSize() == 30
    assert window.ui.voltage_label.font().bold()
    assert window.ui.current_label.font().bold()


def test_all_card_controls_fit_inside_the_central_widget(window):
    card = window._central_widget
    for label in (
        window.ui.output_caption,
        window.ui.output_status_label,
        window.ui.readout_separator,
        window.ui.voltage_caption,
        window.ui.voltage_label,
        window.ui.current_caption,
        window.ui.current_label,
    ):
        assert card.rect().contains(label.geometry()), label.objectName()


def test_opacity_default_hover_cap_and_user_setting(window):
    assert window.windowOpacity() == pytest.approx(0.92, abs=0.003)

    enter = QEnterEvent(QPointF(10, 10), QPointF(10, 10), QPointF(10, 10))
    window.enterEvent(enter)
    assert window.windowOpacity() == pytest.approx(1.0)
    window.leaveEvent(QEvent(QEvent.Type.Leave))
    assert window.windowOpacity() == pytest.approx(0.92, abs=0.003)

    window.update_transparency(95)
    enter = QEnterEvent(QPointF(10, 10), QPointF(10, 10), QPointF(10, 10))
    window.enterEvent(enter)
    assert window.windowOpacity() == pytest.approx(1.0)
    window.leaveEvent(QEvent(QEvent.Type.Leave))
    assert window.windowOpacity() == pytest.approx(0.95, abs=0.003)

    window.update_transparency(-10)
    assert window.windowOpacity() == pytest.approx(0.0)
    window.update_transparency(110)
    assert window.windowOpacity() == pytest.approx(1.0)


def test_window_flags_drag_double_click_and_icon_are_preserved(window, qapp):
    assert window.windowFlags() & Qt.WindowType.FramelessWindowHint
    assert window.windowFlags() & Qt.WindowType.WindowStaysOnTopHint
    assert not window.windowIcon().isNull()

    window.move(100, 100)
    qapp.processEvents()
    local = QPointF(20, 20)
    global_pos = QPointF(120, 120)
    press = QMouseEvent(
        QEvent.Type.MouseButtonPress, local, global_pos,
        Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    move = QMouseEvent(
        QEvent.Type.MouseMove, QPointF(40, 45), QPointF(140, 145),
        Qt.MouseButton.NoButton, Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    release = QMouseEvent(
        QEvent.Type.MouseButtonRelease, QPointF(40, 45), QPointF(140, 145),
        Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
    )
    QApplication.sendEvent(window, press)
    QApplication.sendEvent(window, move)
    QApplication.sendEvent(window, release)
    assert window.pos() == QPoint(120, 125)
    assert window._drag_pos is None

    double_click = QMouseEvent(
        QEvent.Type.MouseButtonDblClick, local, global_pos,
        Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    spy = QSignalSpy(window.doubleClicked)
    output_spy = QSignalSpy(window.request_output_toggle)
    QApplication.sendEvent(window, double_click)
    assert spy.count() == 1
    assert output_spy.count() == 0


@pytest.mark.skipif(
    sys.platform != "win32" or os.environ.get("QT_QPA_PLATFORM") == "offscreen",
    reason="requires the native Windows platform",
)
def test_native_topmost_flag_survives_activation(window, qapp):
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.GetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int]
    user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t

    def exstyle():
        return user32.GetWindowLongPtrW(int(window.winId()), -20)

    assert exstyle() & 0x8
    other = QWidget()
    try:
        other.show()
        other.activateWindow()
        qapp.processEvents()
        assert not window.isActiveWindow()

        window.activateWindow()
        QTest.qWait(100)
        assert window.isActiveWindow()
        assert exstyle() & 0x8
    finally:
        other.close()


def test_output_state_updates_without_replacing_readouts(window, qapp):
    window.update_values(12.34, 0.42)
    for value, text, state, color in (
        (True, "ON", "on", "success"),
        (False, "OFF", "off", "text_dim"),
        (None, "未知", "unknown", "danger"),
        (True, "ON", "on", "success"),
    ):
        window.update_output_state(value)
        qapp.processEvents()
        status = window.ui.output_status_label
        assert status.text() == text
        assert status.property("outputState") == state
        assert status.palette().color(QPalette.ColorRole.WindowText).name() == (
            tokens("dark")[color]
        )
        assert window.ui.voltage_label.text() == "12.34 V"
        assert window.ui.current_label.text() == "0.42 A"

    window.update_output_state(False)
    window.update_current(0.42)
    assert window.ui.output_status_label.text() == "OFF"
    assert window.ui.current_label.text() == "0.42 A"


def test_long_readouts_and_status_fit_without_overlap(window, qapp):
    window.update_values(99.99, 9.99)
    qapp.processEvents()
    labels = (
        window.ui.voltage_caption,
        window.ui.voltage_label,
        window.ui.current_caption,
        window.ui.current_label,
        window.ui.output_caption,
        window.ui.output_status_label,
    )
    for label in labels:
        # offscreen 字体回退会把每个字符画成等宽方块，字宽不能代表 Windows 实际排版。
        if qapp.platformName() != "offscreen":
            assert label.sizeHint().width() <= label.width(), label.objectName()
        assert window._central_widget.rect().contains(label.geometry()), label.objectName()
    assert not window.ui.voltage_label.geometry().intersects(
        window.ui.current_label.geometry()
    )


@pytest.mark.parametrize(
    ("name", "state", "text"),
    (("normal", None, "未知"), ("on", True, "ON"),
     ("off", False, "OFF"), ("unknown", None, "未知")),
)
def test_states_render_with_transparent_window_corners(window, qapp, name, state, text):
    if name != "normal":
        window.update_output_state(state)
        assert window.ui.output_status_label.text() == text
    window.update_values(99.99, 9.99)
    qapp.processEvents()

    image = window.grab().toImage().convertToFormat(QImage.Format.Format_ARGB32)
    ratio = window.devicePixelRatio()
    assert image.width() == math.ceil(DEFAULT_SIZE.width() * ratio)
    assert image.height() == math.ceil(DEFAULT_SIZE.height() * ratio)
    width, height = image.width(), image.height()
    for corner in ((0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1)):
        assert image.pixelColor(*corner).alpha() == 0, corner
    assert image.pixelColor(width // 2, height // 2).alpha() > 0

    screenshot_dir = os.environ.get("FLOATING_SCREENSHOT_DIR")
    if screenshot_dir:
        path = os.path.join(screenshot_dir, f"{name}.png")
        assert image.save(path), path

        window.update_stale(True)
        qapp.processEvents()
        assert window.ui.voltage_label.text() == "-- V"
        assert window.ui.current_label.text() == "-- A"
        stale = window.grab().toImage().convertToFormat(QImage.Format.Format_ARGB32)
        assert stale.save(os.path.join(screenshot_dir, "stale.png"))
