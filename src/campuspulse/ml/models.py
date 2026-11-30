from sklearn.ensemble import ExtraTreesClassifier, ExtraTreesRegressor


def get_optimized_regressor(random_state=42):
    """
    Returns the optimized ExtraTreesRegressor based on Phase 4.5 results.
    """
    return ExtraTreesRegressor(
        n_estimators=200,
        max_depth=None,
        min_samples_leaf=1,
        min_samples_split=2,
        random_state=random_state
    )

def get_optimized_classifier(random_state=42):
    """
    Returns the optimized ExtraTreesClassifier based on Phase 4.5 results.
    """
    return ExtraTreesClassifier(
        n_estimators=200,
        max_depth=None,
        min_samples_split=2,
        class_weight='balanced',
        random_state=random_state
    )
