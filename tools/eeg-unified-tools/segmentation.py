import os

import mne
import numpy as np

try:
    from .io_tools import _load_raw, _extract_events
    from .utils import ok, err, ensure_dir, basename_without_suffix
except ImportError:
    from io_tools import _load_raw, _extract_events
    from utils import ok, err, ensure_dir, basename_without_suffix


def segment_by_events(payload: dict) -> dict:
    try:
        input_file = os.path.abspath(payload["input_file"])
        output_dir = ensure_dir(os.path.abspath(payload["output_dir"]))
        event_map = payload["event_map"]
        segment_spec = payload.get("segment_spec", {})

        raw = _load_raw(input_file, preload=True)
        if input_file.lower().endswith(".fif"):
            raw = mne.io.read_raw_fif(input_file, preload=True, verbose="ERROR")
        events, auto_event_map, _ = _extract_events(raw)

        event_id = {}
        for label, raw_code in event_map.items():
            raw_code_text = str(raw_code)
            matched_code = auto_event_map.get(raw_code_text)
            if matched_code is None and raw_code_text in {str(item) for item in auto_event_map.values()}:
                matched_code = int(raw_code)
            if matched_code is None:
                raise ValueError(f"事件映射缺少 code={raw_code}")
            event_id[label] = int(matched_code)

        epochs = mne.Epochs(
            raw,
            events,
            event_id=event_id,
            tmin=float(segment_spec.get("tmin", 0.0)),
            tmax=float(segment_spec.get("tmax", 1.0)),
            baseline=segment_spec.get("baseline"),
            reject=segment_spec.get("reject"),
            preload=True,
            event_repeated="drop",
            verbose="ERROR",
        )

        out_file = os.path.join(output_dir, f"{basename_without_suffix(input_file)}_epo.fif")
        epochs.save(out_file, overwrite=True, split_naming="bids")

        class_counts = {
            label: int(np.sum(epochs.events[:, 2] == code)) for label, code in event_id.items()
        }

        return ok(
            "事件分段完成",
            {
                "epochs_file": out_file,
                "n_epochs": int(len(epochs)),
                "class_counts": class_counts,
                "drop_summary": {"n_dropped": int(sum(len(item) > 0 for item in epochs.drop_log))},
            },
        )
    except Exception as exc:
        return err("事件分段失败", exc)


def segment_by_windows(payload: dict) -> dict:
    try:
        input_file = os.path.abspath(payload["input_file"])
        output_dir = ensure_dir(os.path.abspath(payload["output_dir"]))
        segment_spec = payload.get("segment_spec", {})
        label_source_config = payload.get("label_source_config", {})

        raw = _load_raw(input_file, preload=True)
        raw.pick_types(eeg=True, meg=False, exclude=[])

        sfreq = float(raw.info["sfreq"])
        window_sec = float(segment_spec["window_sec"])
        stride_sec = float(segment_spec.get("stride_sec", window_sec))
        window_samples = int(window_sec * sfreq)
        stride_samples = int(stride_sec * sfreq)

        if window_samples <= 0 or stride_samples <= 0:
            raise ValueError("window_sec 和 stride_sec 必须大于 0")

        data = raw.get_data()
        starts = list(range(0, max(data.shape[1] - window_samples + 1, 0), stride_samples))
        if not starts:
            raise ValueError("数据长度不足以切出任何窗口")

        X = np.stack([data[:, start : start + window_samples] for start in starts], axis=0)

        labels = label_source_config.get("labels", [])
        if labels:
            if len(labels) != len(X):
                raise ValueError("窗口数量与标签数量不一致")
            y = np.array(labels)
            label_counts = {str(item): int(np.sum(y == item)) for item in np.unique(y)}
        else:
            y = np.array([])
            label_counts = {}

        out_file = os.path.join(output_dir, f"{basename_without_suffix(input_file)}_segments.npz")
        np.savez(
            out_file,
            X=X,
            y=y,
            sfreq=sfreq,
            channel_names=np.array(raw.ch_names, dtype=object),
            starts=np.array(starts),
        )

        return ok(
            "窗口分段完成",
            {
                "segments_file": out_file,
                "n_segments": int(len(X)),
                "window_sec": window_sec,
                "stride_sec": stride_sec,
                "label_counts": label_counts,
            },
        )
    except Exception as exc:
        return err("窗口分段失败", exc)
