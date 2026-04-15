import os

import joblib
import numpy as np
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.ensemble import IsolationForest, RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)
from sklearn.model_selection import GroupKFold, KFold, StratifiedKFold, cross_validate
from sklearn.svm import OneClassSVM, SVC, SVR

try:
    from .features import extract_features, transform_features
    from .io_tools import inspect_eeg_file
    from .preprocess import preprocess_eeg_signal
    from .segmentation import segment_by_events, segment_by_windows
    from .utils import err, load_json, ok, save_json, ensure_dir, basename_without_suffix
    from .validation import validate_model_compatibility
except ImportError:
    from features import extract_features, transform_features
    from io_tools import inspect_eeg_file
    from preprocess import preprocess_eeg_signal
    from segmentation import segment_by_events, segment_by_windows
    from utils import err, load_json, ok, save_json, ensure_dir, basename_without_suffix
    from validation import validate_model_compatibility


def _load_features(features_file: str):
    data = np.load(features_file, allow_pickle=True)
    X = data["X"]
    y = data["y"] if "y" in data.files else np.array([])
    return X, y


def _build_model(task_mode: str, model_name: str, hyperparams: dict):
    if task_mode == "classification":
        if model_name == "lda":
            return LinearDiscriminantAnalysis(**hyperparams)
        if model_name == "svm":
            return SVC(probability=True, **hyperparams)
        if model_name == "logreg":
            params = {"max_iter": 1000}
            params.update(hyperparams)
            return LogisticRegression(**params)
        if model_name == "rf":
            return RandomForestClassifier(**hyperparams)

    if task_mode == "regression":
        if model_name == "ridge":
            return Ridge(**hyperparams)
        if model_name == "svr":
            return SVR(**hyperparams)
        if model_name == "rf_regressor":
            return RandomForestRegressor(**hyperparams)

    if task_mode == "detection":
        if model_name == "threshold":
            return {"type": "threshold", "threshold": hyperparams.get("threshold", 0.5)}
        if model_name == "one_class_svm":
            return OneClassSVM(**hyperparams)
        if model_name == "isolation_forest":
            return IsolationForest(**hyperparams)

    raise ValueError(f"不支持的模型组合: task_mode={task_mode}, model_name={model_name}")


def _scoring_for_task(task_mode: str):
    if task_mode == "classification":
        return {
            "accuracy": "accuracy",
            "balanced_accuracy": "balanced_accuracy",
            "f1_weighted": "f1_weighted",
        }
    if task_mode == "regression":
        return {"neg_mae": "neg_mean_absolute_error", "r2": "r2"}
    return {}


def _make_cv(cv_spec: dict, y: np.ndarray):
    cv_type = cv_spec.get("type", "stratified_kfold")
    n_splits = int(cv_spec.get("n_splits", 5))
    random_state = int(cv_spec.get("random_state", 42))
    if cv_type == "stratified_kfold":
        return StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    if cv_type == "kfold":
        return KFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    if cv_type == "group_kfold":
        return GroupKFold(n_splits=n_splits)
    if cv_type == "loso":
        groups = cv_spec.get("groups")
        if groups is None:
            raise ValueError("loso 需要提供 groups")
        unique_groups = len(np.unique(groups))
        return GroupKFold(n_splits=unique_groups)
    raise ValueError(f"不支持的交叉验证类型: {cv_type}")


def cross_validate_model(payload: dict) -> dict:
    try:
        features_file = os.path.abspath(payload["features_file"])
        model_spec = payload.get("model_spec", {})
        cv_spec = payload.get("cv_spec", {})

        X, y = _load_features(features_file)
        if y.size == 0:
            raise ValueError("交叉验证需要标签")

        task_mode = model_spec.get("task_mode", "classification")
        model_name = model_spec.get("model_name", "lda")
        model = _build_model(task_mode, model_name, model_spec.get("hyperparams", {}))
        if isinstance(model, dict):
            raise ValueError("threshold 模式不支持交叉验证")

        cv = _make_cv(cv_spec, y)
        groups = cv_spec.get("groups")
        scoring = _scoring_for_task(task_mode)
        results = cross_validate(model, X, y, cv=cv, scoring=scoring, groups=groups)

        summary = {}
        for key, value in results.items():
            if key.startswith("test_"):
                summary[key] = float(np.mean(value))

        return ok(
            "交叉验证完成",
            {
                "metrics": summary,
                "fold_results": {key: value.tolist() for key, value in results.items() if key.startswith("test_")},
                "summary": summary,
            },
        )
    except Exception as exc:
        return err("交叉验证失败", exc)


