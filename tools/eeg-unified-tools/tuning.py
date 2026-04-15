"""
Universal EEG Parameter Tuning Tool
Two-phase search: Phase 1 random search + Phase 2 fine search
Task-aware: auto-detects task type and selects appropriate parameter space
Auto-trigger: activates for every supervised EEG processing pipeline
"""

import os
import json
import warnings
from copy import deepcopy
from typing import Literal

import numpy as np
from scipy.signal import butter, filtfilt
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from mne.decoding import CSP

try:
    from .io_tools import _load_raw, inspect_eeg_file
    from .utils import ok, err, ensure_dir, basename_without_suffix, save_json
except ImportError:
    from io_tools import _load_raw, inspect_eeg_file
    from utils import ok, err, ensure_dir, basename_without_suffix, save_json


# ---------------------------------------------------------------
# Task-specific parameter search spaces
# ---------------------------------------------------------------

TASK_SEARCH_SPACES = {
    # ---- Classification: Motor Imagery ----
    "motor_imagery": {
        "bp_low":        [0.5, 2.0, 4.0, 6.0, 8.0, 10.0],
        "bp_high":       [28.0, 32.0, 36.0, 40.0, 45.0, 50.0, 60.0],
        "tmin":          [-1.5, -1.0, -0.5],
        "tmax":          [2.5, 3.0, 3.5, 4.0, 4.5],
        "csp_n":         [2, 4, 6, 8, 10],
        "classifier":    ["lda", "svm_rbf", "svm_linear"],
        "feature_method":"csp",
        "task_mode":     "classification",
    },
    "motor_execution": {
        "bp_low":        [0.5, 2.0, 4.0, 6.0, 8.0],
        "bp_high":       [28.0, 36.0, 45.0, 50.0],
        "tmin":          [-1.0, -0.5, 0.0],
        "tmax":          [2.0, 2.5, 3.0, 3.5],
        "csp_n":         [2, 4, 6, 8],
        "classifier":    ["lda", "svm_rbf"],
        "feature_method":"csp",
        "task_mode":     "classification",
    },
    # ---- Classification: ERP / P300 ----
    "erp": {
        "bp_low":        [0.1, 0.5, 1.0, 2.0],
        "bp_high":       [15.0, 20.0, 25.0, 30.0, 40.0],
        "tmin":          [-0.5, -0.2, 0.0],
        "tmax":          [0.3, 0.5, 0.7, 1.0],
        "baseline_start":[-0.2, -0.1, -0.05],
        "baseline_end":  [0.0],
        "feature_method":"erp_averaged",
        "classifier":    ["lda", "svm_rbf", "svm_linear"],
        "task_mode":     "classification",
    },
    "p300": {
        "bp_low":        [0.1, 0.5, 1.0],
        "bp_high":       [15.0, 20.0, 25.0],
        "tmin":          [-0.2, 0.0, 0.1],
        "tmax":          [0.3, 0.5, 0.7],
        "feature_method":"erp_averaged",
        "classifier":    ["lda", "svm_rbf"],
        "task_mode":     "classification",
    },
    # ---- Classification: SSVEP ----
    "ssvep": {
        "bp_low":        [5.0, 8.0, 10.0],
        "bp_high":       [40.0, 50.0, 60.0, 80.0],
        "n_harmonics":   [1, 2, 3, 4, 5],
        "cca_components":[4, 6, 8, 10, 15],
        "feature_method":"fft_amplitude",
        "classifier":    ["lda", "svm_rbf"],
        "task_mode":     "classification",
    },
    # ---- Classification: Sleep Staging ----
    "sleep_staging": {
        "bp_delta":      [0.5, 1.0, 2.0],
        "bp_theta":      [4.0, 6.0, 8.0],
        "bp_alpha":      [8.0, 10.0, 12.0],
        "bp_beta":       [13.0, 15.0, 20.0, 30.0],
        "epoch_len":     [20.0, 30.0],
        "feature_method":"bandpower",
        "classifier":    ["lda", "svm_rbf", "rf"],
        "task_mode":     "classification",
    },
    # ---- Classification: Seizure Detection ----
    "seizure_detection": {
        "bp_low":        [0.5, 1.0, 2.0, 5.0],
        "bp_high":       [20.0, 30.0, 40.0, 50.0],
        "window_len":     [1.0, 2.0, 5.0, 10.0],
        "threshold_mult": [0.5, 1.0, 2.0, 3.0, 5.0],
        "feature_method":"bandpower",
        "detector":      ["threshold", "one_class_svm"],
        "task_mode":     "detection",
    },
    # ---- Classification: Emotion / Stress / Fatigue ----
    "emotion_stress": {
        "bp_low":        [0.5, 2.0, 4.0],
        "bp_high":       [30.0, 45.0, 50.0],
        "band_selection": [["delta"], ["theta"], ["alpha"], ["beta"],
                           ["alpha", "beta"], ["theta", "alpha"]],
        "feature_method":"bandpower",
        "classifier":    ["lda", "svm_rbf", "rf"],
        "task_mode":     "classification",
    },
    "fatigue_detection": {
        "bp_low":        [0.5, 2.0, 4.0],
        "bp_high":       [30.0, 40.0, 50.0],
        "band_selection": [["delta"], ["theta"], ["alpha"], ["beta"],
                           ["theta", "alpha"], ["alpha", "beta"]],
        "feature_method":"bandpower",
        "classifier":    ["lda", "svm_rbf"],
        "task_mode":     "classification",
    },
    # ---- Classification: Resting State ----
    "resting_state": {
        "bp_delta":      [0.5, 4.0],
        "bp_theta":      [4.0, 8.0],
        "bp_alpha":      [8.0, 13.0],
        "bp_beta":       [13.0, 30.0],
        "epoch_len":     [2.0, 5.0, 10.0],
        "feature_method":"bandpower",
        "classifier":    ["lda", "svm_rbf"],
        "task_mode":     "classification",
    },
    # ---- Generic ----
    "generic_epoch_classification": {
        "bp_low":        [0.5, 2.0, 4.0, 8.0],
        "bp_high":       [25.0, 40.0, 50.0, 70.0],
        "tmin":          [-1.0, -0.5, 0.0],
        "tmax":          [2.0, 3.0, 4.0],
        "feature_method":"raw_timeseries",
        "classifier":    ["lda", "svm_rbf", "svm_linear"],
        "task_mode":     "classification",
    },
    "generic_window_classification": {
        "bp_low":        [0.5, 2.0, 4.0, 8.0],
        "bp_high":       [25.0, 40.0, 50.0, 70.0],
        "window_len":    [1.0, 2.0, 5.0, 10.0],
        "feature_method":"bandpower",
        "classifier":    ["lda", "svm_rbf", "rf"],
        "task_mode":     "classification",
    },
    "continuous_regression": {
        "bp_low":        [0.5, 2.0, 4.0],
        "bp_high":       [30.0, 40.0, 50.0],
        "window_len":    [2.0, 5.0, 10.0],
        "feature_method":"bandpower",
        "model_type":    ["ridge", "svr"],
        "task_mode":     "regression",
    },
}

