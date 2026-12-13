"""Synthetic dataset creation and reproducible classification workflow."""
from pathlib import Path
import random

import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

DATA_PATH = Path(__file__).with_name('materials.csv')
FEATURES = ['tensile_strength', 'yield_strength', 'density', 'cost_per_kg',
            'corrosion_resistance', 'hydrogen_compatibility', 'embrittlement_resistance']
LABELS = ['Low suitability', 'Moderate suitability', 'High suitability']
# Synthetic centers are teaching examples, not measured properties.
CENTERS = {
    'Stainless steel': (650, 300, 7900, 5, 8, 7, 7),
    'Aluminium alloy': (400, 280, 2700, 6, 7, 6, 6),
    'High-strength steel': (1000, 800, 7800, 4, 4, 4, 3),
    'Carbon fibre composite': (1500, 900, 1600, 25, 8, 8, 8),
    'Glass fibre composite': (800, 500, 2000, 10, 7, 6, 6),
}


def generate_dataset(path=DATA_PATH):
    """Generate 80 artificial variations per material with a fixed seed."""
    rng = random.Random(42)
    rows = []
    for name, center in CENTERS.items():
        for _ in range(80):
            tensile = round(max(100, rng.gauss(center[0], center[0] * .20)), 1)
            yield_strength = round(min(tensile, max(50, rng.gauss(center[1], center[1] * .20))), 1)
            density = round(max(500, rng.gauss(center[2], center[2] * .10)), 1)
            cost = round(max(1, rng.gauss(center[3], center[3] * .20)), 2)
            ratings = [min(10, max(1, round(rng.gauss(v, 1.5)))) for v in center[4:]]
            # The label deliberately depends only on the three illustrative ratings.
            score = .25 * ratings[0] + .35 * ratings[1] + .40 * ratings[2]
            label = LABELS[2] if score >= 7 else LABELS[1] if score >= 5 else LABELS[0]
            rows.append([name, tensile, yield_strength, density, cost, *ratings, label])
    pd.DataFrame(rows, columns=['material_name', *FEATURES, 'suitability']).to_csv(path, index=False)


def load_data(path=DATA_PATH):
    data = pd.read_csv(path)
    required = ['material_name', *FEATURES, 'suitability']
    missing = [column for column in required if column not in data.columns]
    if missing:
        raise ValueError(f'Missing dataset columns: {missing}')
    data = data.copy()
    for column in FEATURES:
        data[column] = pd.to_numeric(data[column], errors='coerce')
    data = data.dropna(subset=['suitability'])
    if data.empty or data[FEATURES].isna().all().any():
        raise ValueError('Dataset needs labelled rows and at least one value per feature.')
    if not data['suitability'].isin(LABELS).all():
        raise ValueError('Dataset contains an unknown suitability label.')
    return data


def train_and_evaluate(data):
    X, y = data[FEATURES], data['suitability']
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=.2, random_state=42, stratify=y)
    model = Pipeline([('imputer', SimpleImputer(strategy='median')),
                      ('tree', DecisionTreeClassifier(max_depth=5, random_state=42))])
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_test, predictions, average='weighted', zero_division=0)
    return {'model': model, 'train_size': len(X_train), 'test_size': len(X_test),
            'accuracy': accuracy_score(y_test, predictions), 'precision': precision,
            'recall': recall, 'f1': f1,
            'confusion': confusion_matrix(y_test, predictions, labels=LABELS),
            'importance': model.named_steps['tree'].feature_importances_}


def validate_input(values):
    """Validate the complete numeric input before predicting."""
    if set(values) != set(FEATURES):
        raise ValueError('All seven material properties are required.')
    for name in FEATURES:
        value = values[name]
        if not isinstance(value, (int, float)) or pd.isna(value):
            raise ValueError(f'{name} must be a number.')
        if name in FEATURES[:4] and value <= 0:
            raise ValueError(f'{name} must be positive.')
        if name in FEATURES[4:] and not 1 <= value <= 10:
            raise ValueError(f'{name} must be between 1 and 10.')
    if values['yield_strength'] > values['tensile_strength']:
        raise ValueError('Yield strength must not exceed tensile strength.')


def predict_suitability(model, values):
    validate_input(values)
    return model.predict(pd.DataFrame([values], columns=FEATURES))[0]


if __name__ == '__main__':
    generate_dataset()
    result = train_and_evaluate(load_data())
    print('Generated 400 synthetic rows. Weighted test metrics:')
    for metric in ('accuracy', 'precision', 'recall', 'f1'):
        print(f'{metric}: {result[metric]:.4f}')