def train_model(payload: dict) -> dict:
    try:
        features_file = os.path.abspath(payload["features_file"])
        output_dir = ensure_dir(os.path.abspath(payload["output_dir"]))
        model_spec = payload.get("model_spec", {})
        training_plan = payload.get("training_plan", {})

        X, y = _load_features(features_file)
        if y.size == 0 and model_spec.get("task_mode", "classification") != "detection":
            raise ValueError("训练缺少标签")

        task_mode = model_spec.get("task_mode", "classification")
        model_name = model_spec.get("model_name", "lda")
        hyperparams = model_spec.get("hyperparams", {})
        model = _build_model(task_mode, model_name, hyperparams)

        cv_result = None
        if training_plan.get("run_cv", True) and not isinstance(model, dict):
            cv_payload = {
                "features_file": features_file,
                "model_spec": model_spec,
                "cv_spec": training_plan.get("cv_spec", {"type": "stratified_kfold", "n_splits": 5}),
            }
            cv_result = cross_validate_model(cv_payload)

        if isinstance(model, dict) and model["type"] == "threshold":
            score = np.mean(X, axis=1)
            y_pred = (score >= float(model["threshold"])).astype(int)
        else:
            model.fit(X, y)
            y_pred = model.predict(X)

        metrics = {}
        if task_mode == "classification":
            metrics = {
                "accuracy": float(accuracy_score(y, y_pred)),
                "balanced_accuracy": float(balanced_accuracy_score(y, y_pred)),
                "f1_weighted": float(f1_score(y, y_pred, average="weighted")),
                "confusion_matrix": confusion_matrix(y, y_pred).tolist(),
            }
        elif task_mode == "regression":
            metrics = {
                "mae": float(mean_absolute_error(y, y_pred)),
                "rmse": float(np.sqrt(mean_squared_error(y, y_pred))),
                "r2": float(r2_score(y, y_pred)),
            }
        else:
            metrics = {"n_samples": int(len(X))}

        base_name = basename_without_suffix(features_file, "_features")
        model_file = os.path.join(output_dir, f"{base_name}_{task_mode}_{model_name}.joblib")
        metadata_file = os.path.join(output_dir, f"{base_name}_{task_mode}_{model_name}_metadata.json")

        joblib.dump(model, model_file)
        metadata = {
            "task_mode": task_mode,
            "model_name": model_name,
            "hyperparams": hyperparams,
            "training_metrics": metrics,
            "cv_results": cv_result.get("data", {}) if cv_result and cv_result["status"] == "success" else {},
            "channel_names": payload.get("channel_names", []),
            "sfreq": payload.get("sfreq"),
            "preprocess_spec": payload.get("preprocess_spec", {}),
            "segment_spec": payload.get("segment_spec", {}),
            "feature_spec": payload.get("feature_spec", {}),
            "label_map": payload.get("label_map", {}),
            "task_spec": payload.get("task_spec", {}),
        }
        save_json(metadata, metadata_file)

        return ok(
            "模型训练完成",
            {
                "model_file": model_file,
                "model_metadata_file": metadata_file,
                "training_metrics": metrics,
                "cv_results": metadata["cv_results"],
                "label_map": metadata["label_map"],
            },
        )
    except Exception as exc:
        return err("模型训练失败", exc)


