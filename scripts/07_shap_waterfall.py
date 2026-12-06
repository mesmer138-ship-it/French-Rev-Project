# SHAP waterfall: why did the model give this charge this score?
# SHAP splits the model's outputs for one charge into contribution from date, social class and text,
# starting from the model's average output. The waterfall shows how each one pushed the score up or down.
# Everything is in log-odds, the scale the logistic regression works on before it becomes a probability.

import joblib
import numpy as np
import pandas as pd
import shap
import matplotlib.pyplot as plt
from datetime import date
from sentence_transformers import SentenceTransformer

DRIVE = 'data'
pca = joblib.load(f'{DRIVE}/fitted_pca.joblib')
model = joblib.load(f'{DRIVE}/final_lr_pca.joblib')
embedder = SentenceTransformer('dangvantuan/sentence-camembert-large')
tv = pd.read_csv(f'{DRIVE}/pca_train_val.csv', low_memory = False)

pcs = [f'pca_{i}' for i in range(50)]
feature_cols = ['date_numeric', 'encoded_social_class'] + pcs

prep = model.named_steps['prep'] # the spline + scaler + one-hot step
lr = model.named_steps['lr']     # the logistic regression itself

# Background = what the model "normally" sees: the training rows after preprocessing
X_bg = prep.transform(tv[feature_cols])
names = prep.get_feature_names_out()

# the charge to explain
charge = ("a déclaré vouloir crier Vive le roi, Vive la reine / a déclaré ne pas craindre la guillotine / "
          "a déclaré qu'il n'y a que les honnêtes gens qui soient guillotinés")
charge_date = date(1794,6,13)
social_class = 0

# SHAP values for the logistic regression
emb = embedder.encode([charge],normalize_embeddings = True)
row = pd.DataFrame(pca.transform(emb), columns = pcs)
row['date_numeric'] = (charge_date - date(1792,9,22)).days
row['encoded_social_class'] = social_class
print('score:', round(model.predict_proba(row[feature_cols])[0,1],3))
X_one = prep.transform(row[feature_cols])
explainer = shap.LinearExplainer(lr,X_bg)
sv = explainer.shap_values(X_one)[0] # one number per processed column

# add the columns up into three groups
groups = {'Date': 'date__', 'Social class': 'cls__', 'Text (50 PCA components)': 'pca__'}
values = [sv[np.array([n.startswith(p) for n in names])].sum() for p in groups.values()]

# the waterfall chart
exp = shap.Explanation(values = np.array(values), base_values = explainer.expected_value, data = np.array([str(charge_date), f'class {social_class}', charge[:45] + '...']), # shown besides each label
      feature_names = ['Date', 'Social class', 'Charge text'],)
plt.close('all')
plt.figure()
shap.plots.waterfall(exp,show=False)
fig = plt.gcf()
fig.set_size_inches(9,3.6) # wide enough that the bar values aren't clipped
plt.title("What pushed this charge's score up or down", pad=18)
plt.tight_layout()
plt.savefig('shap_waterfall_example.png', dpi=150, bbox_inches='tight')
plt.show()









