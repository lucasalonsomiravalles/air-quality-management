import unittest

import pandas as pd

from src.data_processing.pipeline import (
    build_forecasts,
    detect_mean_change_points,
    make_supervised_frame,
    walk_forward_training_rows,
)


class ModelEvaluationTests(unittest.TestCase):
    def test_only_supported_forecast_model_families_are_used(self):
        from src.data_processing.pipeline import build_model

        self.assertEqual(
            build_model("random_forest").__class__.__name__,
            "RandomForestRegressor",
        )
        self.assertEqual(
            build_model("hist_gradient_boosting").__class__.__name__,
            "HistGradientBoostingRegressor",
        )

    def test_forecasts_are_not_generated_for_stations_with_too_few_complete_rows(self):
        dates = pd.date_range("2000-01-01", periods=96, freq="MS")
        long = pd.concat([
            pd.DataFrame({
                "date": dates,
                "station_id": station_id,
                "station": station_id,
                "pm10": 20.0 + index + (dates.month / 10),
            })
            for index, station_id in enumerate(("station_a", "station_b"))
        ] + [
            pd.DataFrame({
                "date": dates[:60],
                "station_id": "station_c",
                "station": "station_c",
                "pm10": 30.0 + (dates[:60].month / 10),
            })
        ], ignore_index=True)

        _, forecasts = build_forecasts(long)

        self.assertEqual(set(forecasts["station_id"]), {"station_a", "station_b"})
        self.assertEqual(forecasts.groupby("station_id").size().to_dict(), {
            "station_a": 3,
            "station_b": 3,
        })

    def test_features_only_use_data_at_or_before_the_forecast_origin(self):
        dates = pd.date_range("2000-01-01", periods=16, freq="MS")
        series = pd.Series(range(1, 17), index=dates, dtype=float)

        supervised = make_supervised_frame(series, horizon=3)
        origin = dates[12]

        self.assertEqual(supervised.loc[origin, "target_date"], dates[15])
        self.assertEqual(supervised.loc[origin, "lag_1"], series.loc[dates[11]])
        self.assertEqual(supervised.loc[origin, "seasonal_naive"], series.loc[dates[3]])

        training = walk_forward_training_rows(supervised, origin)
        self.assertTrue((training.index < origin).all())
        self.assertTrue((training["target_date"] <= origin).all())

    def test_missing_month_is_not_imputed_into_lag_features(self):
        dates = pd.date_range("2000-01-01", periods=5, freq="MS")
        series = pd.Series([10.0, None, 12.0, 13.0, 14.0], index=dates)

        supervised = make_supervised_frame(series, horizon=1)

        self.assertTrue(pd.isna(supervised.loc[dates[2], "lag_1"]))
        self.assertTrue(pd.isna(supervised.loc[dates[3], "lag_2"]))

    def test_change_point_detection_finds_a_persistent_level_shift(self):
        values = [10.0] * 48 + [30.0] * 48

        changes = detect_mean_change_points(values, min_size=24)

        self.assertEqual(changes, [48])


if __name__ == "__main__":
    unittest.main()
