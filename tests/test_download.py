"""C-MAPSS indirme/açma testleri: ağ kullanmaz, sahte zip'lerle çalışır."""

import io
import shutil
import zipfile
from collections.abc import Callable
from pathlib import Path

import pytest

from rul.data.download import download_cmapss, extract_cmapss, sha256_of

DATA_FILES = [f"{kind}_FD00{i}.txt" for kind in ("train", "test", "RUL") for i in range(1, 5)]


def _inner_zip_bytes(names: list[str]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name in names:
            zf.writestr(f"CMAPSSData/{name}", "1 1 0.0\n")
        zf.writestr("CMAPSSData/readme.txt", "okubeni")
    return buf.getvalue()


def _nested_zip(path: Path, names: list[str]) -> Path:
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr(
            "6. Turbofan Engine Degradation Simulation Data Set/CMAPSSData.zip",
            _inner_zip_bytes(names),
        )
    return path


def _flat_zip(path: Path, names: list[str]) -> Path:
    path.write_bytes(_inner_zip_bytes(names))
    return path


def test_extract_handles_nested_zip(tmp_path: Path) -> None:
    archive = _nested_zip(
        tmp_path / "outer.zip", ["train_FD001.txt", "test_FD001.txt", "RUL_FD001.txt"]
    )
    out = tmp_path / "cmapss"
    extract_cmapss(archive, out)
    assert {p.name for p in out.iterdir()} >= {"train_FD001.txt", "test_FD001.txt", "RUL_FD001.txt"}


def test_extract_handles_flat_zip(tmp_path: Path) -> None:
    archive = _flat_zip(
        tmp_path / "flat.zip", ["train_FD001.txt", "test_FD001.txt", "RUL_FD001.txt"]
    )
    out = tmp_path / "cmapss"
    extract_cmapss(archive, out)
    assert (out / "train_FD001.txt").is_file()
    assert not (out / "CMAPSSData").exists()  # dosyalar düz çıkarılır


FakeRetrieve = Callable[[str, "str | Path"], tuple[str, None]]


def _fake_urlretrieve(source: Path) -> tuple[FakeRetrieve, list[str]]:
    """İndirme yerine yerel zip'i kopyalar ve çağrılan URL'leri kaydeder."""
    calls: list[str] = []

    def fake(url: str, filename: str | Path) -> tuple[str, None]:
        calls.append(url)
        shutil.copy(source, filename)
        return str(filename), None

    return fake, calls


def test_sha_mismatch_raises_and_removes_partial(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = _nested_zip(tmp_path / "src.zip", DATA_FILES)
    fake, _ = _fake_urlretrieve(source)
    monkeypatch.setattr("urllib.request.urlretrieve", fake)
    raw = tmp_path / "raw"
    with pytest.raises(ValueError, match="SHA-256"):
        download_cmapss(raw, expected_sha256="0" * 64)
    assert not list(raw.glob("*.zip"))


def test_download_verifies_and_extracts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = _nested_zip(tmp_path / "src.zip", DATA_FILES)
    fake, _ = _fake_urlretrieve(source)
    monkeypatch.setattr("urllib.request.urlretrieve", fake)
    out = download_cmapss(tmp_path / "raw", expected_sha256=sha256_of(source))
    assert out == tmp_path / "raw" / "cmapss"
    assert all((out / name).is_file() for name in DATA_FILES)


def test_download_is_idempotent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = tmp_path / "raw" / "cmapss"
    out.mkdir(parents=True)
    for name in DATA_FILES:
        (out / name).write_text("1 1 0.0\n")
    fake, calls = _fake_urlretrieve(tmp_path / "yok.zip")
    monkeypatch.setattr("urllib.request.urlretrieve", fake)
    assert download_cmapss(tmp_path / "raw", expected_sha256=None) == out
    assert calls == []
