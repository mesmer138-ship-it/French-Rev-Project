# Final model: engineered logistic regression (40-knot spline on date, 50 PCA text components, one-hot social class, C=1).
# Part 1 fits it on train_val and checks it once on the held-out test set.
# Part 2 scores one new charge end to end (text -> CamemBERT -> PCA -> model).
# Expected: test AUC 0.8596, accuracy 0.7894, 3,484 + 736 = 4,220 rows.
# The saved model (data/final_lr_pca.joblib) already exists, so the save line is commented out.

import joblib
import pandas as pd
from datetime import date
from sentence_transformers import SentenceTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.compose import ColumnTransformer
from sklearn.metrics import roc_auc_score, accuracy_score
from sklearn.preprocessing import StandardScaler, OneHotEncoder, SplineTransformer
from sklearn.pipeline import Pipeline

DRIVE = 'data'
tv = pd.read_csv(f'{DRIVE}/pca_train_val.csv',low_memory=False)
te = pd.read_csv(f'{DRIVE}/pca_held_out_test.csv',low_memory=False)
pcs = [f'pca_{i}' for i in range(50)]
feature_cols = ['date_numeric','encoded_social_class']+pcs

#------Part 1: fit the final model-----------------------
final_lr = Pipeline([('prep', ColumnTransformer([('date', SplineTransformer(n_knots=40, degree=3), ['date_numeric']),
                    ('pca', StandardScaler(), pcs), ('cls', OneHotEncoder(handle_unknown='ignore'),['encoded_social_class']),
                    ])),
                    ('lr',LogisticRegression(max_iter=5000, class_weight='balanced',C=1)),
                    ]) 
final_lr.fit(tv[feature_cols],tv['target'])
proba = final_lr.predict_proba(te[feature_cols])[:,1]
print('Test AUC:', round(roc_auc_score(te['target'],proba),4))
print('Test accuracy:', round(accuracy_score(te['target'],proba > 0.5),4))
print('train_val rows:', len(tv), '| held-out rows:', len(te), '| total:', len(tv) + len(te))

#joblib.dump(final_lr, f'{DRIVE}/final_lr_pca.joblib') # already saved; rerunning would overwrite it

#----- Part 2: score one charge-----------
pca = joblib.load(f'{DRIVE}/fitted_pca.joblib')
model = joblib.load(f'{DRIVE}/final_lr_pca.joblib')
embedder = SentenceTransformer('dangvantuan/sentence-camembert-large')

charge = ("dilapidation des finances de la France et envoi de sommes incalculables à l'empereur, "
          "intelligences avec les ennemis de la République et communication des plans de campagne, "
          "complots contre la sûreté intérieure et extérieure de la France et guerre civile")

charge_date = date(1793,10,16)
social_class = 8

# date numeric = days since 22 Sept 1792 (22 Prairial, 10 June 1794, comes out as 626)
date_numeric = (charge_date - date(1792,9,22)).days
print('date_numeric:', date_numeric)

emb = embedder.encode([charge], normalize_embeddings=True) # shape (1,1024)
row = pd.DataFrame(pca.transform(emb), columns=pcs) # shape (1,50)
row['date_numeric'] = date_numeric
row['encoded_social_class'] = social_class
print('score:', round(model.predict_proba(row[feature_cols])[0,1],3))

  



















