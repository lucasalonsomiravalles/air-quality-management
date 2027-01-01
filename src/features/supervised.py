import pandas as pd


def make_supervised_frame(series: pd.Series, horizon: int) -> pd.DataFrame:
    features = pd.DataFrame(index=series.index)
    features["target"] = series.shift(-horizon)
    features["target_date"] = series.index + pd.DateOffset(months=horizon)
    features["lag_0"] = series
    for lag in (1, 2, 3, 12):
        features[f"lag_{lag}"] = series.shift(lag)
    features["rolling_3"] = series.shift(1).rolling(3, min_periods=3).mean()
    features["rolling_6"] = series.shift(1).rolling(6, min_periods=6).mean()
    features["target_month"] = features["target_date"].dt.month
    features["target_year"] = features["target_date"].dt.year
    features["seasonal_naive"] = series.shift(12 - horizon)
    return features


def walk_forward_training_rows(frame: pd.DataFrame, origin: pd.Timestamp) -> pd.DataFrame:
    return frame.loc[
        frame["target"].notna()
        & frame["target_date"].notna()
        & (frame["target_date"] <= origin)
        & (frame.index < origin)
    ]
