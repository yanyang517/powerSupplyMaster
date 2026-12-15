"""悬浮窗动态输出菜单：三态文案、禁用门控与三个动作互不串线。"""
import os
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

from . import floating_settings as fs
from .main_window import MainWindow


class RecordingPresenter:
    def __init__(self):
        self.output_toggles = 0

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
        self.output_toggles += 1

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
        lambda *a, **k: tmp_path / "window_geometry.json",
    )
    monkeypatch.setattr(
        "views.floating_settings.settings_file_path",
        lambda *a, **k: tmp_path / "floating_window.json",
    )
    monkeypatch.setattr(
        "views.main_window.load_floating_settings",
        lambda *a, **k: fs.load_settings(tmp_path / "floating_window.json"),
    )
    monkeypatch.setattr(
        "views.main_window.save_floating_settings",
        lambda settings, *a, **k: fs.save_settings(settings, tmp_path / "floating_window.json"),
    )
    win = MainWindow(RecordingPresenter())
    yield win
    win.floating_window.close()
    win.close()


def output_action(window):
    return window.floating_window.buildContextMenu().actions()[1]


def test_unknown_output_is_unavailable_and_disabled(window):
    menu = window.floating_window.buildContextMenu()
    action = menu.actions()[1]

    assert [item.text() for item in menu.actions()] == [
        "显示主窗口", "输出状态不可用", "隐藏悬浮窗", "退出应用",
    ]
    assert not action.isEnabled()
    action.trigger()
    assert window.presenter.output_toggles == 0


@pytest.mark.parametrize(("state", "text"), [(True, "关闭输出"), (False, "开启输出")])
def test_confirmed_state_shows_next_action(window, state, text):
    window.update_connection_state(True, "COM8")
    window.update_output_state(state)

    action = output_action(window)

    assert action.text() == text
    assert action.isEnabled()
    assert window.floating_window.output_value is state


def test_output_action_emits_parameterless_toggle_request(window):
    fired = []
    window.floating_window.request_output_toggle.connect(lambda: fired.append("toggle"))
    window.update_connection_state(True, "COM8")
    window.update_output_state(True)

    output_action(window).trigger()

    assert fired == ["toggle"]
    assert window.presenter.output_toggles == 1


def test_every_menu_action_has_an_icon(window):
    assert [action.icon().isNull()
            for action in window.floating_window.buildContextMenu().actions()] == [
                False, False, False, False,
            ]


def test_show_main_action_emits_only_its_own_signal(window, monkeypatch):
    fired = []
    monkeypatch.setattr(window, "_show_main_window", lambda: fired.append("show_main"))
    window.floating_window.request_output_toggle.connect(lambda: fired.append("output"))

    window.floating_window.buildContextMenu().actions()[0].trigger()

    assert fired == ["show_main"]
    assert window.presenter.output_toggles == 0


def test_hide_action_only_unchecks_the_visibility_control(window, monkeypatch):
    fired = []
    window.floating_window.request_show_main.connect(lambda: fired.append("show_main"))
    window.floating_window.request_output_toggle.connect(lambda: fired.append("output"))

    window.floating_window.buildContextMenu().actions()[2].trigger()

    # 菜单不直接 close：交回勾选框统一隐藏 + 落盘，避免勾选状态谎报。
    assert not window.ui.groupBox_5.isChecked()
    assert not window.floating_window.isVisible()
    assert fired == []
    assert window.presenter.output_toggles == 0


def test_quit_action_emits_only_quit_request(window, monkeypatch):
    # 信号在构造时已接到 _quit_application，替换槽属性不会改连接；
    # 这里用假的 close/QApplication 接住真正的收尾，同时监听信号本身。
    class FakeApp:
        def __init__(self):
            self.quit_calls = 0

        def quit(self):
            self.quit_calls += 1

    fake_app = FakeApp()
    monkeypatch.setattr(window, "close", lambda: None)
    monkeypatch.setattr(
        "views.main_window.QApplication",
        SimpleNamespace(instance=lambda: fake_app),
    )
    fired = []
    floating = window.floating_window
    floating.request_quit.connect(lambda: fired.append("quit"))
    floating.request_show_main.connect(lambda: fired.append("show_main"))
    floating.request_output_toggle.connect(lambda: fired.append("output"))
    floating.request_hide.connect(lambda: fired.append("hide"))

    floating.buildContextMenu().actions()[3].trigger()

    assert fired == ["quit"]
    assert fake_app.quit_calls == 1
    assert window.presenter.output_toggles == 0


def test_double_click_shows_main_window(window, monkeypatch):
    shown = []
    monkeypatch.setattr(window, "_show_main_window", lambda: shown.append(True))

    window.floating_window.doubleClicked.emit()

    assert shown == [True]


def test_quit_closes_window_then_stops_event_loop(window, monkeypatch):
    closed = []

    class FakeApp:
        def __init__(self):
            self.quit_calls = 0

        def quit(self):
            self.quit_calls += 1

    fake_app = FakeApp()
    monkeypatch.setattr(window, "close", lambda: closed.append(True))
    monkeypatch.setattr(
        "views.main_window.QApplication",
        SimpleNamespace(instance=lambda: fake_app),
    )

    window._quit_application()

    assert closed == [True]
    assert fake_app.quit_calls == 1


def test_show_main_window_unminimizes_before_raising(window, monkeypatch):
    seen = []
    for name in ("showNormal", "raise_", "activateWindow"):
        monkeypatch.setattr(window, name, lambda *a, n=name: seen.append(n))
    window._show_main_window()
    assert seen == ["showNormal", "raise_", "activateWindow"]
