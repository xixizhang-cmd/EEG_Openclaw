import os

import mne
import numpy as np

try:
    from .utils import ok, err
except ImportError:
    from utils import ok, err


SUPPORTED_EXTENSIONS = {".edf", ".bdf", ".fif", ".vhdr", ".gdf", ".set"}


def _load_raw(input_file: str, preload: bool = False):
    ext = os.path.splitext(input_file)[1].lower()
    if ext == ".edf":
        return mne.io.read_raw_edf(input_file, preload=preload, verbose="ERROR")
    if ext == ".bdf":
        return mne.io.read_raw_bdf(input_file, preload=preload, verbose="ERROR")
    if ext == ".fif":
        return mne.io.read_raw_fif(input_file, preload=preload, verbose="ERROR")
    if ext == ".vhdr":
        return mne.io.read_raw_brainvision(input_file, preload=preload, verbose="ERROR")
    if ext == ".gdf":
        return mne.io.read_raw_gdf(input_file, preload=preload, verbose="ERROR")
    if ext == ".set":
        return mne.io.read_raw_eeglab(input_file, preload=preload, verbose="ERROR")
    raise ValueError(f"不支持的文件格式: {ext}")


def _normalize_descriptions(descriptions) -> list[str]:
    normalized = []
    for item in descriptions:
        text = str(item).strip()
        try:
            numeric = int(float(text))
            normalized.append(str(numeric))
        except ValueError:
            normalized.append(text)
    return normalized


def _extract_events(raw):
    if len(raw.annotations) > 0:
        descriptions = _normalize_descriptions(raw.annotations.description)
        samples = (raw.annotations.onset * raw.info["sfreq"]).astype(int)
        unique_codes = {}
        next_code = 1
        codes = []
        for desc in descriptions:
            if desc not in unique_codes:
                unique_codes[desc] = next_code
                next_code += 1
            codes.append(unique_codes[desc])
        events = np.column_stack(
            [samples, np.zeros(len(samples), dtype=int), np.array(codes, dtype=int)]
        )
        code_map = {desc: code for desc, code in unique_codes.items()}
        return events.astype(int), code_map, descriptions

    events = mne.find_events(raw, shortest_event=1, verbose="ERROR")
    code_map = {str(code): int(code) for code in np.unique(events[:, 2])}
    descriptions = [str(code) for code in events[:, 2]]
    return events.astype(int), code_map, descriptions


def inspect_eeg_file(payload: dict) -> dict:
    try:
        input_file = os.path.abspath(payload["input_file"])
        raw = _load_raw(input_file, preload=False)
        duration_sec = raw.n_times / raw.info["sfreq"]
        channel_types = [raw.get_channel_types(picks=[name])[0] for name in raw.ch_names]
        eeg_picks = mne.pick_types(raw.info, eeg=True, meg=False, exclude=[])

        return ok(
            "脑电文件检查完成",
            {
                "input_file": input_file,
                "file_type": os.path.splitext(input_file)[1].lstrip(".").lower(),
                "supported_extensions": sorted(SUPPORTED_EXTENSIONS),
                "modality": "EEG" if len(eeg_picks) > 0 else "UNKNOWN",
                "sfreq": float(raw.info["sfreq"]),
                "n_channels": len(raw.ch_names),
                "channel_names": raw.ch_names,
                "channel_types": channel_types,
                "duration_sec": float(duration_sec),
                "has_annotations": len(raw.annotations) > 0,
                "line_freq": raw.info.get("line_freq"),
                "highpass": float(raw.info.get("highpass", 0.0)),
                "lowpass": float(raw.info.get("lowpass", 0.0)),
            },
        )
    except Exception as exc:
        return err("脑电文件检查失败", exc)


def extract_event_table(payload: dict) -> dict:
    try:
        input_file = os.path.abspath(payload["input_file"])
        raw = _load_raw(input_file, preload=False)
        events, event_map, raw_descriptions = _extract_events(raw)

        counts = {}
        for desc, code in event_map.items():
            counts[desc] = int(np.sum(events[:, 2] == code))

        event_rows = []
        for sample, _, code in events:
            description = next(key for key, value in event_map.items() if value == int(code))
            event_rows.append(
                {
                    "sample": int(sample),
                    "time_sec": float(sample / raw.info["sfreq"]),
                    "code": int(code),
                    "description": description,
                }
            )

        return ok(
            "事件表提取完成",
            {
                "n_events": int(len(events)),
                "events": event_rows,
                "event_codes": event_map,
                "event_counts": counts,
                "has_event_timing": True,
                "raw_event_descriptions": raw_descriptions,
            },
        )
    except Exception as exc:
        return err("事件表提取失败", exc)


def extract_label_table(payload: dict) -> dict:
    try:
        label_source_config = payload.get("label_source_config", {})
        labels = label_source_config.get("labels", [])
        timestamps = label_source_config.get("timestamps", [])
        if not labels:
            raise ValueError("label_source_config.labels 不能为空")

        label_strings = [str(item) for item in labels]
        label_space = sorted(set(label_strings))
        class_counts = {label: int(label_strings.count(label)) for label in label_space}

        alignment_status = "aligned"
        if timestamps and len(timestamps) != len(labels):
            alignment_status = "length_mismatch"

        return ok(
            "标签表提取完成",
            {
                "labels": label_strings,
                "timestamps": timestamps,
                "label_space": label_space,
                "class_counts": class_counts,
                "alignment_status": alignment_status,
            },
        )
    except Exception as exc:
        return err("标签表提取失败", exc)


def summarize_dataset(payload: dict) -> dict:
    try:
        dataset_spec = payload.get("dataset_spec", {})
        event_table = payload.get("event_table", {})
        label_table = payload.get("label_table", {})

        has_events = bool(event_table.get("event_counts"))
        has_labels = bool(label_table.get("class_counts"))
        duration_sec = float(dataset_spec.get("duration_sec", 0))

        dataset_kind = "continuous_recording"
        if has_events:
            dataset_kind = "event_based"
        if has_labels and not has_events:
            dataset_kind = "labeled_windows"

        candidate_task_types = []
        if has_events:
            candidate_task_types.extend(
                ["generic_epoch_classification", "motor_imagery", "erp", "ssvep"]
            )
        if duration_sec >= 1800:
            candidate_task_types.extend(["sleep_staging", "seizure_detection"])
        if has_labels and not has_events:
            candidate_task_types.extend(
                ["generic_window_classification", "continuous_regression"]
            )
        if not candidate_task_types:
            candidate_task_types.append("resting_state")

        warnings = []
        if not has_events and not has_labels:
            warnings.append("未发现可直接用于监督学习的事件或标签")

        return ok(
            "数据集概览完成",
            {
                "dataset_kind": dataset_kind,
                "candidate_task_types": list(dict.fromkeys(candidate_task_types)),
                "warnings": warnings,
            },
            warnings=warnings,
        )
    except Exception as exc:
        return err("数据集概览失败", exc)
