# Engineered Logistic regression: tuning, then the final settings.
# The model turns date into a smooth curve (splines), scales the 50 PCA text components,
# and gives each social class its own 0/1 column.
# Part 1 searches knots x C with 5-fold cross validation grouped by cluster_id.
# Part 2 fits the chosen settings (40 knots, C=1) and scores the held-out test set.
# Expected for part 2: CV AUC 0.870 (std 0.026), test AUC 0.860, accuracy 0.789.
# In the grid, C = 10 scores 0.001 higher in CV than C = 1, well within the fold noise (std 0.026)
# so the simpler default C = 1 is used.

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder, SplineTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold, GridSearchCV, cross_val_score
from sklearn.metrics import roc_auc_score, accuracy_score
from sklearn.pipeline import Pipeline

DRIVE= 'data'
tv = pd.read_csv(f'{DRIVE}/pca_train_val.csv', low_memory=False)
te = pd.read_csv(f'{DRIVE}/pca_held_out_test.csv', low_memory=False)
pcs = [f'pca_{i}' for i in range(50)]
ALL = ['date_numeric', 'encoded_social_class'] + pcs
cv = list(GroupKFold(n_splits=5).split(tv, tv['target'], tv['cluster_id']))

def make_pipe(n_knots,C):
  prep = ColumnTransformer([
          #date has a curved effect (executions peak in mid 1794); splines let a linear model follow the curve
    ('date', SplineTransformer(n_knots=n_knots, degree=3), ['date_numeric']),
    # put the 50 PCA components on one scale so the regularization treats them equally
    ('pca', StandardScaler(), pcs),
    # class codes are categories, not amounts, so each code gets its own 0/1 column
    ('cls', OneHotEncoder(handle_unknown='ignore'), ['encoded_social_class']),
  ])
  return Pipeline([('prep', prep), 
                   ('lr', LogisticRegression(C=C, max_iter=5000, class_weight='balanced'))])

# Part 1 tuning
param_grid = {'prep__date__n_knots': [5,8,10,15,20,30,40],
              'lr__C':[0.001, 0.01, 0.1, 1, 10]}
search = GridSearchCV(make_pipe(10,1), param_grid, cv=cv, scoring='roc_auc', n_jobs=-1)
search.fit(tv[ALL], tv['target'])

print(search.best_params_, round(search.best_score_, 4))
results = pd.DataFrame(search.cv_results_)
cols = ['param_prep__date__n_knots', 'param_lr__C', 'mean_test_score', 'std_test_score']
print(results[cols].sort_values('mean_test_score', ascending=False).round(4).to_string())

# Part 2: final settings
pipe = make_pipe(n_knots=40,C=1)
cv_scores = cross_val_score(pipe, tv[ALL], tv['target'], cv=cv, scoring='roc_auc')
print(f"CV AUC mean: {cv_scores.mean():.4f}, std: {cv_scores.std():.4f}")

pipe.fit(tv[ALL], tv['target'])
scores = pipe.predict_proba(te[ALL])[:,1]
print(f"Test AUC: {roc_auc_score(te['target'], scores):.4f}")
print(f"Accuracy: {accuracy_score(te['target'], (scores >= 0.5).astype(int)):.4f}")











