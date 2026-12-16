"""Phiên bản dữ liệu dùng chung cho Web và Desktop."""
import hashlib
import json
import os
import shutil
from contextlib import contextmanager
from pathlib import Path
from tempfile import mkdtemp
from uuid import uuid4

import config

TABLES = ("Fact_ThoiTiet", "Dim_Ngay", "Dim_ThanhPho", "Dim_ThoiTiet")
STALE_CLEAN = "Dữ liệu sạch cũ hoặc chưa xác minh. Hãy chạy lại bước 2."
STALE_MODEL = "Mô hình cũ hoặc chưa xác minh. Hãy chạy lại bước 3."
REFRESH = "Nếu báo cáo đã mở, hãy bấm Refresh trong Power BI Desktop."


def _state_file():
    return config.DATA_DIR / "pipeline_state.json"


def _read():
    try:
        state = json.loads(_state_file().read_text(encoding="utf-8"))
        if isinstance(state, dict) and all(isinstance(v, str) for v in state.values()):
            return state
    except (OSError, ValueError):
        pass
    return {}


def _hash(paths):
    digest = hashlib.sha256()
    for path in sorted(paths):
        digest.update(path.name.encode("utf-8") + b"\0")
        with path.open("rb") as stream:
            digest.update(hashlib.file_digest(stream, "sha256").digest())
    return digest.hexdigest()


def raw_version():
    """Nhận cả JSON có sẵn từ trước khi ứng dụng lưu mã đợt."""
    state = _read()
    return state.get("batch", ""), _hash(config.RAW_DIR.glob("*.json"))


def clean_version():
    state = _read()
    try:
        if (state.get("batch") and state["batch"] == state.get("clean_source")
                and state.get("clean_id")
                and state["raw_hash"] == _hash(config.RAW_DIR.glob("*.json"))
                and state["clean_hash"] == _hash([config.CLEAN_FILE, config.QUALITY_FILE])):
            return state["clean_id"]
    except (KeyError, OSError):
        pass
    return None


def model_warning():
    clean_id = clean_version()
    if not clean_id:
        return STALE_CLEAN + " Sau đó chạy bước 3."
    state = _read()
    files = [config.MODEL_DIR / f"{name}.csv" for name in TABLES]
    try:
        if (state.get("model_source") == clean_id
                and state.get("model_hash") == _hash([*files, config.MODEL_XLSX])):
            return ""
    except OSError:
        pass
    return STALE_MODEL


def download_file(path: Path, version: str | None) -> bytes:
    """Đọc khi bấm tải, kể cả khi Desktop đã đổi dữ liệu sau khi Web mở trang."""
    with _write_lock():
        if not version or clean_version() != version:
            raise ValueError("Dữ liệu đã thay đổi. Hãy tải lại trang trước khi tải file.")
        if path != config.CLEAN_FILE:
            warning = model_warning()
            if warning:
                raise ValueError(warning)
        return path.read_bytes()


@contextmanager
def _write_lock():
    # Hệ điều hành nhả khóa khi đóng file, kể cả khi tiến trình bị dừng.
    with (config.DATA_DIR / ".pipeline.lock").open("a+b") as lock:
        lock.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def _replace(changes: dict[Path, Path | None]):
    """Thay từng file, metadata cuối cùng. Hoàn tác nếu có lỗi khi ghi."""
    backup = Path(mkdtemp(dir=config.DATA_DIR, prefix=".rollback-"))
    done = []
    try:
        for target, source in changes.items():
            saved = None
            if target.exists():
                saved = backup / str(len(done))
                shutil.copy2(target, saved)
            if source is None:
                target.unlink()
            else:
                source.replace(target)
            done.append((target, saved))
    except BaseException:
        for target, saved in reversed(done):
            if saved is None:
                target.unlink(missing_ok=True)
            else:
                saved.replace(target)
        shutil.rmtree(backup, ignore_errors=True)
        raise
    shutil.rmtree(backup, ignore_errors=True)


def _commit(stage, changes, state):
    metadata = stage / "pipeline_state.json"
    metadata.write_text(json.dumps(state, indent=2), encoding="utf-8")
    changes[_state_file()] = metadata
    _replace(changes)


def publish_raw(stage):
    with _write_lock():
        new_files = list(stage.glob("*.json"))
        if not new_files:
            return
        old_files = list(config.RAW_DIR.glob("*.json"))
        previous = config.DATA_DIR / "raw_previous"
        changes = {}
        if old_files:
            previous.mkdir(exist_ok=True)
            changes.update({p: None for p in previous.glob("*.json")})
            for path in old_files:
                copy = stage / (path.name + ".bak")
                shutil.copy2(path, copy)
                changes[previous / path.name] = copy
        changes.update({p: None for p in old_files})
        changes.update({config.RAW_DIR / p.name: p for p in new_files})
        _commit(stage, changes, {"batch": uuid4().hex, "raw_hash": _hash(new_files)})


def publish_clean(stage, source):
    with _write_lock():
        if raw_version() != source:
            raise ValueError("Dữ liệu thô đã thay đổi trong lúc xử lý. Hãy chạy lại bước 2.")
        batch, raw_hash = source
        if not batch or _read().get("raw_hash") != raw_hash:
            batch = uuid4().hex
        files = {p: stage / p.name for p in (config.CLEAN_FILE, config.QUALITY_FILE)}
        _commit(stage, files, {
            "batch": batch, "raw_hash": raw_hash, "clean_source": batch,
            "clean_id": uuid4().hex, "clean_hash": _hash(files.values()),
        })


def publish_model(stage, files, source):
    with _write_lock():
        if source is not None and clean_version() != source:
            raise ValueError("Dữ liệu đã thay đổi. Hãy kiểm tra bước 2 và chạy lại bước 3.")
        state = _read()
        changes = {p: stage / p.name for p in files}
        # Xuất bảng tự tạo ngoài luồng ứng dụng không xác nhận nguồn dữ liệu.
        state.update(model_source=source or "", model_hash=_hash(changes.values()))
        _commit(stage, changes, state)
