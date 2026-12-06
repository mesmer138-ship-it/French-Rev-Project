# Random forest: grid search with 5-fold cross validation grouped by cluster_id,
# then one look at the held-out test set.
# Expected: best settings max_depth 16, max_features 0.3, min_samples_leaf 5;
# CV AUC 0.869 (std 0.021), test AUC 0.868, test accuracy 0.802.

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold, GridSearchCV
from sklearn.metrics import roc_auc_score, accuracy_score

DRIVE = 'data'
tv = pd.read_csv(f'{DRIVE}/pca_train_val.csv', low_memory = False)
te = pd.read_csv(f'{DRIVE}/pca_held_out_test.csv', low_memory=False)
pcs = [f'pca_{i}' for i in range(50)]
ALL = ['date_numeric', 'encoded_social_class'] + pcs

cv = list(GroupKFold(n_splits=5).split(tv, tv['target'], tv['cluster_id']))
forest = RandomForestClassifier(random_state=42, class_weight='balanced')
param_grid = {'max_depth': [6,10,16,None],
              'min_samples_leaf': [1,3,5],
              'max_features':['sqrt',0.3,0.6]}
search = GridSearchCV(forest, param_grid, cv=cv, scoring='roc_auc', n_jobs=-1)
search.fit(tv[ALL],tv['target'])

print(search.best_params_, round(search.best_score_, 4))
results = pd.DataFrame(search.cv_results_)
cols = ['param_max_depth', 'param_min_samples_leaf', 'param_max_features', 'mean_test_score', 'std_test_score']
print(results[cols].sort_values('mean_test_score', ascending=False).round(4).head(10).to_string())

# the best settings, refit on all of train_val, scored once on the held-out test set
test_preds = search.predict_proba(te[ALL])[:,1]
print(f"Test AUC: {roc_auc_score(te['target'], test_preds):.4f}")
print(f"Accuracy: {accuracy_score(te['target'], test_preds >= 0.5):.4f}")
