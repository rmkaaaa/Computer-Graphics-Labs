import numpy as np


def to_gray(rgb):
    rgb = np.asarray(rgb, dtype=np.uint8)
    if rgb.ndim != 3 or rgb.shape[2] != 3:
        raise ValueError("Ожидается RGB-массив H×W×3")
    r, g, b = rgb[:, :, 0].astype(np.float64), rgb[:, :, 1].astype(np.float64), rgb[:, :, 2].astype(np.float64)
    return np.clip(np.rint(0.299 * r + 0.587 * g + 0.114 * b), 0, 255).astype(np.uint8)


def _kernel_size(size):
    size = int(size)
    if not 3 <= size <= 51 or size % 2 == 0:
        raise ValueError("Размер ядра должен быть нечётным от 3 до 51")
    return size


def _convolve_axis(arr, kernel, axis, check_cancel=None):
    radius = len(kernel) // 2
    pads = [(0, 0)] * arr.ndim
    pads[axis] = (radius, radius)
    padded = np.pad(arr, pads, mode="edge")
    out = np.zeros_like(arr, dtype=np.float64)
    for offset, weight in enumerate(kernel):
        if check_cancel:
            check_cancel()
        index = [slice(None)] * arr.ndim
        index[axis] = slice(offset, offset + arr.shape[axis])
        out += weight * padded[tuple(index)]
    return out


def _separable_filter(rgb, kernel, check_cancel=None):
    src = np.asarray(rgb, dtype=np.float64)
    tmp = _convolve_axis(src, kernel, 1, check_cancel)
    out = _convolve_axis(tmp, kernel, 0, check_cancel)
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)


def box_filter(rgb, size=5, check_cancel=None):
    size = _kernel_size(size)
    kernel = np.ones(size, dtype=np.float64) / size
    return _separable_filter(rgb, kernel, check_cancel)


def gaussian_filter(rgb, size=5, sigma=1.2, check_cancel=None):
    size = _kernel_size(size)
    sigma = float(sigma)
    if sigma <= 0:
        raise ValueError("Sigma должна быть положительной")
    x = np.arange(-(size // 2), size // 2 + 1, dtype=np.float64)
    kernel = np.exp(-(x * x) / (2.0 * sigma * sigma))
    kernel /= kernel.sum()
    return _separable_filter(rgb, kernel, check_cancel)


def histogram(gray):
    return np.bincount(np.asarray(gray, dtype=np.uint8).ravel(), minlength=256)


def otsu_threshold(gray):
    counts = histogram(gray).astype(np.float64)
    total = counts.sum()
    if total == 0:
        raise ValueError("Пустое изображение")
    p = counts / total
    w0 = np.cumsum(p)
    mu0sum = np.cumsum(p * np.arange(256))
    mu_total = mu0sum[-1]
    denom = w0 * (1.0 - w0)
    variance = np.zeros(256, dtype=np.float64)
    valid = denom > 0
    variance[valid] = (mu_total * w0[valid] - mu0sum[valid]) ** 2 / denom[valid]
    if not np.any(valid):
        return int(np.flatnonzero(counts)[0])
    maximum = variance.max()
    candidates = np.flatnonzero(valid & np.isclose(variance, maximum, rtol=1e-12, atol=1e-15))
    return int(candidates[0])


def isodata_threshold(gray):
    counts = histogram(gray).astype(np.float64)
    levels = np.arange(256, dtype=np.float64)
    nonzero = np.flatnonzero(counts)
    if len(nonzero) == 0:
        raise ValueError("Пустое изображение")
    if len(nonzero) == 1:
        return int(nonzero[0])
    t = (float(nonzero[0]) + float(nonzero[-1])) / 2
    for _ in range(256):
        lower = levels <= t
        n0, n1 = counts[lower].sum(), counts[~lower].sum()
        if n0 == 0 or n1 == 0:
            break
        mean0 = np.dot(counts[lower], levels[lower]) / n0
        mean1 = np.dot(counts[~lower], levels[~lower]) / n1
        next_t = (mean0 + mean1) / 2
        if abs(next_t - t) < 0.5:
            t = next_t
            break
        t = next_t
    return int(np.floor(t))


def binary_threshold(gray, threshold):
    return np.where(np.asarray(gray) > threshold, 255, 0).astype(np.uint8)


def adaptive_mean_threshold(gray, window=21, c=7.0, check_cancel=None):
    window = _kernel_size(window)
    gray = np.asarray(gray, dtype=np.uint8)
    if gray.ndim != 2:
        raise ValueError("Ожидается одноканальное изображение")
    radius = window // 2
    padded = np.pad(gray.astype(np.float64), ((radius, radius), (radius, radius)), mode="edge")
    if check_cancel:
        check_cancel()
    integral = np.pad(padded, ((1, 0), (1, 0)), mode="constant").cumsum(0).cumsum(1)
    if check_cancel:
        check_cancel()
    sums = (integral[window:, window:] - integral[:-window, window:]
            - integral[window:, :-window] + integral[:-window, :-window])
    local_mean = sums / (window * window)
    if check_cancel:
        check_cancel()
    return np.where(gray.astype(np.float64) > local_mean - float(c), 255, 0).astype(np.uint8)


def process(rgb, method, size=5, sigma=1.2, window=21, c=7.0, check_cancel=None):
    if check_cancel:
        check_cancel()
    if method == "Усредняющий фильтр":
        return box_filter(rgb, size, check_cancel), "Усредняющий фильтр"
    if method == "Гауссов фильтр":
        return gaussian_filter(rgb, size, sigma, check_cancel), "Гауссов фильтр"
    gray = to_gray(rgb)
    if check_cancel:
        check_cancel()
    if method == "Оцу (глобальный порог)":
        t = otsu_threshold(gray)
        if check_cancel:
            check_cancel()
        return binary_threshold(gray, t), f"Порог Оцу: {t}"
    if method == "Isodata (глобальный порог)":
        t = isodata_threshold(gray)
        if check_cancel:
            check_cancel()
        return binary_threshold(gray, t), f"Порог Isodata: {t}"
    if method == "Адаптивный порог (локальное среднее)":
        return adaptive_mean_threshold(gray, window, c, check_cancel), f"Окно {window}×{window}; C={c:g}"
    raise ValueError("Неизвестный метод")
