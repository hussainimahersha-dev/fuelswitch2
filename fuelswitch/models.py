"""Screening model: rank who is likely to pass BEFORE asking about fuel spend.

It predicts the result of our own lending rule, not loan repayment. No repayment data exists.
It only orders outreach; it never approves or refuses anyone.
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import config as C

# Nothing here uses fuel spend or litres. Gender and age are deliberately left out.
NUMERIC = ["q305_1", "q305_3", "q305_4", "q211", "q212", "q210", "q214", "q217", "q307_3", "q404"]


def features(g):
    x = g[NUMERIC].astype(float).copy()
    for c in ["q211", "q212", "q210"]:
        x[c] = np.log1p(x[c].clip(lower=0))
    x = x.fillna(x.median())
    kinds = g[[c for c in g.columns if c.startswith("q201__")]].astype(float)
    states = pd.get_dummies(g.state).astype(float).reindex(columns=sorted(C.STATE_CITY), fill_value=0)
    area = pd.get_dummies(g.urca_cat).astype(float)
    return pd.concat([x, kinds, states, area], axis=1)


def new_model():
    return make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=5000))


def train(g, passed):
    x, y = features(g), passed.astype(int)
    cv = StratifiedKFold(5, shuffle=True, random_state=C.SEED)
    oof = cross_val_predict(new_model(), x, y, cv=cv, method="predict_proba")[:, 1]
    top = np.argsort(-oof)[: len(oof) // 3]
    metrics = {
        "auc": float(roc_auc_score(y, oof)),
        "top_third_pass_rate": float(y.iloc[top].mean()),
        "all_pass_rate": float(y.mean()),
        "n": int(len(y)),
    }
    model = new_model().fit(x, y)
    return model, oof, metrics
