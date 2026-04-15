from collections import Counter

try:
    from .utils import ok, err, load_json
except ImportError:
    from utils import ok, err, load_json


TASK_MIN_SFREQ = {
    "motor_imagery": 128,
    "motor_execution": 128,
    "erp": 128,
    "p300": 128,
    "ssvep": 250,
    "sleep_staging": 100,
    "seizure_detection": 100,
    "fatigue_detection": 100,
}


def validate_dataset(payload: dict) -> dict:
    try:
        dataset_spec = payload.get("dataset_spec", {})
        task_spec = payload.get("task_spec", {})
        event_table = payload.get("event_table", {})
        label_table = payload.get("label_table", {})

        task_type = task_spec.get("task_type", "generic_epoch_classification")
        task_mode = task_spec.get("task_mode", "classification")
        sfreq = float(dataset_spec.get("sfreq", 0))
        channel_types = dataset_spec.get("channel_types", [])
        channel_names = dataset_spec.get("channel_names", [])
        n_channels = int(dataset_spec.get("n_channels", len(channel_names)))

        warnings = []
        blocking_issues = []

        if "eeg" not in {str(item).lower() for item in channel_types}:
            blocking_issues.append("输入数据缺少 EEG 通道")

        if sfreq <= 0:
            blocking_issues.append("采样率无效")

        min_sfreq = TASK_MIN_SFREQ.get(task_type, 100)
        if sfreq and sfreq < min_sfreq:
            warnings.append(f"当前采样率 {sfreq}Hz 可能低于 {task_type} 推荐值 {min_sfreq}Hz")

        if n_channels < 2:
            blocking_issues.append("有效通道数过少")

        event_counts = event_table.get("event_counts", {})
        class_counts = label_table.get("class_counts", {})
        combined_counts = class_counts or event_counts

        if task_mode in {"classification", "detection"}:
            if len(combined_counts) < 2:
                blocking_issues.append("类别数量不足，无法进行分类或检测建模")
            elif min(combined_counts.values()) < 5:
                warnings.append("存在类别样本数过少的情况")

        if task_mode == "regression" and not label_table.get("labels"):
            blocking_issues.append("回归任务缺少连续标签")

        if task_type in {"erp", "p300", "ssvep", "motor_imagery", "motor_execution"} and not event_counts:
            blocking_issues.append(f"{task_type} 缺少事件信息，无法做事件切分")

        if task_type in {"sleep_staging", "seizure_detection"} and not (event_counts or class_counts):
            warnings.append("长时任务建议提供窗口级或时序标签")

        repeated_names = [name for name, count in Counter(channel_names).items() if count > 1]
        if repeated_names:
            warnings.append(f"发现重复通道名: {repeated_names}")

        is_valid = not blocking_issues
        next_step = "preprocess_eeg_signal" if is_valid else "fix_dataset_or_task_spec"

        return ok(
            "数据集校验完成",
            {
                "is_valid": is_valid,
                "blocking_issues": blocking_issues,
                "warnings": warnings,
                "recommended_next_step": next_step,
            },
            warnings=warnings,
        )
    except Exception as exc:
        return err("数据集校验失败", exc)


def validate_model_compatibility(payload: dict) -> dict:
    try:
        metadata_file = payload.get("metadata_file")
        model_metadata = payload.get("model_metadata")
        if metadata_file:
            model_metadata = load_json(metadata_file)
        if not model_metadata:
            raise ValueError("metadata_file 或 model_metadata 至少提供一个")

        input_dataset_spec = payload.get("input_dataset_spec", {})
        preprocess_spec = payload.get("preprocess_spec", {})
        segment_spec = payload.get("segment_spec", {})
        feature_spec = payload.get("feature_spec", {})

        mismatch_items = []
        warnings = []

        trained_channels = model_metadata.get("channel_names", [])
        input_channels = input_dataset_spec.get("channel_names", [])
        if trained_channels and not set(trained_channels).issubset(set(input_channels)):
            mismatch_items.append("channel_names")

        trained_sfreq = model_metadata.get("sfreq")
        expected_sfreq = preprocess_spec.get("resample_sfreq", input_dataset_spec.get("sfreq"))
        if trained_sfreq is not None and expected_sfreq is not None and float(trained_sfreq) != float(expected_sfreq):
            mismatch_items.append("sfreq")

        trained_preprocess = model_metadata.get("preprocess_spec", {})
        compare_preprocess_keys = ["l_freq", "h_freq", "notch_freq", "resample_sfreq", "reference"]
        for key in compare_preprocess_keys:
            trained_value = trained_preprocess.get(key)
            input_value = preprocess_spec.get(key)
            if trained_value is not None and input_value is not None and trained_value != input_value:
                mismatch_items.append(f"preprocess.{key}")

        trained_segment = model_metadata.get("segment_spec", {})
        for key in ["mode", "tmin", "tmax", "window_sec", "stride_sec"]:
            trained_value = trained_segment.get(key)
            input_value = segment_spec.get(key)
            if trained_value is not None and input_value is not None and trained_value != input_value:
                mismatch_items.append(f"segment.{key}")

        trained_feature = model_metadata.get("feature_spec", {})
        if trained_feature.get("method") and feature_spec.get("method"):
            if trained_feature["method"] != feature_spec["method"]:
                mismatch_items.append("feature.method")

        is_compatible = not mismatch_items
        if not is_compatible:
            warnings.append("输入数据与模型训练时的配置不一致")

        return ok(
            "模型兼容性校验完成",
            {
                "is_compatible": is_compatible,
                "mismatch_items": mismatch_items,
                "warnings": warnings,
            },
            warnings=warnings,
        )
    except Exception as exc:
        return err("模型兼容性校验失败", exc)
