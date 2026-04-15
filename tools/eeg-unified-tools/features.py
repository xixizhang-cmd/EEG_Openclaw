import os

import joblib
import mne
import numpy as np
from mne.decoding import CSP

try:
    from .utils import ok, err, ensure_dir, basename_without_suffix, save_json
except ImportError:
    from utils import ok, err, ensure_dir, basename_without_suffix, save_json


def _load_input_data(input_data: str):
    input_data = os.path.abspath(input_data)
    if input_data.lower().endswith(".fif"):
        epochs = mne.read_epochs(input_data, preload=True, verbose="ERROR")
        X = epochs.get_data()
        y = epochs.events[:, 2]
        meta = {
            "kind": "epochs",
            "sfreq": float(epochs.info["sfreq"]),
            "channel_names": epochs.ch_names,
        }
        return X, y, meta

    if input_data.lower().endswith(".npz"):
        data = np.load(input_data, allow_pickle=True)
        X = data["X"]
        y = data["y"] if "y" in data.files else np.array([])
        channel_names = data["channel_names"].tolist() if "channel_names" in data.files else []
        meta = {
            "kind": "segments",
            "sfreq": float(data["sfreq"]) if "sfreq" in data.files else None,
            "channel_names": channel_names,
        }
        return X, y, meta

    raise ValueError("仅支持 .fif epochs 或 .npz segments 输入")


def _bandpower_features(X: np.ndarray, sfreq: float, bands: list[dict]) -> np.ndarray:
    if not bands:
        bands = [
            {"name": "delta", "l_freq": 1.0, "h_freq": 4.0},
            {"name": "theta", "l_freq": 4.0, "h_freq": 8.0},
            {"name": "alpha", "l_freq": 8.0, "h_freq": 13.0},
            {"name": "beta", "l_freq": 13.0, "h_freq": 30.0},
        ]
    freqs = np.fft.rfftfreq(X.shape[-1], d=1.0 / sfreq)
    power = np.abs(np.fft.rfft(X, axis=-1)) ** 2
    features = []
    for band in bands:
        mask = (freqs >= float(band["l_freq"])) & (freqs <= float(band["h_freq"]))
        if not np.any(mask):
            raise ValueError(f"频带 {band} 在当前采样率下无有效频点")
        features.append(power[:, :, mask].mean(axis=-1))
    return np.concatenate(features, axis=1)


def _psd_features(X: np.ndarray, sfreq: float, n_bins: int = 32) -> np.ndarray:
    power = np.abs(np.fft.rfft(X, axis=-1)) ** 2
    freqs = np.fft.rfftfreq(X.shape[-1], d=1.0 / sfreq)
    max_bins = min(n_bins, power.shape[-1])
    return power[:, :, :max_bins].reshape(X.shape[0], len(freqs[:max_bins]) * X.shape[1])


def _raw_timeseries_features(X: np.ndarray) -> np.ndarray:
    return X.reshape(X.shape[0], -1)


def _entropy_features(X: np.ndarray, bins: int = 32) -> np.ndarray:
    all_features = []
    for sample in X:
        channel_features = []
        for channel_data in sample:
            hist, _ = np.histogram(channel_data, bins=bins, density=True)
            hist = hist[hist > 0]
            entropy = -np.sum(hist * np.log(hist))
            channel_features.append(entropy)
        all_features.append(channel_features)
    return np.asarray(all_features, dtype=float)


def _hjorth_features(X: np.ndarray) -> np.ndarray:
    activity = np.var(X, axis=-1)
    first_diff = np.diff(X, axis=-1)
    second_diff = np.diff(first_diff, axis=-1)
    mobility = np.sqrt(np.var(first_diff, axis=-1) / (activity + 1e-12))
    complexity = np.sqrt(np.var(second_diff, axis=-1) / (np.var(first_diff, axis=-1) + 1e-12)) / (mobility + 1e-12)
    return np.concatenate([activity, mobility, complexity], axis=1)


