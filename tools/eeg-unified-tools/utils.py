import json
import os
from copy import deepcopy


def ok(message: str, data: dict | None = None, warnings: list | None = None) -> dict:
    return {
        "status": "success",
        "message": message,
        "data": data or {},
        "warnings": warnings or [],
    }


def err(message: str, exc: Exception) -> dict:
    return {
        "status": "error",
        "message": message,
        "error": {
            "type": type(exc).__name__,
            "detail": str(exc),
        },
    }


def save_json(data: dict, file_path: str) -> str:
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, "w", encoding="utf-8") as file_obj:
        json.dump(data, file_obj, ensure_ascii=False, indent=2)
    return file_path


def load_json(file_path: str) -> dict:
    with open(file_path, "r", encoding="utf-8") as file_obj:
        return json.load(file_obj)


def clone_dict(data: dict | None) -> dict:
    return deepcopy(data or {})


def ensure_dir(path: str) -> str:
    os.makedirs(path, exist_ok=True)
    return path


def basename_without_suffix(path: str, suffix: str = "") -> str:
    name = os.path.splitext(os.path.basename(path))[0]
    if suffix and name.endswith(suffix):
        return name[: -len(suffix)]
    return name