def predict_with_model(payload: dict) -> dict:
    try:
        model_file = os.path.abspath(payload["model_file"])
        features_file = os.path.abspath(payload["features_file"])
        label_map = payload.get("label_map", {})

        model = joblib.load(model_file)
        X, _ = _load_features(features_file)

        if isinstance(model, dict) and model.get("type") == "threshold":
            score = np.mean(X, axis=1)
            y_pred = (score >= float(model["threshold"])).astype(int)
            probabilities = score.tolist()
        else:
            y_pred = model.predict(X)
            if hasattr(model, "predict_proba"):
                probabilities = model.predict_proba(X).tolist()
            else:
                probabilities = None

        predicted_codes = [int(item) if str(item).isdigit() else item for item in y_pred]
        predicted_labels = [label_map.get(str(item), str(item)) for item in y_pred]

        return ok(
            "模型预测完成",
            {
                "predicted_labels": predicted_labels,
                "predicted_codes": predicted_codes,
                "probabilities": probabilities,
                "n_predictions": int(len(y_pred)),
            },
        )
    except Exception as exc:
        return err("模型预测失败", exc)


def run_full_inference_pipeline(payload: dict) -> dict:
    try:
        input_file = os.path.abspath(payload["input_file"])
        model_bundle = payload["model_bundle"]
        output_dir = ensure_dir(os.path.abspath(payload["output_dir"]))

        model_metadata = load_json(model_bundle["metadata_file"])
        inspect_result = inspect_eeg_file({"input_file": input_file})
        if inspect_result["status"] != "success":
            return inspect_result

        compatibility = validate_model_compatibility(
            {
                "metadata_file": model_bundle["metadata_file"],
                "input_dataset_spec": inspect_result["data"],
                "preprocess_spec": model_metadata.get("preprocess_spec", {}),
                "segment_spec": model_metadata.get("segment_spec", {}),
                "feature_spec": model_metadata.get("feature_spec", {}),
            }
        )
        if compatibility["status"] != "success":
            return compatibility

        preprocess_result = preprocess_eeg_signal(
            {
                "input_file": input_file,
                "output_dir": output_dir,
                "preprocess_spec": model_metadata.get("preprocess_spec", {}),
            }
        )
        if preprocess_result["status"] != "success":
            return preprocess_result

        preprocessed_file = preprocess_result["data"]["preprocessed_file"]
        segment_spec = model_metadata.get("segment_spec", {})
        if segment_spec.get("mode") == "windows":
            segment_result = segment_by_windows(
                {
                    "input_file": preprocessed_file,
                    "output_dir": output_dir,
                    "segment_spec": segment_spec,
                    "label_source_config": payload.get("label_source_config", {}),
                }
            )
            input_data = segment_result["data"]["segments_file"] if segment_result["status"] == "success" else None
        else:
            segment_result = segment_by_events(
                {
                    "input_file": preprocessed_file,
                    "output_dir": output_dir,
                    "event_map": model_metadata.get("task_spec", {}).get("event_map", {}),
                    "segment_spec": segment_spec,
                }
            )
            input_data = segment_result["data"]["epochs_file"] if segment_result["status"] == "success" else None

        if segment_result["status"] != "success":
            return segment_result

        feature_spec = model_metadata.get("feature_spec", {})
        transformer_file = model_bundle.get("transformer_file")
        if transformer_file:
            feature_result = transform_features(
                {
                    "input_data": input_data,
                    "output_dir": output_dir,
                    "transformer_file": transformer_file,
                    "feature_spec": feature_spec,
                }
            )
        else:
            feature_result = extract_features(
                {
                    "input_data": input_data,
                    "output_dir": output_dir,
                    "feature_spec": feature_spec,
                    "fit_mode": "transform",
                }
            )
        if feature_result["status"] != "success":
            return feature_result

        predict_result = predict_with_model(
            {
                "model_file": model_bundle["model_file"],
                "features_file": feature_result["data"]["features_file"],
                "label_map": model_metadata.get("label_map", {}),
            }
        )
        if predict_result["status"] != "success":
            return predict_result

        return ok(
            "完整推理流程完成",
            {
                "prediction_result": predict_result["data"],
                "intermediate_files": {
                    "preprocessed_file": preprocessed_file,
                    "segment_output": input_data,
                    "features_file": feature_result["data"]["features_file"],
                },
                "compatibility_report": compatibility["data"],
            },
            warnings=compatibility.get("warnings", []),
        )
    except Exception as exc:
        return err("完整推理流程失败", exc)
