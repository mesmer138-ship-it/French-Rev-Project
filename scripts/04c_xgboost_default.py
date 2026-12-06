# XGBoost with default settings (plus class weighting) and no tuning.
# 5-fold cross validation grouped by cluster_id, then once on the held-out test set.
# scale_pos_weight = non-executed rows / executed rows, XGBoost's way of balancing the classes.
# Expected: CV AUC 0.878, test AUC 0.857

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, accuracy_score

DRIVE = 'data'
tv = pd.read_csv(f'{DRIVE}/pca_train_val.csv', low_memory=False)
te = pd.read_csv(f'{DRIVE}/pca_held_out_test.csv', low_memory=False)
pcs = [f'pca_{i}' for i in range(50)]
ALL = ['date_numeric', 'encoded_social_class'] + pcs

X_train, y_train = tv[ALL], tv['target']
X_test, y_test = te[ALL], te['target']

spw = (y_train == 0).sum() / (y_train == 1).sum()
model = xgb.XGBClassifier(random_state=42, scale_pos_weight=spw)

cv = list(GroupKFold(n_splits=5).split(X_train, y_train, tv['cluster_id']))
fold_aucs = []
for train_idx, val_idx in cv:
  model.fit(X_train.iloc[train_idx], y_train.iloc[train_idx])
  preds = model.predict_proba(X_train.iloc[val_idx])[:,1]
  fold_aucs.append(roc_auc_score(y_train.iloc[val_idx], preds))
print(f"Fold AUCs: {np.round(fold_aucs, 4)}")
print(f"CV AUC mean: {np.mean(fold_aucs):.4f}, std: {np.std(fold_aucs):.4f}")

model.fit(X_train, y_train)
test_preds = model.predict_proba(X_test)[:,1]
print(f"Test AUC: {roc_auc_score(y_test, test_preds):.4f"}")
print(f"Accuracy: {accuracy_score(y_test, test_preds >= 0.5):.4f}")
