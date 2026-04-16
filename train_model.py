import pandas as pd
import pickle
import os
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report

BASE = os.path.dirname(__file__)
data = pd.read_csv(os.path.join(BASE, 'air_quality_data.csv'))

X = data[['Temperature', 'Humidity', 'MQ135_Voltage', 'MQ135_Value']]
y = data['Air_Quality'].map({'Good': 0, 'Moderate': 1, 'Poor': 2})

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

model = LogisticRegression(max_iter=1000)
model.fit(X_train, y_train)

print(f"Accuracy: {accuracy_score(y_test, model.predict(X_test))*100:.2f}%")
print(classification_report(y_test, model.predict(X_test), target_names=['Good', 'Moderate', 'Poor']))

out = os.path.join(BASE, 'models', 'air_quality_model.pkl')
pickle.dump(model, open(out, 'wb'))
print(f"Model saved: {out}")
