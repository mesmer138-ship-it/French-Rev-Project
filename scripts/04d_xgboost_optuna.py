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
tain_val = pd.read_csv(f'{DRIVE}/pca_train_val.csv', low_memory = False)
test = pd.read_csv(f'{DRIVE}/pca_held_out_test.csv', low_memory = False)
feature_cols = ['date_numeric', 'encoded_social_class'] + [f'pca_{i}' for i in range(50)]
X_all, y_all, groups = train_val[feature_cols], train_val['target'], train_val['cluster_id']

# How the search was run: each trial proposes one set of settings and returns its mean CV AUC.
def objective(trial):
  params = 
  {
     'max_depth': trail.suggest_int('max_depth',3,8),
    
  }