# Default space for unknown tasks
DEFAULT_SEARCH_SPACE = TASK_SEARCH_SPACES["generic_epoch_classification"]


# ---------------------------------------------------------------
# Classifier builders
# ---------------------------------------------------------------

def _build_classifier(name: str, task_mode: str = "classification"):
    """Build a classifier / model from name."""
    if task_mode == "regression":
        if name == "ridge":
            from sklearn.linear_model import Ridge
            return Ridge()
        if name == "svr":
            return SVR(kernel="rbf")
        from sklearn.linear_model import Ridge
        return Ridge()

    if name == "lda":
        return LinearDiscriminantAnalysis()
    if name == "svm_rbf":
        return SVC(kernel="rbf", C=1.0, gamma="scale")
    if name == "svm_linear":
        return SVC(kernel="linear", C=1.0)
    if name == "rf":
        return RandomForestClassifier(n_estimators=100, random_state=42)
    if name == "threshold":
        return {"type": "threshold", "threshold": 0.5}
    if name == "one_class_svm":
        from sklearn.svm import OneClassSVM
        return OneClassSVM(kernel="rbf")
    # Fallback
    return LinearDiscriminantAnalysis()


# ---------------------------------------------------------------
# Bandpass filter (applies to 3D epoched data: n_epo, n_ch, n_times)
# ---------------------------------------------------------------

def _apply_bandpass(data: np.ndarray, bp_low: float, bp_high: float,
                    sfreq: float = 250.0) -> np.ndarray:
    """Bandpass filter per channel per epoch."""
    nyq = sfreq / 2.0
    hp = max(0.1, bp_low) / nyq
    lp = min(bp_high, nyq - 1) / nyq
    if hp >= lp:
        return data
    b, a = butter(N=4, Wn=[hp, lp], btype="band")
    out = np.zeros_like(data)
    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            out[i, j] = filtfilt(b, a, data[i, j])
    return out


# ---------------------------------------------------------------
# Per-fold feature extraction (avoids data leakage)
# ---------------------------------------------------------------

