"""Train one small educational decision tree when Flask starts."""
from pathlib import Path
import math
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

FEATURES = ['tensile_strength', 'density', 'cost_per_kg', 'corrosion_resistance', 'hydrogen_compatibility']
LABELS = ['Low', 'Moderate', 'High']


def train_model():
    data = pd.read_csv(Path(__file__).with_name('materials.csv'))
    for name in FEATURES:
        data[name] = pd.to_numeric(data[name], errors='coerce')
    data = data.dropna(subset=['suitability'])
    data['suitability'] = data['suitability'].str.replace(' suitability', '', regex=False)
    x_train, x_test, y_train, y_test = train_test_split(data[FEATURES], data['suitability'], test_size=0.2, random_state=42, stratify=data['suitability'])
    model = Pipeline([('imputer', SimpleImputer(strategy='median')), ('tree', DecisionTreeClassifier(max_depth=5, random_state=42))])
    model.fit(x_train, y_train)
    predictions = model.predict(x_test)
    candidates = data.groupby('material_name')[['cost_per_kg', 'density', 'corrosion_resistance', 'hydrogen_compatibility']].mean()
    candidates['performance'] = (candidates['corrosion_resistance'] + candidates['hydrogen_compatibility']) / 2
    candidates = candidates[['cost_per_kg', 'density', 'performance']].round(2).reset_index().to_dict(orient='records')
    return model, {'accuracy': accuracy_score(y_test, predictions), 'confusion_matrix': confusion_matrix(y_test, predictions, labels=LABELS).tolist(), 'labels': LABELS, 'feature_importance': dict(zip(FEATURES, model.named_steps['tree'].feature_importances_.tolist())), 'train_size': len(x_train), 'test_size': len(x_test), 'candidates': candidates}


def predict(model, values):
    if not isinstance(values, dict) or set(values) != set(FEATURES):
        raise ValueError('Provide all five material properties.')
    for name in FEATURES:
        value = values[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f'{name} must be a finite number.')
        if name in FEATURES[:3] and value <= 0:
            raise ValueError(f'{name} must be positive.')
        if name in FEATURES[3:] and not 1 <= value <= 10:
            raise ValueError(f'{name} must be between 1 and 10.')
    return model.predict(pd.DataFrame([values], columns=FEATURES))[0]
