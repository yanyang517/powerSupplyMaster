"""悬浮窗透明度配置与接线的回归测试。"""
import json
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

from views import floating_settings as fs
from views.main_window import MainWindow

from .test_main_window_layout import StubPresenter


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def settings_path(tmp_path, monkeypatch):
    path = tmp_path / "floating_window.json"
    monkeypatch.setattr(
        "views.floating_settings.settings_file_path",
        lambda *a, **k: path,
    )
    monkeypatch.setattr(
        "views.main_window.load_floating_settings",
        lambda *a, **k: fs.load_settings(path),
    )
    monkeypatch.setattr(
        "views.main_window.save_floating_settings",
        lambda settings, *a, **k: fs.save_settings(settings, path),
    )
    return path


# --- settings module -------------------------------------------------------

def test_missing_and_bad_files_fall_back_to_default(tmp_path):
    assert fs.load_settings(tmp_path / "missing.json").opacity_percent == fs.DEFAULT_OPACITY_PERCENT

    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert fs.load_settings(bad).opacity_percent == fs.DEFAULT_OPACITY_PERCENT

    bad.write_text(json.dumps({"version": 99, "opacity_percent": 40}), encoding="utf-8")
    assert fs.load_settings(bad).opacity_percent == fs.DEFAULT_OPACITY_PERCENT


def test_clamp_and_validation(tmp_path):
    path = tmp_path / "floating_window.json"
    for raw, expected in (
        (-5, fs.MIN_OPACITY_PERCENT),
        (0, fs.MIN_OPACITY_PERCENT),
        (5, fs.MIN_OPACITY_PERCENT),
        (55, 55),
        (120, fs.MAX_OPACITY_PERCENT),
        (True, fs.DEFAULT_OPACITY_PERCENT),
        ("70", fs.DEFAULT_OPACITY_PERCENT),
    ):
        path.write_text(json.dumps({
            "version": fs.SCHEMA_VERSION, "opacity_percent": raw,
        }), encoding="utf-8")
        assert fs.load_settings(path).opacity_percent == expected


def test_save_round_trip_and_atomic_file(tmp_path):
    path = tmp_path / "floating_window.json"
    assert fs.save_settings(fs.FloatingSettings(opacity_percent=73), path)
    document = json.loads(path.read_text(encoding="utf-8"))
    assert document == {"version": fs.SCHEMA_VERSION, "opacity_percent": 73}
    assert fs.load_settings(path).opacity_percent == 73
    assert not (tmp_path / "floating_window.json.tmp").exists()


# --- MainWindow wiring -----------------------------------------------------

@pytest.fixture
def window(qapp, tmp_path, monkeypatch, settings_path):
    monkeypatch.setattr(
        "views.window_geometry.geometry_file_path",
        lambda *a, **k: tmp_path / "window_geometry.json",
    )
    win = MainWindow(StubPresenter())
    yield win
    win.floating_window.close()
    win.close()


def test_startup_loads_saved_opacity_into_control_and_window(window, settings_path):
    settings_path.write_text(json.dumps({
        "version": fs.SCHEMA_VERSION, "opacity_percent": 65,
    }), encoding="utf-8")
    # 重建窗口以读取刚写入的配置。
    window.close()
    win = MainWindow(StubPresenter())
    try:
        assert win.ui.spinBox.value() == 65
        assert win.floating_window.windowOpacity() == pytest.approx(0.65, abs=0.003)
    finally:
        win.floating_window.close()
        win.close()


def test_spinbox_change_updates_window_and_persists(window, settings_path, qapp):
    window.ui.spinBox.setValue(48)
    qapp.processEvents()
    assert window.floating_window.windowOpacity() == pytest.approx(0.48, abs=0.003)
    assert fs.load_settings(settings_path).opacity_percent == 48

    # 越界输入（直接调用槽）被收敛到合法范围后同样落盘。
    window.on_opacity_changed(200)
    assert window.floating_window.windowOpacity() == pytest.approx(1.0, abs=0.003)
    assert fs.load_settings(settings_path).opacity_percent == fs.MAX_OPACITY_PERCENT
