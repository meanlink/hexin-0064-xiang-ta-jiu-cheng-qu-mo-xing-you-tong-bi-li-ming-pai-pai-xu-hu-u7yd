import numpy as np
from sklearn.linear_model import LogisticRegression

from domain.pair_features import FIELDS


def fit(history):
    pairs=np.asarray([[row[field] for field in FIELDS] for row in history])
    # Paired inverses teach the same ranking direction, with no free intercept.
    labels=np.asarray([int(row["accepted"]) for row in history])
    return LogisticRegression(fit_intercept=False,max_iter=300).fit(
        np.concatenate([pairs,-pairs]),np.concatenate([labels,1-labels])
    )


def score(model,features):
    return round(float(model.predict_proba([features])[0][1]),6)
