# Forward-in-time test: train only on trials before day 626 22 Prairial(10 June 1794),
# test only on trials from day 626 onward. Law of 22 prairial accelerated executions.
# A random split lets the model learn "what happened around this date" from neighbours on both sides;
# this split removes that. Three feature sets per model: all features, text only, text + class.
# Expected AUC (all/text only/ text + class):
# engineered logistic 0.749 / 0.650 / 0.748
# XGBoost Optuna      0.719 / 0.695 / 0.719
# random forest       0.681 / 0.691 / 0.698

import pandas as pd
import optuna
from xgboost import XGBClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.compose import ColumnTransformer
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler, OneHotEncoder, SplineTransformer
from sklearn.pipeline import Pipeline

DRIVE = 'data'
tv = pd.read_csv(f'{DRIVE}/pca_train_val.csv', low_memory=False)
te = pd.read_csv(f'{DRIVE}/pca_held_out_test.csv', low_memory=False)
df = pd.concat([tv,te], ignore_index = True) 

pcs = [f'pca_{i}' for i in range(50)]
CUT = 626
past = df[df['date_numeric'] < CUT]
future = df[df['date_numeric'] >= CUT]

print(f"train (before {CUT}): {len(past)} rows, {past['target'].mean():.0%} executed")
print(f"test  (from {CUT}):   {len(future)} rows, {future['target'].mean():.0%} executed")

#which column each feature group uses
COLS = {'date':['date_numeric'],'pca':pcs, 'cls':['encoded_social_class']}

#which groups each variant is allowed to see
variants = {
    'All':  ['date','pca','cls'],
    'Text only' : ['pca'],
    'Text + class': ['pca', 'cls'],
}

#XGBoost settings found by Optuna on the training data earlier
study = optuna.load_study(study_name='xgb_pca_wallon_tuning_four_features', storage=f'sqlite:///{DRIVE}/optuna_pca.db')
xgb_params = dict(study.best_params)
xgb_params.pop('scale_pos_weight',None) # recomputed below from past rows only
xgb_params.setdefault('n_estimators',98)
spw = (past['target'] == 0).sum() / (past['target'] == 1).sum()

def make_eng_logistic(groups):
  parts = []
  if 'date' in groups: parts.append(('date', SplineTransformer(n_knots=40, degree=3), COLS['date']))
  if 'pca' in groups: parts.append(('pca', StandardScaler(), COLS['pca']))
  if 'cls' in groups: parts.append(('cls', OneHotEncoder(handle_unknown='ignore'), COLS['cls']))
  return Pipeline([('prep', ColumnTransformer(parts)),('lr',LogisticRegression(C=1, max_iter=5000, class_weight='balanced'))])

def make_optuna_xgb(groups):
  return XGBClassifier(**xgb_params, scale_pos_weight = spw, eval_metric = 'logloss', random_state=42)

def make_forest(groups):
  return RandomForestClassifier(max_depth=16, max_features=0.3, min_samples_leaf=1, class_weight='balanced', random_state=42, n_jobs=-1)

models = {'Engineered logistic': make_eng_logistic,
          'XGBoost Optuna': make_optuna_xgb,
          'Random forest': make_forest}

for model_name, make_model in models.items():
  for var_name, groups in variants.items():
    cols = [c for g in groups for c in COLS[g]]
    model = make_model(groups)
    model.fit(past[cols], past['target'])
    auc = roc_auc_score(future['target'],model.predict_proba(future[cols])[:,1])
    print(f"{model_name} | {var_name}: AUC = {auc:.4f}")
    


              







  























