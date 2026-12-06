# XGBoost tuned with Optuna (50 trials).
# Optuna tries many XGBoost settings and scores each with 5-fold cross validations
# grouped by cluster_id, on train_val only.
# This script does not rerun the search (it took up to an hour, and a rerun would pick slightly
# different settings). It loads the saved search from data/optuna_pca.db, refits the best settings
# on all of train_val, and scores the held-out test set once.
# Expected: best CV AUC 0.878, test AUC 0.871.

import numpy as np
import pandas as pd
import optuna
import xgboost as xgb
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, accuracy_score

DRIVE = 'data'
train_val = pd.read_csv(f'{DRIVE}/pca_train_val.csv', low_memory = False)
test = pd.read_csv(f'{DRIVE}/pca_held_out_test.csv', low_memory = False)
feature_cols = ['date_numeric', 'encoded_social_class'] + [f'pca_{i}' for i in range(50)]
X_all, y_all, groups = train_val[feature_cols], train_val['target'], train_val['cluster_id']

# How the search was run: each trial proposes one set of settings and returns its mean CV AUC.
def objective(trial):
  params = {
  
     'max_depth': trial.suggest_int('max_depth',3,8),
     'min_child_weight': trial.suggest_int('min_child_weight', 1, 10),
     'gamma': trial.suggest_float('gamma', 0.0, 0.5),
     'subsample': trial.suggest_float('subsample', 0.6, 1.0),
     'colsample_bytree': trial.suggest_float('colsample_bytree', 0.6, 1.0),
     'reg_alpha': trial.suggest_float('reg_alpha', 0.0, 1.0),
     'reg_lambda': trial.suggest_float('reg_lambda', 0.5, 3.0),
     'learning_rate': trial.suggest_float('learning_rate', 0.01, 0.2),
  }
  
  fold_aucs, fold_best_iters = [], []
  for train_idx, val_idx in GroupKFold(n_splits=5).split(X_all, y_all, groups=groups):
   X_tr, X_va = X_all.iloc[train_idx], X_all.iloc[val_idx]
   y_tr, y_va = y_all.iloc[train_idx], y_all.iloc[val_idx]
   spw = (y_tr == 0).sum() / (y_tr == 1).sum()
   clf = xgb.XGBClassifier(objective = 'binary:logistic', eval_metric='error', n_estimators=300,
                          scale_pos_weight = spw, random_state=42, n_jobs=-1,
                          early_stopping_rounds=15, **params)
   clf.fit(X_tr, y_tr, eval_set = [(X_va, y_va)], verbose = False)
   fold_aucs.append(roc_auc_score(y_va, clf.predict_proba(X_va)[:,1]))
   fold_best_iters.append(clf.best_iteration)
  trial.set_user_attr('mean_best_iteration', float(np.mean(fold_best_iters)))
  return np.mean(fold_aucs)

# The search would add trials to the saved study
# study = optuna.create_study(direction='maximize', storage=f'sqlite:///{DRIVE}/optuna_pca.db',
# study_name = 'xgb_pca_wallon_tuning_four_features', load_if_exists=True)
# study.optimize(objective, n_trials=50, timeout=3600)

study = optuna.load_study(study_name='xgb_pca_wallon_tuning_four_features', storage = f'sqlite:///{DRIVE}/optuna_pca.db')
print('Trials in saved study:', len(study.trials))
print('Best CV AUC:', round(study.best_value,4))
print('Best params:', study.best_params)

# Final model: best settings, refit on all of train_val, scored once on the test set
spw = (y_all == 0).sum() / (y_all == 1).sum()
n_estimators = round(study.best_trial.user_attrs['mean_best_iteration'])
print('n_estimators:', n_estimators)

final_clf = xgb.XGBClassifier(objective = 'binary:logistic', eval_metric = 'error', n_estimators = n_estimators, scale_pos_weight = spw, random_state=42, n_jobs=-1, **study.best_params)
final_clf.fit(X_all, y_all)
test_preds = final_clf.predict_proba(test[feature_cols])[:,1]
print(f"Test AUC: {roc_auc_score(test['target'], test_preds):.4f}")
print(f"Accuracy: {accuracy_score(test['target'], test_preds >= 0.5):.4f}")




                     