def _perfold_csp(X_train, X_val, y_train, csp_n):
    """CSP fit on train, transform train+val. Returns (X_train_feat, X_val_feat)."""
    n_epo, n_ch, n_times = X_train.shape
    # Per-epoch per-channel z-score
    Xs_train = np.zeros_like(X_train)
    for i in range(n_epo):
        for j in range(n_ch):
            mu, sigma = X_train[i, j].mean(), X_train[i, j].std()
            Xs_train[i, j] = X_train[i, j] / (sigma if sigma > 1e-8 else 1.0)
    Xs_val = np.zeros_like(X_val)
    for i in range(X_val.shape[0]):
        for j in range(n_ch):
            mu_val = X_val[i, j].mean()
            # Use train std (avoid val info leakage)
            sigma_tr = X_train[i, j].std() if X_train[i, j].std() > 1e-8 else 1.0
            Xs_val[i, j] = (X_val[i, j] - mu_val) / sigma_tr

    csp = CSP(n_components=csp_n, reg="ledoit_wolf", log=True, norm_trace=False)
    F_train = csp.fit_transform(Xs_train, y_train)
    F_val = csp.transform(Xs_val)
    return F_train, F_val


def _perfold_bandpower(X_train, X_val, sfreq, bands):
    """Relative band power on train, apply same freq mask to val."""
    from scipy.signal import welch
    if bands is None:
        bands = {'theta': (4, 8), 'alpha': (8, 13), 'beta': (13, 30)}

    def _bp(epochs):
        n = epochs.shape[0]
        feats = []
        for i in range(n):
            ep_feats = []
            for ch in range(epochs.shape[1]):
                freqs, psd = welch(epochs[i, ch], fs=sfreq, nperseg=min(256, epochs.shape[2] // 2))
                total = np.sum(psd)
                if total == 0:
                    total = 1.0
                for _, (lf, hf) in bands.items():
                    mask = (freqs >= lf) & (freqs <= hf)
                    ep_feats.append(np.mean(psd[mask]) / total)
            feats.append(ep_feats)
        return np.array(feats, dtype=np.float32)

    # Fit freq bins on train (first epoch, first channel)
    _, ref_psd_freqs = welch(X_train[0, 0], fs=sfreq, nperseg=min(256, X_train.shape[2] // 2))

    def _bp_fixed(epochs):
        n = epochs.shape[0]
        feats = []
        for i in range(n):
            ep_feats = []
            for ch in range(epochs.shape[1]):
                freqs, psd = welch(epochs[i, ch], fs=sfreq, nperseg=min(256, epochs.shape[2] // 2))
                total = np.sum(psd)
                if total < 1e-10:
                    total = 1.0
                for _, (lf, hf) in bands.items():
                    mask = (freqs >= lf) & (freqs <= hf)
                    if not np.any(mask):
                        ep_feats.append(0.0)
                    else:
                        ep_feats.append(np.mean(psd[mask]) / total)
            feats.append(ep_feats)
        return np.array(feats, dtype=np.float32)

    F_train = _bp_fixed(X_train)
    F_val = _bp_fixed(X_val)
    return F_train, F_val


def _perfold_erp(X_train, X_val, baseline):
    """ERP mean amplitude: baseline-correct on train, apply to val."""
    bc = baseline if baseline else (-0.2, 0.0)
    n_ch = X_train.shape[1]
    n_times = X_train.shape[2]

    # Baseline on train
    bs = int(bc[0] * n_times)
    be = int(bc[1] * n_times)
    bs = max(0, min(bs, n_times - 1))
    be = max(0, min(be, n_times))
    bl_train = X_train[:, :, bs:be].mean(axis=2, keepdims=True)  # (n_train, n_ch, 1)

    Xc_train = X_train - bl_train
    Xc_val = X_val - X_val[:, :, bs:be].mean(axis=2, keepdims=True)

    # Per-channel mean over time
    F_train = Xc_train.mean(axis=2)  # (n_train, n_ch)
    F_val = Xc_val.mean(axis=2)
    return F_train, F_val


def _perfold_raw(X_train, X_val):
    """Flatten + StandardScaler per fold."""
    scaler = StandardScaler()
    F_train = scaler.fit_transform(X_train.reshape(X_train.shape[0], -1))
    F_val = scaler.transform(X_val.reshape(X_val.shape[0], -1))
    return F_train, F_val


# ---------------------------------------------------------------
# Main evaluation (CSP + per-fold fitting — no data leakage)
# ---------------------------------------------------------------

def _evaluate_single(
    X_raw: np.ndarray,
    y: np.ndarray,
    task_type: str,
    bp_low: float,
    bp_high: float,
    csp_n: int,
    classifier_name: str,
    feature_method: str,
    task_mode: str,
    extra_params: dict = None,
    cv: int = 5,
    sfreq: float = 250.0,
) -> tuple:
    """
    Evaluate one parameter combination via stratified K-fold CV.
    Features are extracted INSIDE each fold to avoid data leakage.
    Returns (mean_acc, std_acc, fold_scores) or (None, None, None) on error.
    """
    extra = extra_params or {}

    try:
        clf_class = _build_classifier(classifier_name, task_mode)
    except Exception:
        return None, None, None

    skf = StratifiedKFold(n_splits=cv, shuffle=True, random_state=42)
    scores = []

    for tr_idx, va_idx in skf.split(X_raw, y):
        try:
            X_tr, X_va = X_raw[tr_idx], X_raw[va_idx]
            y_tr, y_va = y[tr_idx], y[va_idx]

            # Bandpass (same filter for train and val)
            Xb_tr = _apply_bandpass(X_tr, bp_low, bp_high, sfreq)
            Xb_va = _apply_bandpass(X_va, bp_low, bp_high, sfreq)

            # Per-fold feature extraction
            if feature_method == "csp" or task_type in ("motor_imagery", "motor_execution"):
                F_tr, F_va = _perfold_csp(Xb_tr, Xb_va, y_tr, csp_n)

            elif feature_method in ("bandpower", "fft_amplitude") or task_type in (
                    "sleep_staging", "resting_state", "emotion_stress",
                    "fatigue_detection", "generic_window_classification"):
                bands = extra.get("bands")
                F_tr, F_va = _perfold_bandpower(Xb_tr, Xb_va, sfreq, bands)

            elif feature_method in ("erp_averaged", "erp", "p300"):
                baseline = extra.get("baseline", (-0.2, 0.0))
                F_tr, F_va = _perfold_erp(Xb_tr, Xb_va, baseline)

            else:  # raw_timeseries / generic
                F_tr, F_va = _perfold_raw(Xb_tr, Xb_va)

            # StandardScaler on features
            scaler = StandardScaler()
            F_tr = scaler.fit_transform(F_tr)
            F_va = scaler.transform(F_va)

            # Classifier (deep copy per fold)
            clf = deepcopy(clf_class)

            if isinstance(clf, dict) and clf.get("type") == "threshold":
                energy = np.sum(F_va ** 2, axis=1)
                thr = float(clf["threshold"]) * np.std(np.sum(F_tr ** 2, axis=1))
                y_pred = (energy > thr).astype(int)
                scores.append(float(np.mean(y_pred == y_va)))

            elif task_mode == "regression":
                from sklearn.metrics import r2_score
                clf.fit(F_tr, y_tr)
                y_pred = clf.predict(F_va)
                scores.append(float(r2_score(y_va, y_pred)))

            else:
                clf.fit(F_tr, y_tr)
                y_pred = clf.predict(F_va)
                scores.append(float(np.mean(y_pred == y_va)))

        except Exception:
            continue

    if not scores:
        return None, None, None
    return float(np.mean(scores)), float(np.std(scores)), [float(s) for s in scores]


# ---------------------------------------------------------------
# Parameter sampling
# ---------------------------------------------------------------

def _sample_params(search_space: dict, rng: np.random.Generator) -> dict:
    """Sample one parameter combination from search space."""
    params = {}
    skip_keys = {"task_mode", "feature_method", "band_selection"}
    for key, vals in search_space.items():
        if key in skip_keys:
            continue
        # Handle both list and string cases
        if isinstance(vals, list):
            v = vals[rng.integers(len(vals))]
        else:
            v = vals  # scalar value (e.g. a single float)
        if isinstance(v, (np.floating, np.integer)):
            v = float(v) if isinstance(v, np.floating) else int(v)
        params[key] = v
    # Scalar params that are always taken directly from search_space
    params["feature_method"] = search_space.get("feature_method", "raw_timeseries")
    params["task_mode"] = search_space.get("task_mode", "classification")
    return params


def _unwrap(v):
    """Unwrap single-element list to scalar."""
    if isinstance(v, list) and len(v) == 1:
        return v[0]
    return v


def _fine_space_around(best: dict, base_space: dict) -> dict:
    """Build fine-grained search space centered on best params."""
    fine = {}
    for key in ["bp_low", "bp_high", "tmin", "tmax", "csp_n"]:
        if key not in base_space:
            continue
        center = best.get(key, base_space[key][len(base_space[key]) // 2])
        if isinstance(center, int):
            vals = [max(1, center - 1), center, center + 1]
        elif key in ("tmin", "tmax"):
            vals = np.linspace(center - 0.5, center + 0.5, 5).clip(
                base_space[key][0], base_space[key][-1]).tolist()
        else:
            vals = np.linspace(center - 3, center + 3, 5).clip(
                base_space[key][0], base_space[key][-1]).tolist()
        fine[key] = list(set([float(v) for v in vals]))
        if len(fine[key]) < 2:
            fine[key] = list(base_space[key][:3])

    # Scalar (categorical) keys — keep as single values, expand only if it's a list
    for key in ["classifier", "feature_method", "task_mode"]:
        if key in base_space:
            v = base_space[key]
            # Only expand if it's already a list; string values stay intact
            if isinstance(v, list):
                fine[key] = list(v)
            else:
                fine[key] = [v]  # wrap single string value
    # band_selection: already a list-of-lists, pass through as-is
    if "band_selection" in base_space:
        fine["band_selection"] = list(base_space["band_selection"])

    if "baseline_start" in base_space:
        fine["baseline_start"] = list(base_space["baseline_start"])
        fine["baseline_end"] = list(base_space["baseline_end"])

    return fine


# ---------------------------------------------------------------
# Task detection
# ---------------------------------------------------------------

def _detect_task_type(payload: dict) -> str:
    """
    Auto-detect task type from payload hints or file metadata.
    Returns a task_type string from TASK_SEARCH_SPACES keys.
    """
    # Explicit override
    if payload.get("task_type") in TASK_SEARCH_SPACES:
        return payload["task_type"]

    # Try to detect from file metadata
    input_file = payload.get("input_file") or payload.get("epochs_file")
    if input_file and os.path.exists(input_file):
        try:
            inspect = inspect_eeg_file({"input_file": input_file})
            if inspect["status"] == "success":
                meta = inspect.get("data", {})
                paradigm = str(meta.get("paradigm", "")).lower()
                if "motor" in paradigm or "mi" in paradigm:
                    return "motor_imagery"
                if "ssvep" in paradigm:
                    return "ssvep"
                if "erp" in paradigm or "p300" in paradigm:
                    return "erp"
                if "sleep" in paradigm:
                    return "sleep_staging"
                if "seizure" in paradigm:
                    return "seizure_detection"
        except Exception:
            pass

    # Heuristic from n_classes / epoch count
    n_epochs = payload.get("n_epochs", 0)
    n_classes = payload.get("n_classes", 0)
    if n_classes == 2 and n_epochs > 100:
        return "motor_imagery"
    if n_classes >= 3 and n_epochs > 200:
        return "sleep_staging"
    if n_classes > 10:
        return "resting_state"

    # Default
    return "generic_epoch_classification"


# ---------------------------------------------------------------
# Main tool
# ---------------------------------------------------------------

def tune_eeg_pipeline(payload: dict) -> dict:
    """
    Universal EEG parameter tuning — auto-detects task, two-phase search.

    Payload:
        input_file       str,  原始EEG文件（可选，与epochs_file二选一）
        epochs_file      str,  预切epoch .npz文件（可选）
        events_file      str,  事件数组 .npz（与raw_file共用）
        event_map        dict, label→code映射
        task_type        str,  强制指定任务类型（可选，自动检测优先）
        n_phase1         int,  Phase 1随机搜索次数 (默认80)
        n_phase2         int,  Phase 2精细搜索次数 (默认50)
        cv_folds         int,  交叉验证折数 (默认5)
        output_dir       str,  结果输出目录

    Returns:
        status: "success"
        data:
            detected_task_type,
            search_space_used,
            phase1_best_params, phase1_best_acc,
            phase2_best_params, phase2_best_acc,
            final_accuracy, final_std,
            best_feature_method,
            best_classifier,
            all_trials_phase1, all_phase2_trials,
            tuning_spec  (可注入后续pipeline的参数规范)
    """
    try:
        output_dir = ensure_dir(os.path.abspath(payload.get("output_dir", "./tuning_output")))
        n_phase1 = int(payload.get("n_phase1", 80))
        n_phase2 = int(payload.get("n_phase2", 50))
        cv_folds = int(payload.get("cv_folds", 5))

        # ---- Task Detection ----
        detected_task_type = _detect_task_type(payload)
        search_space = TASK_SEARCH_SPACES.get(detected_task_type, DEFAULT_SEARCH_SPACE)

        print(f"[tuning] Detected task type: {detected_task_type}")
        print(f"[tuning] Feature method: {search_space.get('feature_method')}")
        print(f"[tuning] Task mode: {search_space.get('task_mode')}")

        # ---- Load Data ----
        X, y, sfreq = _load_epochs(payload, search_space)
        n_epo, n_ch, n_times = X.shape
        n_classes = len(np.unique(y))
        print(f"[tuning] Data: {n_epo} epochs, {n_ch} ch, {n_times} times, "
              f"sfreq={sfreq}Hz, {n_classes} classes")

        # ---- Phase 1: Random Search ----
        print(f"[tuning] Phase 1: Random search ({n_phase1} trials)")
        rng_p1 = np.random.default_rng(42)
        phase1_trials = []
        best_p1_acc = None
        best_p1_params = None

        for trial in range(n_phase1):
            params = _sample_params(search_space, rng_p1)

            # Validate basic constraints
            bp_low = params.get("bp_low", 0.5)
            bp_high = params.get("bp_high", 40.0)
            tmin = params.get("tmin", -1.0)
            tmax = params.get("tmax", 4.0)
            if bp_low >= bp_high or tmin >= tmax:
                continue

            csp_n = int(params.get("csp_n", 4))
            classifier = params.get("classifier", "lda")
            feature_method = params.get("feature_method", "csp")
            task_mode = params.get("task_mode", "classification")
            extra = {k: params[k] for k in params if k not in (
                "bp_low", "bp_high", "tmin", "tmax", "csp_n",
                "classifier", "feature_method", "task_mode")}

            mean_acc, std_acc, scores = _evaluate_single(
                X, y, detected_task_type,
                bp_low, bp_high, csp_n, classifier,
                feature_method, task_mode,
                extra_params=extra,
                cv=cv_folds, sfreq=sfreq,
            )

            if mean_acc is None:
                continue

            record = {
                "trial": trial + 1,
                "params": {k: (float(v) if isinstance(v, (np.floating, np.integer)) else v)
                           for k, v in params.items()},
                "accuracy": mean_acc,
                "std": std_acc,
                "folds": [float(s) for s in scores],
            }
            phase1_trials.append(record)

            if best_p1_acc is None or mean_acc > best_p1_acc:
                best_p1_acc = mean_acc
                best_p1_params = params.copy()
                print(f"      Trial {trial+1:3d}: {mean_acc:.4f} *BEST*  "
                      f"BP={bp_low:.0f}-{bp_high:.0f}Hz "
                      f"T=[{tmin:.1f}:{tmax:.1f}] "
                      f"CSP={csp_n} {classifier}({feature_method})")

        if best_p1_params is None:
            return err("Phase 1 调优失败（无可用参数组合）", ValueError("all_trials_failed"))

        print(f"[tuning] Phase 1 best: {best_p1_acc:.4f}")

        # ---- Phase 2: Fine Search ----
        print(f"[tuning] Phase 2: Fine search ({n_phase2} trials)")
        fine_space = _fine_space_around(best_p1_params, search_space)
        rng_p2 = np.random.default_rng(123)
        phase2_trials = []
        best_p2_acc = best_p1_acc
        best_p2_params = best_p1_params.copy()

        for trial in range(n_phase2):
            params = {}
            for key, vals in fine_space.items():
                if key in ("task_mode", "feature_method"):
                    continue
                v = vals[rng_p2.integers(len(vals))]
                if isinstance(v, (np.floating, np.integer)):
                    v = float(v) if isinstance(v, np.floating) else int(v)
                params[key] = v
            params["feature_method"] = _unwrap(fine_space.get("feature_method", best_p1_params.get("feature_method", "csp")))
            params["task_mode"] = _unwrap(fine_space.get("task_mode", best_p1_params.get("task_mode", "classification")))

            bp_low = params.get("bp_low", 0.5)
            bp_high = params.get("bp_high", 40.0)
            tmin = params.get("tmin", -1.0)
            tmax = params.get("tmax", 4.0)
            if bp_low >= bp_high or tmin >= tmax:
                continue

            csp_n = int(params.get("csp_n", 4))
            classifier = params.get("classifier", "lda")
            feature_method = params.get("feature_method", "csp")
            task_mode = params.get("task_mode", "classification")
            extra = {k: params[k] for k in params if k not in (
                "bp_low", "bp_high", "tmin", "tmax", "csp_n",
                "classifier", "feature_method", "task_mode")}

            mean_acc, std_acc, scores = _evaluate_single(
                X, y, detected_task_type,
                bp_low, bp_high, csp_n, classifier,
                feature_method, task_mode,
                extra_params=extra,
                cv=cv_folds, sfreq=sfreq,
            )

            if mean_acc is None:
                continue

            record = {
                "trial": trial + 1,
                "params": {k: (float(v) if isinstance(v, (np.floating, np.integer)) else v)
                           for k, v in params.items()},
                "accuracy": mean_acc,
                "std": std_acc,
                "folds": [float(s) for s in scores],
            }
            phase2_trials.append(record)

            if mean_acc > best_p2_acc:
                best_p2_acc = mean_acc
                best_p2_params = params.copy()
                print(f"      Trial {trial+1:3d}: {mean_acc:.4f} *BEST*  "
                      f"BP={bp_low:.1f}-{bp_high:.1f}Hz "
                      f"T=[{tmin:.2f}:{tmax:.2f}] "
                      f"CSP={csp_n} {classifier}({feature_method})")

        print(f"[tuning] Phase 2 best: {best_p2_acc:.4f}")

        # ---- Final Evaluation ----
        bp_low = best_p2_params.get("bp_low", 0.5)
        bp_high = best_p2_params.get("bp_high", 40.0)
        csp_n = int(best_p2_params.get("csp_n", 4))
        classifier = best_p2_params.get("classifier", "lda")
        feature_method = best_p2_params.get("feature_method", "csp")
        task_mode = best_p2_params.get("task_mode", "classification")
        extra = {k: best_p2_params[k] for k in best_p2_params if k not in (
            "bp_low", "bp_high", "tmin", "tmax", "csp_n",
            "classifier", "feature_method", "task_mode")}

        final_acc, final_std, final_folds = _evaluate_single(
            X, y, detected_task_type,
            bp_low, bp_high, csp_n, classifier,
            feature_method, task_mode,
            extra_params=extra,
            cv=cv_folds, sfreq=sfreq,
        )

        # ---- Build tuning_spec (for downstream injection) ----
        tuning_spec = {
            "task_type": detected_task_type,
            "feature_method": feature_method,
            "task_mode": task_mode,
            "bp_low": bp_low,
            "bp_high": bp_high,
            "tmin": best_p2_params.get("tmin", -1.0),
            "tmax": best_p2_params.get("tmax", 4.0),
            "csp_n": csp_n,
            "classifier": classifier,
            "cv_folds": cv_folds,
            "baseline": best_p2_params.get("baseline", (-0.2, 0.0)),
            "bands": extra.get("bands"),
            "phase1_best_acc": float(best_p1_acc),
            "phase2_best_acc": float(best_p2_acc),
            "final_accuracy": float(final_acc) if final_acc else None,
            "final_std": float(final_std) if final_std else None,
        }

        # ---- Save Results ----
        results = {
            "detected_task_type": detected_task_type,
            "search_space_used": {k: list(v) if isinstance(v, (list, np.ndarray)) else v
                                  for k, v in search_space.items()},
            "phase1_n_trials": n_phase1,
            "phase2_n_trials": n_phase2,
            "cv_folds": cv_folds,
            "phase1_best_accuracy": float(best_p1_acc),
            "phase1_best_params": {k: (float(v) if isinstance(v, (np.floating, np.integer)) else v)
                                   for k, v in best_p1_params.items()},
            "phase2_best_accuracy": float(best_p2_acc),
            "phase2_best_params": {k: (float(v) if isinstance(v, (np.floating, np.integer)) else v)
                                   for k, v in best_p2_params.items()},
            "final_accuracy": float(final_acc) if final_acc else None,
            "final_std": float(final_std) if final_std else None,
            "final_folds": [float(s) for s in final_folds] if final_folds else [],
            "n_epochs": int(n_epo),
            "n_channels": int(n_ch),
            "n_times": int(n_times),
            "n_classes": int(n_classes),
            "sfreq": float(sfreq),
            "tuning_spec": tuning_spec,
            "all_phase1_trials": phase1_trials,
            "all_phase2_trials": phase2_trials,
        }

        out_file = os.path.join(output_dir, "tuning_results.json")
        save_json(results, out_file)

        # Summary text
        summary_file = os.path.join(output_dir, "tuning_summary.txt")
        with open(summary_file, "w") as f:
            f.write("=" * 65 + "\n")
            f.write("Universal EEG Parameter Tuning Summary\n")
            f.write("=" * 65 + "\n\n")
            f.write(f"Task Type:        {detected_task_type}\n")
            f.write(f"Feature Method:   {feature_method}\n")
            f.write(f"Task Mode:        {task_mode}\n")
            f.write(f"Data:             {n_epo} epochs, {n_ch} ch, sfreq={sfreq}Hz\n")
            f.write(f"Classes:          {n_classes}\n\n")
            f.write(f"Phase 1: {n_phase1} trials, best={best_p1_acc:.4f}\n")
            f.write(f"Phase 2: {n_phase2} trials, best={best_p2_acc:.4f}\n")
            f.write(f"Final:   {final_acc:.4f} ± {final_std:.4f}\n\n")
            f.write("Best Parameters (Phase 2):\n")
            for k, v in best_p2_params.items():
                f.write(f"  {k}: {v}\n")
            f.write(f"\nFolds: {' / '.join([f'{s:.3f}' for s in (final_folds or [])])}\n")
            f.write(f"\nFull results: {out_file}\n")

        print(f"[tuning] Done. Results: {out_file}")

        return ok(
            "参数调优完成",
            {
                "detected_task_type": detected_task_type,
                "feature_method": feature_method,
                "classifier": classifier,
                "phase1_best_accuracy": float(best_p1_acc),
                "phase1_best_params": best_p1_params,
                "phase2_best_accuracy": float(best_p2_acc),
                "phase2_best_params": best_p2_params,
                "final_accuracy": float(final_acc) if final_acc else None,
                "final_std": float(final_std) if final_std else None,
                "results_file": out_file,
                "summary_file": summary_file,
                "tuning_spec": tuning_spec,
            }
        )

    except Exception as exc:
        return err("参数调优失败", exc)


def _load_epochs(payload: dict, search_space: dict) -> tuple:
    """
    Load epoched data from payload.
    Returns (X, y, sfreq).
    Accepts: epochs_file (.npz) or raw_file + events_file + event_map.
    """
    epochs_file = payload.get("epochs_file")
    raw_file = payload.get("input_file") or payload.get("raw_file")
    events_file = payload.get("events_file")
    event_map = payload.get("event_map", {})

    if epochs_file and os.path.exists(epochs_file):
        data = np.load(epochs_file, allow_pickle=True)
        X = data["X"]
        y = data["y"]
        sfreq = float(data.get("sfreq", payload.get("sfreq", 250.0)))
        return X, y, sfreq

    if raw_file and os.path.exists(raw_file):
        raw = _load_raw(raw_file, preload=True)
        raw.pick_types(eeg=True, meg=False, exclude=[])
        sfreq = float(payload.get("sfreq", raw.info.get("sfreq", 250.0)))
        if payload.get("resample_hz"):
            raw.resample(sfreq=float(payload["resample_hz"]), verbose=False)
            sfreq = float(payload["resample_hz"])

        events = None
        if events_file and os.path.exists(events_file):
            ev_data = np.load(events_file, allow_pickle=True)
            events = ev_data["events"]
        else:
            try:
                import mne
                events, ev_map = mne.events_from_annotations(raw, verbose=False)
                if not event_map:
                    event_map = {str(k): v for k, v in ev_map.items()}
            except Exception:
                pass

        if events is None:
            raise ValueError("需要 epochs_file 或 raw_file + events_file")

        tmin = float(payload.get("tmin", search_space.get("tmin", [-1.0])[0]))
        tmax = float(payload.get("tmax", search_space.get("tmax", [4.0])[0]))
        baseline_tmin = search_space.get("baseline_start", [-0.2])[0]
        baseline = (baseline_tmin, 0.0)

        import mne
        epochs = mne.Epochs(
            raw, events, event_map,
            tmin=tmin, tmax=tmax,
            baseline=baseline,
            preload=True,
            reject=None,
            verbose=False,
        )
        epochs.drop_bad()
        X = epochs.get_data()
        y = epochs.events[:, 2].astype(int)
        return X, y, sfreq

    raise ValueError("需要 epochs_file 或 raw_file + events_file")


# ---------------------------------------------------------------
# Query tool
# ---------------------------------------------------------------

def get_tuning_results(payload: dict) -> dict:
    """
    Load and return tuning results from a previous run.

    Payload:
        results_file   str,  tuning_results.json 路径

    Returns:
        解析后的调优结果字典
    """
    try:
        results_file = os.path.abspath(payload["results_file"])
        if not os.path.exists(results_file):
            return err("结果文件不存在", FileNotFoundError(results_file))

        with open(results_file) as f:
            results = json.load(f)

        summary = {
            "detected_task_type": results.get("detected_task_type"),
            "phase1_trials": len(results.get("all_phase1_trials", [])),
            "phase2_trials": len(results.get("all_phase2_trials", [])),
            "phase1_best_acc": results.get("phase1_best_accuracy"),
            "phase2_best_acc": results.get("phase2_best_accuracy"),
            "final_accuracy": results.get("final_accuracy"),
            "final_std": results.get("final_std"),
            "best_params": results.get("phase2_best_params"),
            "tuning_spec": results.get("tuning_spec"),
        }

        return ok("调优结果已加载", {"summary": summary, "full_results": results})

    except Exception as exc:
        return err("读取调优结果失败", exc)


def list_supported_tasks(payload: dict = None) -> dict:
    """Return list of all supported task types."""
    return ok("支持的调优任务类型", {
        "tasks": list(TASK_SEARCH_SPACES.keys()),
        "default": "generic_epoch_classification",
    })
