import json
import os

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    cohen_kappa_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
)

try:
    from .models import run_full_inference_pipeline
    from .utils import ok, err, ensure_dir, save_json
except ImportError:
    from models import run_full_inference_pipeline
    from utils import ok, err, ensure_dir, save_json


def evaluate_predictions(payload: dict) -> dict:
    try:
        y_true = np.asarray(payload["y_true"])
        y_pred = np.asarray(payload["y_pred"])
        y_score = payload.get("y_score")
        evaluation_spec = payload.get("evaluation_spec", {})
        task_mode = evaluation_spec.get("task_mode", "classification")

        metrics = {}
        per_class_metrics = {}
        matrix = None

        if task_mode == "classification":
            metrics = {
                "accuracy": float(accuracy_score(y_true, y_pred)),
                "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
                "precision_weighted": float(precision_score(y_true, y_pred, average="weighted", zero_division=0)),
                "recall_weighted": float(recall_score(y_true, y_pred, average="weighted", zero_division=0)),
                "f1_weighted": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
                "kappa": float(cohen_kappa_score(y_true, y_pred)),
            }
            matrix = confusion_matrix(y_true, y_pred).tolist()
            labels = np.unique(y_true)
            for label in labels:
                mask_true = (y_true == label).astype(int)
                mask_pred = (y_pred == label).astype(int)
                per_class_metrics[str(label)] = {
                    "precision": float(precision_score(mask_true, mask_pred, zero_division=0)),
                    "recall": float(recall_score(mask_true, mask_pred, zero_division=0)),
                    "f1": float(f1_score(mask_true, mask_pred, zero_division=0)),
                }
            if y_score is not None and len(np.unique(y_true)) == 2:
                score_array = np.asarray(y_score)
                if score_array.ndim == 2 and score_array.shape[1] >= 2:
                    score_array = score_array[:, 1]
                metrics["auc"] = float(roc_auc_score(y_true, score_array))
        elif task_mode == "regression":
            metrics = {
                "mae": float(mean_absolute_error(y_true, y_pred)),
                "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
                "r2": float(r2_score(y_true, y_pred)),
            }
        elif task_mode == "detection":
            y_true = y_true.astype(int)
            y_pred = y_pred.astype(int)
            tp = int(np.sum((y_true == 1) & (y_pred == 1)))
            tn = int(np.sum((y_true == 0) & (y_pred == 0)))
            fp = int(np.sum((y_true == 0) & (y_pred == 1)))
            fn = int(np.sum((y_true == 1) & (y_pred == 0)))
            metrics = {
                "sensitivity": float(tp / (tp + fn + 1e-12)),
                "specificity": float(tn / (tn + fp + 1e-12)),
                "false_alarm_rate": float(fp / (fp + tn + 1e-12)),
            }
            matrix = [[tn, fp], [fn, tp]]
        else:
            raise ValueError(f"不支持的评估模式: {task_mode}")

        return ok(
            "预测评估完成",
            {
                "metrics": metrics,
                "confusion_matrix": matrix,
                "per_class_metrics": per_class_metrics,
            },
        )
    except Exception as exc:
        return err("预测评估失败", exc)


def evaluate_model_on_dataset(payload: dict) -> dict:
    try:
        inference_result = run_full_inference_pipeline(
            {
                "input_file": payload["input_file"],
                "model_bundle": payload["model_bundle"],
                "output_dir": payload["output_dir"],
                "label_source_config": payload.get("label_source_config", {}),
            }
        )
        if inference_result["status"] != "success":
            return inference_result

        y_true = payload.get("y_true")
        if y_true is None:
            raise ValueError("evaluate_model_on_dataset 需要提供 y_true")

        prediction_data = inference_result["data"]["prediction_result"]
        evaluation_result = evaluate_predictions(
            {
                "y_true": y_true,
                "y_pred": prediction_data["predicted_codes"],
                "y_score": prediction_data.get("probabilities"),
                "evaluation_spec": payload.get("evaluation_spec", {}),
            }
        )
        if evaluation_result["status"] != "success":
            return evaluation_result

        return ok(
            "模型数据集评估完成",
            {
                "evaluation_result": evaluation_result["data"],
                "compatibility_report": inference_result["data"]["compatibility_report"],
            },
        )
    except Exception as exc:
        return err("模型数据集评估失败", exc)


def generate_eeg_report(payload: dict) -> dict:
    try:
        output_dir = ensure_dir(os.path.abspath(payload["output_dir"]))
        report_name = payload.get("report_name", "eeg_report")
        report_json = {
            "dataset_summary": payload.get("dataset_summary", {}),
            "preprocess_summary": payload.get("preprocess_summary", {}),
            "segment_summary": payload.get("segment_summary", {}),
            "feature_summary": payload.get("feature_summary", {}),
            "model_summary": payload.get("model_summary", {}),
            "evaluation_summary": payload.get("evaluation_summary", {}),
            "risks": payload.get("risks", []),
        }

        lines = [
            "EEG Report",
            f"dataset: {json.dumps(report_json['dataset_summary'], ensure_ascii=False)}",
            f"preprocess: {json.dumps(report_json['preprocess_summary'], ensure_ascii=False)}",
            f"segment: {json.dumps(report_json['segment_summary'], ensure_ascii=False)}",
            f"feature: {json.dumps(report_json['feature_summary'], ensure_ascii=False)}",
            f"model: {json.dumps(report_json['model_summary'], ensure_ascii=False)}",
            f"evaluation: {json.dumps(report_json['evaluation_summary'], ensure_ascii=False)}",
            f"risks: {json.dumps(report_json['risks'], ensure_ascii=False)}",
        ]
        report_text = "\n".join(lines)

        json_path = os.path.join(output_dir, f"{report_name}.json")
        text_path = os.path.join(output_dir, f"{report_name}.txt")
        save_json(report_json, json_path)
        with open(text_path, "w", encoding="utf-8") as file_obj:
            file_obj.write(report_text)

        return ok(
            "报告生成完成",
            {
                "report_json": json_path,
                "report_text": text_path,
            },
        )
    except Exception as exc:
        return err("报告生成失败", exc)
