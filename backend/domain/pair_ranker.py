import numpy as np
from sklearn.linear_model import LogisticRegression

from domain.pair_features import FIELDS


def fit(history):
    pairs=np.asarray([[row[field] for field in FIELDS] for row in history])
    # Paired inverses teach the same ranking direction, with no free intercept.
    labels=np.asarray([int(row["accepted"]) for row in history])
    # The solver is fixed (lbfgs) and the paired dataset is deterministic, so
    # re-fitting on the same comparison standard yields identical coefficients.
    return LogisticRegression(fit_intercept=False,max_iter=300).fit(
        np.concatenate([pairs,-pairs]),np.concatenate([labels,1-labels])
    )


def score(model,features):
    return round(float(model.predict_proba([features])[0][1]),6)


def scores(model, feature_rows):
    """Batch probability scoring; values match repeated :func:`score` calls."""
    if not feature_rows:
        return []
    probs = model.predict_proba(np.asarray(feature_rows, dtype=float))[:, 1]
    return [round(float(value), 6) for value in probs]
