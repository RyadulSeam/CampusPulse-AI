from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def get_preprocessor(numeric_features, categorical_features):
    """
    Returns a ColumnTransformer for CampusPulse data.
    """
    return ColumnTransformer(
        transformers=[
            ('num', StandardScaler(), numeric_features),
            ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), categorical_features)
        ]
    )

def create_pipeline(preprocessor, model):
    """
    Wraps a preprocessor and model in a Pipeline.
    """
    return Pipeline(steps=[
        ('preprocessor', preprocessor),
        ('model', model)
    ])
