import pandas as pd
import numpy as np
import os

np.random.seed(42)
data = []

for i in range(1000):
    temp     = np.random.uniform(20, 40)
    humidity = np.random.uniform(40, 90)

    if i < 300:
        voltage = round(np.random.uniform(0.6, 1.2), 3)
        label   = 'Good'
    elif i < 700:
        voltage = round(np.random.uniform(1.2, 2.0), 3)
        label   = 'Moderate'
    else:
        voltage = round(np.random.uniform(2.0, 3.3), 3)
        label   = 'Poor'

    data.append([round(temp, 1), round(humidity, 1), voltage, int(voltage * 8000), label])

df = pd.DataFrame(data, columns=['Temperature', 'Humidity', 'MQ135_Voltage', 'MQ135_Value', 'Air_Quality'])
df = df.sample(frac=1).reset_index(drop=True)

out = os.path.join(os.path.dirname(__file__), 'air_quality_data.csv')
df.to_csv(out, index=False)
print(f"Dataset saved: {out}")
print(df['Air_Quality'].value_counts())
