import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QMargins, Qt
from PySide6.QtWidgets import QApplication, QSizePolicy

from . import floating_settings as fs
from .main_window import MainWindow


class StubPresenter:
    def get_available_ports(self):
        return [], 0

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

    def set_recording_enabled(self, enabled):
        return True

    def recording_status(self):
        return {}

    def stop_recording(self):
        pass


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def window(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(
        "views.window_geometry.geometry_file_path",
        lambda *args, **kwargs: tmp_path / "window_geometry.json",
    )
    monkeypatch.setattr(
        "views.floating_settings.settings_file_path",
        lambda *args, **kwargs: tmp_path / "floating_window.json",
    )
    monkeypatch.setattr(
        "views.main_window.load_floating_settings",
        lambda *args, **kwargs: fs.load_settings(tmp_path / "floating_window.json"),
    )
    monkeypatch.setattr(
        "views.main_window.save_floating_settings",
        lambda settings, *args, **kwargs: fs.save_settings(settings, tmp_path / "floating_window.json"),
    )
    win = MainWindow(StubPresenter())
    win.resize(591, 622)
    win.show()
    qapp.processEvents()
    yield win
    win.floating_window.close()
    win.close()


def test_main_window_tab_order_and_about_last(window):
    tabs = window.ui.tabWidget
    assert [tabs.widget(i).objectName() for i in range(tabs.count())] == [
        "tab_control",
        "tab_wave",
        "tab_client",
        "tab_floating",
        "tab_record",
        "tab_about",
    ]
    assert tabs.indexOf(window.ui.tab_about) == tabs.count() - 1


def test_every_tab_keeps_text_and_icon(window):
    tabs = window.ui.tabWidget
    assert [tabs.tabText(i) for i in range(tabs.count())] == [
        "控制面板",
        "波形",
        "客户端",
        "悬浮窗",
        "记录",
        "关于",
    ]
    for index in range(tabs.count()):
        assert not tabs.tabIcon(index).isNull()


def test_non_control_outer_layouts_share_rhythm(window):
    layouts = [
        window.ui.verticalLayout_7,
        window.ui.verticalLayout_client,
        window.ui.verticalLayout_8,
        window.record_panel.layout(),
    ]
    for layout in layouts:
        assert layout.contentsMargins() == QMargins(12, 12, 12, 12)
        assert layout.spacing() == 8


def test_client_groups_are_managed_by_parent_layout(window):
    layout = window.ui.verticalLayout_client
    assert layout.indexOf(window.ui.groupBox_10) == 0
    assert layout.indexOf(window.ui.groupBox_9) == 1
    assert layout.stretch(0) == 0
    assert layout.stretch(1) == 1


def _resize_window(window, qapp, width, height):
    window.ui.tabWidget.setCurrentWidget(window.ui.tab_client)
    window.resize(width, height)
    qapp.processEvents()
    qapp.processEvents()


def test_client_layout_fits_default_window(window, qapp):
    _resize_window(window, qapp, 591, 622)
    page = window.ui.tab_client
    manage = window.ui.groupBox_10
    clients = window.ui.groupBox_9
    assert page.rect().contains(manage.geometry())
    assert page.rect().contains(clients.geometry())
    assert manage.geometry().bottom() <= clients.geometry().top()
    assert clients.height() > 0
    assert window.access_panel.revoke_button.isVisible()
    assert window.access_panel.client_list.isVisible()


def test_client_list_grows_with_window(window, qapp):
    _resize_window(window, qapp, 591, 622)
    default_height = window.ui.groupBox_9.height()
    _resize_window(window, qapp, 1000, 700)
    enlarged_height = window.ui.groupBox_9.height()
    assert enlarged_height > default_height
    page = window.ui.tab_client
    assert page.rect().contains(window.ui.groupBox_10.geometry())
    assert page.rect().contains(window.ui.groupBox_9.geometry())
    assert window.ui.groupBox_10.geometry().bottom() <= window.ui.groupBox_9.geometry().top()
    assert window.access_panel.revoke_button.isVisible()
    assert window.access_panel.client_list.isVisible()


def test_wave_charts_share_space_and_grow_with_window(window, qapp):
    tabs = window.ui.tabWidget
    tabs.setCurrentWidget(window.ui.tab_wave)
    window.resize(591, 622)
    qapp.processEvents()
    qapp.processEvents()

    group = window.ui.groupBox_8
    layout = group.layout()
    voltage = window.voltage_chart_view
    current = window.current_chart_view
    assert not group.isChecked()
    assert window.ui.verticalLayout_7.stretch(0) == 1
    assert layout.count() == 2
    assert layout.stretch(0) == layout.stretch(1) == 1
    for chart_view in (voltage, current):
        assert chart_view.sizePolicy().horizontalPolicy() == QSizePolicy.Policy.Expanding
        assert chart_view.sizePolicy().verticalPolicy() == QSizePolicy.Policy.Expanding
        assert chart_view.isVisible()
        assert chart_view.height() > 0
    assert abs(voltage.height() - current.height()) <= 2
    default_group_height = group.height()
    default_voltage_height = voltage.height()
    default_current_height = current.height()

    window.resize(1000, 700)
    qapp.processEvents()
    qapp.processEvents()
    assert group.height() > default_group_height
    assert voltage.height() > default_voltage_height
    assert current.height() > default_current_height
    assert abs(voltage.height() - current.height()) <= 2
    assert window.ui.tab_wave.rect().contains(group.geometry())


def test_floating_settings_exposes_only_opacity_control(window, qapp):
    tabs = window.ui.tabWidget
    tabs.setCurrentWidget(window.ui.tab_floating)
    group = window.ui.groupBox_5
    assert group.isCheckable()
    assert group.title() == "显示悬浮窗"
    # 默认显示：勾选框同时是显示开关，未勾选时透明度控件一起禁用。
    assert group.isChecked()
    assert window.ui.formLayout_8.contentsMargins() == QMargins(8, 8, 8, 8)
    assert window.ui.formLayout_8.spacing() == 8

    # 字体 / 颜色 / 背景色等死控件已从界面移除。
    for removed in ("groupBox_6", "groupBox_7", "pushButton_4", "pushButton_5",
                    "pushButton_6", "pushButton_7", "pushButton_8", "label_18"):
        assert not hasattr(window.ui, removed), removed

    slider = window.ui.opacity_slider
    assert slider.orientation() == Qt.Orientation.Horizontal
    assert slider.minimum() == 10
    assert slider.maximum() == 100
    assert window.ui.opacity_value_label.text().endswith("%")
    assert window.ui.horizontalLayout_opacity.count() == 2

    for width, height in ((591, 622), (1000, 700)):
        window.resize(width, height)
        qapp.processEvents()
        qapp.processEvents()
        for widget in (window.ui.label_17, slider, window.ui.opacity_value_label):
            assert group.rect().contains(widget.geometry())
        assert slider.width() > window.ui.opacity_value_label.width()

    group.setChecked(False)
    assert not group.isChecked()
    group.setChecked(True)
    assert group.isChecked()


def _open_record_page(window, qapp, width, height):
    window.ui.tabWidget.setCurrentWidget(window.record_panel)
    window.resize(width, height)
    qapp.processEvents()
    qapp.processEvents()


def test_record_splitter_fits_default_window_on_first_show(window, qapp):
    _open_record_page(window, qapp, 591, 622)
    splitter = window.record_panel.splitter
    assert splitter.widget(0).isVisible()
    assert splitter.widget(1).isVisible()
    available = splitter.width() - splitter.handleWidth()
    left, right = splitter.sizes()
    assert left == pytest.approx(available / 3, abs=2)
    assert right == pytest.approx(available * 2 / 3, abs=2)
    assert left > 0 and right > 0
    assert window.record_panel.session_list.isVisible()
    assert window.record_panel.voltage_view.isVisible()
    assert window.record_panel.current_view.isVisible()
    assert window.record_panel.voltage_view.height() >= 170
    assert window.record_panel.current_view.height() >= 170


def test_record_review_grows_with_window(window, qapp):
    _open_record_page(window, qapp, 591, 622)
    review = window.record_panel.splitter.widget(1)
    default_size = (review.width(), review.height())
    _open_record_page(window, qapp, 1000, 700)
    assert review.width() > default_size[0]
    assert review.height() > default_size[1]
    assert window.record_panel.splitter.widget(0).isVisible()
    assert review.isVisible()


def test_record_splitter_preserves_user_sizes_across_reshow(window, qapp):
    _open_record_page(window, qapp, 591, 622)
    splitter = window.record_panel.splitter
    available = splitter.width() - splitter.handleWidth()
    splitter.setSizes([available // 2, available - available // 2])
    manual_sizes = splitter.sizes()
    window.hide()
    qapp.processEvents()
    window.show()
    qapp.processEvents()
    qapp.processEvents()
    assert splitter.sizes() == manual_sizes
