from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor


def build_model(model_name: str):
    if model_name == "random_forest":
        return RandomForestRegressor(
            n_estimators=100,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
        )
    if model_name == "hist_gradient_boosting":
        return HistGradientBoostingRegressor(
            max_iter=80,
            learning_rate=0.1,
            max_leaf_nodes=15,
            l2_regularization=0.1,
            random_state=42,
        )
    raise ValueError(f"Unsupported model: {model_name}")
