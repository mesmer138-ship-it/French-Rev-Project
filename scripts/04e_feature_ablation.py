# Feature ablation for the engineered logistic regression: which feature groups matter?
# Fit on train_val using only some of the feature groups, then score the held-out test set.
# Settings are fixed (40 knots, C=1), so nothing here is tuned.
# Expected test AUC: text only 0.702, class only 0.634, date only 0.784, text + date 0.850,
# text + class 0.734, date + class 0.808, all 0.860.

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder, SplineTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import Pipeline

DRIVE = 'data'
tv = pd.read_csv(f'{DRIVE}/pca_train_val.csv', low_memory=False)
te = pd.read_csv(f'{DRIVE}/pca_held_out_test.csv', low_memory=False)
pcs = [f'pca_{i}' for i in range(50)]

# which columns each feature group uses
COLS = {'date':['date_numeric'], 'pca':pcs, 'cls':['encoded_social_class']}

# which groups each variant is allowed to see
variants = {
  'Text only' : ['pca'],
  'Class only': ['cls'],
  'Date only' : ['date'],
  'Text + date': ['pca', 'date'],
  'Text + class': ['pca', 'cls'],
  'Date + class': ['date', 'cls'],
  'All' : ['date', 'pca', 'cls'],
}

def make_eng_logistic(groups):
  parts = []
  if 'date' in groups: parts.append(('date', SplineTransformer(n_knots=40, degree=3), COLS['date']))
  if 'pca' in groups: parts.append(('pca', StandardScaler(), COLS['pca']))
  if 'cls' in groups: parts.append(('cls', OneHotEncoder(handle_unknown='ignore'), COLS['cls']))
  return Pipeline([('prep', ColumnTransformer(parts)),('lr', LogisticRegression(C=1, max_iter=5000, class_weight='balanced'))])

for name, groups in variants.items():
  cols = [c for g in groups for c in COLS[g]]
  model = make_eng_logistic(groups)
  model.fit(tv[cols], tv['target'])
  auc = roc_auc_score(te['target'], model.predict_proba(te[cols])[:,1])
  print(f"{name}: test AUC = {auc:.4f}")





