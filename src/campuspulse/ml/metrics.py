from sklearn.metrics import accuracy_score, f1_score, mean_squared_error, r2_score


def get_regression_metrics(y_true, y_pred):
    """
    Computes regression metrics.
    """
    import numpy as np
    return {
        'r2': r2_score(y_true, y_pred),
        'rmse': np.sqrt(mean_squared_error(y_true, y_pred)),
        'mae': np.mean(np.abs(y_true - y_pred))
    }

def get_classification_metrics(y_true, y_pred):
    """
    Computes classification metrics.
    """
    return {
        'accuracy': accuracy_score(y_true, y_pred),
        'f1_weighted': f1_score(y_true, y_pred, average='weighted'),
        'f1_macro': f1_score(y_true, y_pred, average='macro')
    }
