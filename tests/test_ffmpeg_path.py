from tdm_dl.helper import ffmpeg


def test_bundle_is_found_without_system_install(monkeypatch, tmp_path):
    binary = tmp_path / "vendor" / ("ffmpeg.exe" if ffmpeg.sys.platform == "win32" else "ffmpeg")
    binary.parent.mkdir()
    binary.write_bytes(b"bundled")
    binary.chmod(0o755)
    monkeypatch.setattr(ffmpeg.sys, "_MEIPASS", str(tmp_path), raising=False)
    monkeypatch.setattr(ffmpeg.shutil, "which", lambda name: None)
    assert ffmpeg.resolve_ffmpeg("/old/app/ffmpeg") == str(binary)


def test_valid_user_override_wins(monkeypatch):
    monkeypatch.setattr(ffmpeg.shutil, "which", lambda name: "/custom/ffmpeg" if name == "/custom/ffmpeg" else None)
    assert ffmpeg.resolve_ffmpeg("/custom/ffmpeg") == "/custom/ffmpeg"


def test_no_binary_returns_empty(monkeypatch, tmp_path):
    monkeypatch.setattr(ffmpeg.sys, "_MEIPASS", str(tmp_path), raising=False)
    monkeypatch.setattr(ffmpeg.shutil, "which", lambda name: None)
    assert ffmpeg.resolve_ffmpeg() == ""
