import sys
from pathlib import Path


def get_app_dir() -> Path:
    """Folder where app.py, database, and alimator.db live."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


def get_bundle_dir() -> Path:
    """Folder containing bundled app files (may differ from app dir when frozen)."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", get_app_dir()))
    return get_app_dir()


def resource_path(*parts: str) -> Path:
    return get_bundle_dir().joinpath(*parts)
