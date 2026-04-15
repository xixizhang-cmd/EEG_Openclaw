try:
    from .features import extract_features, transform_features
    from .io_tools import extract_event_table, extract_label_table, inspect_eeg_file, summarize_dataset
    from .models import cross_validate_model, predict_with_model, run_full_inference_pipeline, train_model
    from .preprocess import clean_artifacts, detect_bad_channels, preprocess_eeg_signal
    from .reporting import evaluate_model_on_dataset, evaluate_predictions, generate_eeg_report
    from .segmentation import segment_by_events, segment_by_windows
    from .tuning import tune_eeg_pipeline, get_tuning_results, list_supported_tasks
    from .validation import validate_dataset, validate_model_compatibility
    from .visualization import (
        plot_eeg_connectivity,
        plot_eeg_erp,
        plot_eeg_psd,
        plot_eeg_time_frequency,
        plot_eeg_timeseries,
        plot_eeg_topomap,
    )
except ImportError:
    from features import extract_features, transform_features
    from io_tools import extract_event_table, extract_label_table, inspect_eeg_file, summarize_dataset
    from models import cross_validate_model, predict_with_model, run_full_inference_pipeline, train_model
    from preprocess import clean_artifacts, detect_bad_channels, preprocess_eeg_signal
    from reporting import evaluate_model_on_dataset, evaluate_predictions, generate_eeg_report
    from segmentation import segment_by_events, segment_by_windows
    from tuning import tune_eeg_pipeline, get_tuning_results, list_supported_tasks
    from validation import validate_dataset, validate_model_compatibility
    from visualization import (
        plot_eeg_connectivity,
        plot_eeg_erp,
        plot_eeg_psd,
        plot_eeg_time_frequency,
        plot_eeg_timeseries,
        plot_eeg_topomap,
    )


TOOL_REGISTRY = {
    "inspect_eeg_file": inspect_eeg_file,
    "extract_event_table": extract_event_table,
    "extract_label_table": extract_label_table,
    "summarize_dataset": summarize_dataset,
    "validate_dataset": validate_dataset,
    "validate_model_compatibility": validate_model_compatibility,
    "preprocess_eeg_signal": preprocess_eeg_signal,
    "detect_bad_channels": detect_bad_channels,
    "clean_artifacts": clean_artifacts,
    "segment_by_events": segment_by_events,
    "segment_by_windows": segment_by_windows,
    "tune_eeg_pipeline": tune_eeg_pipeline,
    "get_tuning_results": get_tuning_results,
    "list_supported_tuning_tasks": list_supported_tasks,
    "extract_features": extract_features,
    "transform_features": transform_features,
    "train_model": train_model,
    "cross_validate_model": cross_validate_model,
    "predict_with_model": predict_with_model,
    "run_full_inference_pipeline": run_full_inference_pipeline,
    "evaluate_predictions": evaluate_predictions,
    "evaluate_model_on_dataset": evaluate_model_on_dataset,
    "generate_eeg_report": generate_eeg_report,
    "plot_eeg_timeseries": plot_eeg_timeseries,
    "plot_eeg_psd": plot_eeg_psd,
    "plot_eeg_time_frequency": plot_eeg_time_frequency,
    "plot_eeg_topomap": plot_eeg_topomap,
    "plot_eeg_erp": plot_eeg_erp,
    "plot_eeg_connectivity": plot_eeg_connectivity,
}


def get_tool(name: str):
    return TOOL_REGISTRY.get(name)


def invoke_tool(name: str, payload: dict):
    tool = get_tool(name)
    if tool is None:
        return {"status": "error", "message": f"Tool {name} not found"}
    return tool(payload)


def list_tools():
    return list(TOOL_REGISTRY.keys())

