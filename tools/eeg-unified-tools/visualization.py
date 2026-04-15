import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mne
import numpy as np

try:
    from .io_tools import _load_raw
    from .utils import ok, err, ensure_dir, basename_without_suffix
except ImportError:
    from io_tools import _load_raw
    from utils import ok, err, ensure_dir, basename_without_suffix


def _figure_path(output_dir: str, stem: str, name: str, fmt: str) -> str:
    return os.path.join(output_dir, f"{stem}_{name}.{fmt}")


def _save_and_close(fig, path: str, dpi: int) -> str:
    fig.savefig(path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    return path


def _maybe_standard_montage(raw: mne.io.BaseRaw, montage_name: str | None) -> mne.io.BaseRaw:
    if montage_name is None or montage_name == "":
        return raw
    if raw.get_montage() is not None:
        return raw
    try:
        raw.set_montage(montage_name, match_case=False, on_missing="ignore")
    except Exception:
        pass
    return raw


def _load_as_raw_or_epochs(input_file: str):
    path_lower = input_file.lower()
    if path_lower.endswith("-epo.fif") or path_lower.endswith("_epo.fif"):
        return "epochs", mne.read_epochs(input_file, preload=True, verbose="ERROR")
    return "raw", _load_raw(input_file, preload=True)


def _pick_eeg(raw: mne.io.BaseRaw, channel_names: list | None) -> mne.io.BaseRaw:
    if channel_names:
        missing = [c for c in channel_names if c not in raw.ch_names]
        if missing:
            raise ValueError(f"通道不存在: {missing}")
        return raw.copy().pick(channel_names)
    return raw.copy().pick_types(eeg=True, meg=False, eog=False, stim=False, exclude="bads")


def _pick_epochs_eeg(epochs: mne.Epochs, channel_names: list | None) -> mne.Epochs:
    if channel_names:
        missing = [c for c in channel_names if c not in epochs.ch_names]
        if missing:
            raise ValueError(f"通道不存在: {missing}")
        return epochs.copy().pick(channel_names)
    return epochs.copy().pick_types(eeg=True, meg=False, eog=False, exclude="bads")


def plot_eeg_timeseries(payload: dict) -> dict:
    try:
        input_file = os.path.abspath(payload["input_file"])
        output_dir = ensure_dir(os.path.abspath(payload["output_dir"]))
        stem = payload.get("output_basename") or basename_without_suffix(input_file)
        fmt = payload.get("image_format", "png")
        dpi = int(payload.get("dpi", 150))
        tmin = float(payload.get("tmin_sec", 0.0))
        tmax = payload.get("tmax_sec")
        channel_names = payload.get("channel_names")

        kind, obj = _load_as_raw_or_epochs(input_file)
        if kind == "raw":
            raw = _pick_eeg(obj, channel_names)
            if tmax is None:
                tmax = min(float(tmin + 10.0), float(raw.times[-1]))
            else:
                tmax = float(tmax)
            tmax = min(tmax, float(raw.times[-1]))
            idx = raw.time_as_index([tmin, tmax])
            start, stop = int(idx[0]), int(idx[1])
            data = raw.get_data(start=start, stop=stop)
            times = raw.times[start:stop]
        else:
            epochs = obj
            if channel_names:
                epochs = epochs.copy().pick(channel_names)
            else:
                epochs = epochs.copy().pick_types(eeg=True, meg=False, eog=False, exclude="bads")
            ei = int(payload.get("epoch_idx", 0))
            if ei < 0 or ei >= len(epochs):
                raise ValueError(f"epoch_idx 越界: {ei}, 共 {len(epochs)} 段")
            ep = epochs[ei]
            data = ep.get_data()[0]
            times = ep.times
            if tmax is not None:
                mask = (times >= tmin) & (times <= float(tmax))
                data = data[:, mask]
                times = times[mask]

        n_ch, _ = data.shape
        if n_ch == 0:
            raise ValueError("没有可绘制的通道")

        std = np.clip(np.std(data, axis=1), 1e-15, None)
        spacing = float(payload.get("channel_spacing_sigma", 6.0)) * np.max(std)
        offsets = (np.arange(n_ch)[::-1] * spacing)[:, np.newaxis]
        scaled = data + offsets

        fig, ax = plt.subplots(figsize=tuple(payload.get("figsize", (12, max(4, 0.35 * n_ch)))))
        labels = raw.ch_names if kind == "raw" else epochs.ch_names
        for i in range(n_ch):
            ax.plot(times, scaled[i], lw=0.6, label=labels[i] if n_ch <= 16 else None)
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Amplitude (offset)")
        ax.set_title(f"EEG time series ({kind})")
        if n_ch <= 16:
            ax.legend(loc="upper right", fontsize=6, ncol=2)
        path = _figure_path(output_dir, stem, "timeseries", fmt)
        return ok("时域波形图已保存", {"figure_path": _save_and_close(fig, path, dpi)})
    except Exception as exc:
        return err("时域波形图绘制失败", exc)


def plot_eeg_psd(payload: dict) -> dict:
    try:
        input_file = os.path.abspath(payload["input_file"])
        output_dir = ensure_dir(os.path.abspath(payload["output_dir"]))
        stem = payload.get("output_basename") or basename_without_suffix(input_file)
        fmt = payload.get("image_format", "png")
        dpi = int(payload.get("dpi", 150))
        fmin = float(payload.get("fmin_hz", 1.0))
        fmax = float(payload.get("fmax_hz", 45.0))
        channel_names = payload.get("channel_names")

        kind, obj = _load_as_raw_or_epochs(input_file)
        if kind == "raw":
            raw = _pick_eeg(obj, channel_names)
            spectrum = raw.compute_psd(fmin=fmin, fmax=fmax, method="welch", verbose="ERROR")
        else:
            epochs = obj
            if channel_names:
                epochs = epochs.copy().pick(channel_names)
            else:
                epochs = epochs.copy().pick_types(eeg=True, meg=False, eog=False, exclude="bads")
            spectrum = epochs.compute_psd(fmin=fmin, fmax=fmax, method="welch", verbose="ERROR")

        fig = spectrum.plot(show=False, amplitude=False, dB=True)
        if isinstance(fig, list):
            fig = fig[0]
        path = _figure_path(output_dir, stem, "psd", fmt)
        return ok("功率谱密度图已保存", {"figure_path": _save_and_close(fig, path, dpi)})
    except Exception as exc:
        return err("PSD 图绘制失败", exc)


def plot_eeg_time_frequency(payload: dict) -> dict:
    try:
        input_file = os.path.abspath(payload["input_file"])
        output_dir = ensure_dir(os.path.abspath(payload["output_dir"]))
        stem = payload.get("output_basename") or basename_without_suffix(input_file)
        fmt = payload.get("image_format", "png")
        dpi = int(payload.get("dpi", 150))

        kind, obj = _load_as_raw_or_epochs(input_file)
        if kind != "epochs":
            return err(
                "时频图绘制失败",
                ValueError("时频图需要 Epochs 文件（-epo.fif / _epo.fif），请先做事件分段"),
            )

        epochs = obj.copy().pick_types(eeg=True, meg=False, eog=False, exclude="bads")
        pick_name = payload.get("pick_channel")
        if pick_name:
            epochs.pick(pick_name)
        if len(epochs.ch_names) == 0:
            raise ValueError("没有 EEG 通道用于时频")

        freqs = np.asarray(payload.get("freqs_hz", np.arange(2.0, 40.0, 2.0)), dtype=float)
        n_cycles = np.asarray(
            payload.get("n_cycles", np.maximum(freqs / 2.0, 2.0)),
            dtype=float,
        )
        if n_cycles.shape != freqs.shape:
            n_cycles = float(n_cycles.flat[0]) * np.ones_like(freqs)

        power = mne.time_frequency.tfr_morlet(
            epochs,
            freqs=freqs,
            n_cycles=n_cycles,
            average=True,
            return_itc=False,
            decim=int(payload.get("decim", 1)),
            verbose="ERROR",
        )
        baseline = payload.get("baseline")
        if baseline is not None:
            baseline = tuple(baseline)
            mode = payload.get("baseline_mode", "logratio")
        else:
            mode = payload.get("baseline_mode", "mean")
        fig = power.plot(
            [0],
            baseline=baseline,
            mode=mode,
            show=False,
            colorbar=True,
        )
        if isinstance(fig, list):
            fig = fig[0]
        path = _figure_path(output_dir, stem, "timefreq", fmt)
        return ok("时频图已保存", {"figure_path": _save_and_close(fig, path, dpi), "channel": epochs.ch_names[0]})
    except Exception as exc:
        return err("时频图绘制失败", exc)


def plot_eeg_topomap(payload: dict) -> dict:
    try:
        input_file = os.path.abspath(payload["input_file"])
        output_dir = ensure_dir(os.path.abspath(payload["output_dir"]))
        stem = payload.get("output_basename") or basename_without_suffix(input_file)
        fmt = payload.get("image_format", "png")
        dpi = int(payload.get("dpi", 150))
        montage_name = payload.get("standard_montage", "standard_1020")

        kind, obj = _load_as_raw_or_epochs(input_file)
        fmin = payload.get("band_fmin_hz")
        fmax = payload.get("band_fmax_hz")
        time_sec = payload.get("time_sec")

        if kind == "raw":
            raw = _pick_eeg(obj, payload.get("channel_names"))
            raw = _maybe_standard_montage(raw, montage_name)
            info = raw.info

            if fmin is not None and fmax is not None:
                raw_f = raw.copy().filter(l_freq=float(fmin), h_freq=float(fmax), verbose="ERROR")
                data = raw_f.get_data()
                values = np.mean(data**2, axis=1)
                title = f"Band power topomap {fmin}-{fmax} Hz"
            elif time_sec is not None:
                t = float(time_sec)
                idx = int(raw.time_as_index(t)[0])
                window = max(1, int(raw.info["sfreq"] * float(payload.get("window_sec", 0.05))))
                start = max(0, idx - window // 2)
                stop = min(raw.n_times, idx + window // 2)
                data = raw.get_data(start=start, stop=stop)
                values = np.mean(data, axis=1)
                title = f"Instantaneous topomap @ {t}s"
            else:
                return err(
                    "拓扑图绘制失败",
                    ValueError("Raw 数据需提供 band_fmin_hz+band_fmax_hz（频段功率）或 time_sec（时刻幅值）"),
                )

        else:
            if fmin is not None or fmax is not None:
                return err(
                    "拓扑图绘制失败",
                    ValueError("Epochs 上暂不支持频段功率拓扑，请使用 time_sec 绘制 ERP 时刻地形图"),
                )
            if time_sec is None:
                return err(
                    "拓扑图绘制失败",
                    ValueError("Epochs 需提供 time_sec（相对 epoch 的时间，秒）以绘制叠加平均电位地形图"),
                )
            epochs = _pick_epochs_eeg(obj, payload.get("channel_names"))
            evoked = epochs.average()
            if montage_name:
                try:
                    if evoked.get_montage() is None:
                        evoked.set_montage(montage_name, match_case=False, on_missing="ignore")
                except Exception:
                    pass
            info = evoked.info
            t = float(time_sec)
            idx = int(np.argmin(np.abs(evoked.times - t)))
            values = evoked.data[:, idx]
            title = f"ERP topomap @ {evoked.times[idx]:.3f}s"

        picks = mne.pick_types(info, eeg=True, exclude="bads")
        if len(picks) == 0:
            raise ValueError("没有带位置的 EEG 通道；请检查 montage 或电极名")

        fig, ax = plt.subplots(figsize=(5, 5))
        mne.viz.plot_topomap(values[picks], info, picks=picks, axes=ax, show=False)
        ax.set_title(title)
        path = _figure_path(output_dir, stem, "topomap", fmt)
        return ok("拓扑图已保存", {"figure_path": _save_and_close(fig, path, dpi)})
    except Exception as exc:
        return err("拓扑图绘制失败", exc)


def plot_eeg_erp(payload: dict) -> dict:
    try:
        input_file = os.path.abspath(payload["input_file"])
        output_dir = ensure_dir(os.path.abspath(payload["output_dir"]))
        stem = payload.get("output_basename") or basename_without_suffix(input_file)
        fmt = payload.get("image_format", "png")
        dpi = int(payload.get("dpi", 150))

        kind, obj = _load_as_raw_or_epochs(input_file)
        if kind != "epochs":
            return err("ERP 图绘制失败", ValueError("ERP 需要 Epochs 文件（-epo.fif / _epo.fif）"))

        epochs = obj.copy().pick_types(eeg=True, meg=False, eog=False, exclude="bads")
        channel_names = payload.get("channel_names")
        if channel_names:
            epochs.pick(channel_names)

        evoked = epochs.average()
        fig = evoked.plot(show=False, spatial_colors=True, gfp=True, time_unit="s")
        if isinstance(fig, list):
            fig = fig[0]
        path = _figure_path(output_dir, stem, "erp", fmt)
        return ok("ERP/叠加平均波形图已保存", {"figure_path": _save_and_close(fig, path, dpi)})
    except Exception as exc:
        return err("ERP 图绘制失败", exc)


def plot_eeg_connectivity(payload: dict) -> dict:
    try:
        input_file = os.path.abspath(payload["input_file"])
        output_dir = ensure_dir(os.path.abspath(payload["output_dir"]))
        stem = payload.get("output_basename") or basename_without_suffix(input_file)
        fmt = payload.get("image_format", "png")
        dpi = int(payload.get("dpi", 150))
        fmin = float(payload.get("fmin_hz", 8.0))
        fmax = float(payload.get("fmax_hz", 13.0))
        use_abs = bool(payload.get("use_absolute_correlation", True))

        kind, obj = _load_as_raw_or_epochs(input_file)
        if kind != "epochs":
            return err(
                "连接性矩阵图绘制失败",
                ValueError("连接性可视化需要 Epochs 文件"),
            )

        epochs = obj.copy().pick_types(eeg=True, meg=False, eog=False, exclude="bads")
        epochs = epochs.filter(fmin, fmax, verbose="ERROR")
        data = epochs.get_data()
        n_epo, n_ch, _ = data.shape
        if n_ch < 2:
            raise ValueError("至少需要 2 个 EEG 通道绘制连接性圆图")
        stacked = data.transpose(1, 0, 2).reshape(n_ch, n_epo * data.shape[2])
        con = np.corrcoef(stacked)
        if use_abs:
            con = np.abs(con)
        np.fill_diagonal(con, 0.0)

        out = mne.viz.plot_connectivity_circle(
            con,
            epochs.ch_names,
            n_lines=int(payload.get("n_lines", 40)),
            fontsize_title=12,
            fontsize_names=8,
            title=f"Correlation ({fmin:g}-{fmax:g} Hz)",
            show=False,
        )
        fig = out[0] if isinstance(out, tuple) else out
        path = _figure_path(output_dir, stem, "connectivity", fmt)
        return ok(
            "连接性圆图已保存",
            {"figure_path": _save_and_close(fig, path, dpi), "method": "pearson_correlation"},
        )
    except Exception as exc:
        return err("连接性矩阵图绘制失败", exc)