def extract_features(payload: dict) -> dict:
    try:
        input_data = os.path.abspath(payload["input_data"])
        output_dir = ensure_dir(os.path.abspath(payload["output_dir"]))
        feature_spec = payload.get("feature_spec", {})
        fit_mode = payload.get("fit_mode", "fit")

        X, y, meta = _load_input_data(input_data)
        method = feature_spec.get("method", "bandpower")
        feature_metadata = {
            "method": method,
            "sfreq": meta.get("sfreq"),
            "channel_names": meta.get("channel_names", []),
            "fit_mode": fit_mode,
            "params": feature_spec,
        }

        transformer_file = None
        if method == "csp":
            if fit_mode != "fit":
                raise ValueError("CSP 特征提取请使用 transform_features")
            if y.size == 0:
                raise ValueError("CSP 需要监督标签")
            unique_classes = np.unique(y)
            if len(unique_classes) < 2:
                raise ValueError("CSP 至少需要两个类别")
            csp = CSP(
                n_components=int(feature_spec.get("n_components", min(4, len(unique_classes) - 1))),
                reg=feature_spec.get("reg", "ledoit_wolf"),
                log=bool(feature_spec.get("log", True)),
                norm_trace=bool(feature_spec.get("norm_trace", False)),
            )
            X_feat = csp.fit_transform(X, y)
            transformer_file = os.path.join(
                output_dir, f"{basename_without_suffix(input_data)}_csp_transformer.joblib"
            )
            joblib.dump(csp, transformer_file)
        elif method == "bandpower":
            X_feat = _bandpower_features(X, float(meta["sfreq"]), feature_spec.get("bands", []))
        elif method == "psd":
            X_feat = _psd_features(X, float(meta["sfreq"]), int(feature_spec.get("n_bins", 32)))
        elif method == "entropy":
            X_feat = _entropy_features(X, int(feature_spec.get("bins", 32)))
        elif method == "hjorth":
            X_feat = _hjorth_features(X)
        elif method == "raw_timeseries":
            X_feat = _raw_timeseries_features(X)
        else:
            raise ValueError(f"当前未实现的特征方法: {method}")

        features_file = os.path.join(
            output_dir, f"{basename_without_suffix(input_data)}_{method}_features.npz"
        )
        np.savez(features_file, X=X_feat, y=y)

        metadata_file = os.path.join(
            output_dir, f"{basename_without_suffix(input_data)}_{method}_feature_metadata.json"
        )
        save_json(feature_metadata, metadata_file)

        return ok(
            "特征提取完成",
            {
                "features_file": features_file,
                "feature_shape": list(X_feat.shape),
                "feature_metadata_file": metadata_file,
                "transformer_file": transformer_file,
            },
        )
    except Exception as exc:
        return err("特征提取失败", exc)


def transform_features(payload: dict) -> dict:
    try:
        input_data = os.path.abspath(payload["input_data"])
        output_dir = ensure_dir(os.path.abspath(payload["output_dir"]))
        transformer_file = os.path.abspath(payload["transformer_file"])
        feature_spec = payload.get("feature_spec", {})

        X, y, meta = _load_input_data(input_data)
        method = feature_spec.get("method", "csp")

        if method == "csp":
            transformer = joblib.load(transformer_file)
            X_feat = transformer.transform(X)
        elif method in {"bandpower", "psd", "entropy", "hjorth", "raw_timeseries"}:
            return extract_features(
                {
                    "input_data": input_data,
                    "output_dir": output_dir,
                    "feature_spec": feature_spec,
                    "fit_mode": "transform",
                }
            )
        else:
            raise ValueError(f"当前未实现的特征变换方法: {method}")

        features_file = os.path.join(
            output_dir, f"{basename_without_suffix(input_data)}_{method}_transformed_features.npz"
        )
        np.savez(features_file, X=X_feat, y=y)

        return ok(
            "特征变换完成",
            {
                "features_file": features_file,
                "feature_shape": list(X_feat.shape),
                "transformer_file": transformer_file,
                "input_sfreq": meta.get("sfreq"),
            },
        )
    except Exception as exc:
        return err("特征变换失败", exc)
