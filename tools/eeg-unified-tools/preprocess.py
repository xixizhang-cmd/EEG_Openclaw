import os

import mne
import numpy as np

try:
    from .io_tools import _load_raw
    from .utils import ok, err, ensure_dir, basename_without_suffix
except ImportError:
    from io_tools import _load_raw
    from utils import ok, err, ensure_dir, basename_without_suffix


def detect_bad_channels(payload: dict) -> dict:
    try:
        input_file = os.path.abspath(payload["input_file"])
        config = payload.get("config", {})
        zscore_threshold = float(config.get("zscore_threshold", 3.5))

        raw = _load_raw(input_file, preload=True)
        raw.pick_types(eeg=True, meg=False, exclude=[])
        data = raw.get_data()
        channel_std = np.std(data, axis=1)
        center = float(np.median(channel_std))
        spread = float(np.median(np.abs(channel_std - center))) or 1.0
        robust_z = 0.6745 * (channel_std - center) / spread

        bad_channels = [
            raw.ch_names[index]
            for index, score in enumerate(robust_z)
            if abs(float(score)) >= zscore_threshold
        ]

        return ok(
            "坏道检测完成",
            {
                "bad_channels": bad_channels,
                "scores": {raw.ch_names[i]: float(robust_z[i]) for i in range(len(raw.ch_names))},
                "method": "robust_std_zscore",
            },
        )
    except Exception as exc:
        return err("坏道检测失败", exc)


def clean_artifacts(payload: dict) -> dict:
    try:
        input_file = os.path.abspath(payload["input_file"])
        output_dir = ensure_dir(os.path.abspath(payload["output_dir"]))
        config = payload.get("config", {})
        method = config.get("method", "peak_to_peak_reject")

        raw = _load_raw(input_file, preload=True)
        raw.pick_types(eeg=True, meg=False, exclude=[])
        artifact_summary = {"method": method, "notes": []}

        if method == "ica":
            n_components = int(config.get("n_components", min(20, len(raw.ch_names))))
            ica = mne.preprocessing.ICA(
                n_components=n_components,
                random_state=int(config.get("random_state", 42)),
                max_iter="auto",
            )
            ica.fit(raw, verbose="ERROR")
            raw = ica.apply(raw.copy(), verbose="ERROR")
            artifact_summary["notes"].append("已执行 ICA 拟合与应用，未自动识别成分标签")
        else:
            reject_uV = float(config.get("reject_uV", 250.0))
            data = raw.get_data()
            peak_to_peak = np.ptp(data, axis=1)
            artifact_summary["notes"].append(
                f"已计算峰峰值，超过 {reject_uV}uV 的通道建议人工复核"
            )
            artifact_summary["peak_to_peak_uV"] = {
                raw.ch_names[i]: float(peak_to_peak[i] * 1e6) for i in range(len(raw.ch_names))
            }

        out_file = os.path.join(output_dir, f"{basename_without_suffix(input_file)}_clean_raw.fif")
        raw.save(out_file, overwrite=True)

        return ok(
            "伪迹清理完成",
            {
                "cleaned_file": out_file,
                "artifact_summary": artifact_summary,
            },
        )
    except Exception as exc:
        return err("伪迹清理失败", exc)


def preprocess_eeg_signal(payload: dict) -> dict:
    try:
        input_file = os.path.abspath(payload["input_file"])
        output_dir = ensure_dir(os.path.abspath(payload["output_dir"]))
        preprocess_spec = payload.get("preprocess_spec", {})

        raw = _load_raw(input_file, preload=True)
        applied_steps = []

        pick_types = preprocess_spec.get("pick_types", ["eeg"])
        if "eeg" in pick_types:
            raw.pick_types(eeg=True, meg=False, eog=False, ecg=False, stim=True, exclude=[])
            applied_steps.append("pick_eeg")

        include_channels = preprocess_spec.get("channel_include") or []
        if include_channels:
            valid_channels = [name for name in include_channels if name in raw.ch_names]
            if valid_channels:
                raw.pick(valid_channels)
                applied_steps.append("channel_include")

        exclude_channels = preprocess_spec.get("channel_exclude") or []
        if exclude_channels:
            raw.drop_channels([name for name in exclude_channels if name in raw.ch_names])
            applied_steps.append("channel_exclude")

        rename_channels = preprocess_spec.get("rename_channels") or {}
        if rename_channels:
            usable_map = {old: new for old, new in rename_channels.items() if old in raw.ch_names}
            if usable_map:
                raw.rename_channels(usable_map)
                applied_steps.append("rename_channels")

        l_freq = preprocess_spec.get("l_freq")
        h_freq = preprocess_spec.get("h_freq")
        if l_freq is not None or h_freq is not None:
            raw.filter(l_freq, h_freq, verbose="ERROR")
            applied_steps.append("bandpass")

        notch_freq = preprocess_spec.get("notch_freq")
        if notch_freq:
            freqs = notch_freq if isinstance(notch_freq, list) else [notch_freq]
            raw.notch_filter(freqs=freqs, verbose="ERROR")
            applied_steps.append("notch")

        resample_sfreq = preprocess_spec.get("resample_sfreq")
        if resample_sfreq:
            raw.resample(resample_sfreq, verbose="ERROR")
            applied_steps.append("resample")

        reference = preprocess_spec.get("reference")
        if reference == "average":
            raw.set_eeg_reference("average", verbose="ERROR")
            applied_steps.append("reference_average")
        elif isinstance(reference, list) and reference:
            raw.set_eeg_reference(ref_channels=reference, verbose="ERROR")
            applied_steps.append("reference_custom")

        bad_channels = preprocess_spec.get("bad_channels") or []
        if bad_channels:
            raw.info["bads"] = [name for name in bad_channels if name in raw.ch_names]
            applied_steps.append("mark_bads")

        if preprocess_spec.get("bad_channel_policy") == "interpolate" and raw.info["bads"]:
            raw.interpolate_bads(reset_bads=False, verbose="ERROR")
            applied_steps.append("interpolate_bads")

        out_file = os.path.join(output_dir, f"{basename_without_suffix(input_file)}_preproc_raw.fif")
        raw.save(out_file, overwrite=True)

        return ok(
            "预处理完成",
            {
                "preprocessed_file": out_file,
                "final_sfreq": float(raw.info["sfreq"]),
                "final_channels": raw.ch_names,
                "applied_steps": applied_steps,
                "bad_channels": raw.info.get("bads", []),
            },
        )
    except Exception as exc:
        return err("预处理失败", exc)
