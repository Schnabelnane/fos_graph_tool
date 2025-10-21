"""
Signal-Processing Filter für Graph-Daten.
"""
import numpy as np
import pandas as pd
from scipy import signal
from typing import Union


def apply_gaussian_filter(
        data: Union[pd.Series, np.ndarray],
        window: int = 10,
        std: float = 0.5
) -> np.ndarray:
    """
    Wendet Gaussian Rolling Window Filter an.

    Args:
        data: Input-Daten (Series oder Array)
        window: Fenstergröße
        std: Standardabweichung

    Returns:
        Gefilterte Daten als numpy array
    """
    if isinstance(data, np.ndarray):
        data = pd.Series(data)

    filtered = data.rolling(
        window=window,
        win_type="gaussian",
        center=True
    ).mean(std=std)

    # NaN-Werte am Rand mit Original füllen
    filtered = filtered.fillna(data)

    return filtered.values


def apply_savgol_filter(
        data: Union[pd.Series, np.ndarray],
        window: int = 11,
        polyorder: int = 3
) -> np.ndarray:
    """
    Wendet Savitzky-Golay Filter an.

    Args:
        data: Input-Daten
        window: Fenstergröße (muss ungerade sein)
        polyorder: Polynomial-Ordnung

    Returns:
        Gefilterte Daten als numpy array

    Raises:
        ValueError: Wenn window gerade oder polyorder >= window
    """
    if isinstance(data, pd.Series):
        data = data.values

    if window % 2 == 0:
        window += 1  # Force ungerade

    if polyorder >= window:
        polyorder = window - 1

    return signal.savgol_filter(
        data,
        window_length=window,
        polyorder=polyorder,
        mode="nearest"
    )


def calculate_mean_over_samples(
        df: pd.DataFrame,
        start_sample: int,
        count: int
) -> pd.Series:
    """
    Berechnet Mittelwert über mehrere Samples.

    Args:
        df: DataFrame mit Samples als Rows
        start_sample: Start-Index
        count: Anzahl zu mittelnder Samples

    Returns:
        Series mit gemittelten Werten
    """
    end_sample = min(start_sample + count, len(df))
    return df.iloc[start_sample:end_sample].mean(axis=0)


def remove_outliers_iqr(
    data: pd.Series,
    factor: float = 1.5
) -> pd.Series:
    """
    Entfernt Ausreißer basierend auf IQR:
      - Q1 = 25%-Quantil
      - Q3 = 75%-Quantil
      - IQR = Q3 - Q1
      - Akzeptierter Bereich: [Q1 - factor*IQR, Q3 + factor*IQR]
    Alle außerhalb werden auf NaN gesetzt.

    Args:
        data: Input-Daten
        factor: Multiplikator (üblich 1.5)

    Returns:
        Series mit NaN an Ausreißer-Positionen
    """
    q1 = data.quantile(0.25)
    q3 = data.quantile(0.75)
    iqr = q3 - q1
    lower = q1 - factor * iqr
    upper = q3 + factor * iqr
    mask = data.between(lower, upper)
    return data.where(mask, other=np.nan)


def remove_outliers_zscore(
    data: pd.Series,
    threshold: float = 3.0
) -> pd.Series:
    """
    Entfernt Ausreißer basierend auf z-Score:
      z = (x - μ) / σ
    Alle mit |z| > threshold werden auf NaN gesetzt.

    Args:
        data: Input-Daten
        threshold: z-Schwelle (üblich 3.0)

    Returns:
        Series mit NaN an Ausreißer-Positionen
    """
    mean = data.mean()
    std = data.std()
    z_scores = (data - mean) / std
    mask = z_scores.abs() <= threshold
    return data.where(mask, other=np.nan)
