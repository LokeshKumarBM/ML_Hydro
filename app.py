"""Streamlit educational dashboard. Never connects to physical equipment."""
from datetime import datetime
import pandas as pd
import streamlit as st
from train_model import FEATURES, LABELS, load_data, train_and_evaluate, predict_suitability

st.set_page_config(page_title='Hydrogen Safety and Material Selection', layout='wide')

# Demonstration limits only: gas is % volume, temperature °C, pressure bar.
LIMITS = {'Hydrogen (% vol)': (1.0, 2.0), 'Temperature (°C)': (40.0, 60.0), 'Pressure (bar)': (150.0, 200.0)}
SCENARIOS = {
    'Normal operation': (0.2, 25.0, 100.0),
    'Simulated hydrogen leak': (1.5, 25.0, 100.0),
    'High temperature': (0.2, 50.0, 100.0),
    'High pressure': (0.2, 25.0, 175.0),
    'Critical condition and virtual emergency shutdown': (2.5, 65.0, 220.0),
}


def safety_status(readings):
    if any(value > LIMITS[name][1] for name, value in readings.items()):
        return 'Critical'
    elif any(value > LIMITS[name][0] for name, value in readings.items()):
        return 'Warning'
    else:
        return 'Normal'


def update_shutdown(status, latched, reset_requested=False):
    if status == 'Critical':
        return True
    elif status == 'Normal' and reset_requested:
        return False
    return latched


@st.cache_data
def cached_data():
    return load_data()


@st.cache_resource
def cached_model(data):
    return train_and_evaluate(data)


for key, value in {'gas': .2, 'temp': 25.0, 'pressure': 100.0, 'latched': False,
                   'history': [], 'scenario': 'Normal operation'}.items():
    if key not in st.session_state:
        st.session_state[key] = value


def apply_scenario():
    gas, temp, pressure = SCENARIOS[st.session_state.scenario]
    st.session_state.gas, st.session_state.temp, st.session_state.pressure = gas, temp, pressure


data = cached_data()
result = cached_model(data)
# The sidebar controls are shared so the overview always reflects the latest readings.
st.sidebar.header('Simulated sensor controls')
st.sidebar.caption('Educational demonstration values only; no hardware connection.')
st.sidebar.selectbox('Demonstration scenario', list(SCENARIOS), key='scenario', on_change=apply_scenario)
st.sidebar.slider('Hydrogen (% vol)', 0.0, 5.0, key='gas', step=0.1)
st.sidebar.slider('Temperature (°C)', 0.0, 100.0, key='temp', step=1.0)
st.sidebar.slider('Pressure (bar)', 0.0, 300.0, key='pressure', step=1.0)
readings = {'Hydrogen (% vol)': st.session_state.gas, 'Temperature (°C)': st.session_state.temp,
            'Pressure (bar)': st.session_state.pressure}
status = safety_status(readings)
reset = st.sidebar.button('Reset virtual shutdown')
was_latched = st.session_state.latched
st.session_state.latched = update_shutdown(status, was_latched, reset)
if reset and was_latched and status != 'Normal':
    st.sidebar.warning('Reset requires all readings to return to normal.')
elif reset and was_latched:
    st.sidebar.success('Virtual shutdown reset.')
# Store a sample only when readings change, avoiding duplicate entries on UI reruns.
reading_tuple = tuple(readings.values())
if not st.session_state.history or st.session_state.history[-1]['values'] != reading_tuple:
    st.session_state.history.append({'time': datetime.now().strftime('%H:%M:%S'), 'values': reading_tuple})
    st.session_state.history = st.session_state.history[-50:]
latched = st.session_state.latched
alarm = status != 'Normal' or latched
valve = 'Closed' if latched else 'Open'

st.title('ML-Based Hydrogen Safety and Optimization System')
st.caption('Educational simulation only • No equipment control • Not a certified safety or material selection system')
overview, safety, materials, performance = st.tabs(['System Overview', 'Hydrogen Safety Monitoring', 'Material Selection', 'ML Model Performance'])

with overview:
    st.subheader('Project objective')
    st.write('Explore simulated hydrogen monitoring and compare illustrative cylinder materials using a decision tree and a separate weighted score.')
    st.subheader('Working principle')
    st.write('Sensor sliders feed threshold rules. A critical reading latches a virtual shutdown until readings are normal and the user resets it. Material properties feed a trained decision tree for an educational category.')
    c1, c2, c3 = st.columns(3)
    c1.metric('Current reading status', status)
    c2.metric('Virtual shutdown', 'Active' if latched else 'Inactive')
    c3.metric('Model', 'Decision tree', 'Maximum depth 5')
    st.subheader('Simple system architecture')
    st.code('Simulated sensors → threshold rules → virtual alarm / valve / shutdown\nSynthetic CSV → preprocessing → decision tree → educational prediction\nCandidate averages + adjustable weights → separate comparison score')

with safety:
    st.subheader('Hydrogen safety monitoring')
    st.info('Use the sidebar sliders and scenarios. Thresholds are demonstration values, not certified hydrogen safety limits. The app never controls equipment.')
    cols = st.columns(3)
    for col, (name, value) in zip(cols, readings.items()):
        col.metric(name, f'{value:.1f}')
    cols = st.columns(4)
    cols[0].metric('Reading status', status)
    cols[1].metric('Virtual alarm', 'Active' if alarm else 'Inactive')
    cols[2].metric('Virtual valve', valve)
    cols[3].metric('Virtual shutdown', 'Active' if latched else 'Inactive')
    if latched:
        st.error('Virtual emergency shutdown is latched. Return all readings to normal and press Reset virtual shutdown in the sidebar.')
    elif status == 'Warning':
        st.warning('Warning threshold exceeded. Virtual alarm active.')
    else:
        st.success('Readings are within the demonstration normal limits.')
    st.write('A warning occurs above the warning limit; a critical condition occurs above the critical limit. Equality remains in the lower category.')
    st.dataframe(pd.DataFrame.from_dict(LIMITS, orient='index', columns=['Warning above', 'Critical above']), width='stretch')
    st.subheader('Simulated sensor history')
    st.caption('Last 50 distinct reading sets in this browser session; each chart uses its own scale.')
    history = pd.DataFrame([{'Time': row['time'], **dict(zip(LIMITS, row['values']))} for row in st.session_state.history])
    for name in LIMITS:
        st.line_chart(history.set_index('Time')[[name]])

with materials:
    st.subheader('Educational material suitability prediction')
    st.warning('Synthetic training data and rule-generated labels are illustrative. Predictions are not certified recommendations or evidence of safe cylinder design.')
    st.caption('Strength: MPa; density: kg/m³; cost: illustrative currency units/kg; ratings: 1–10 (higher is better).')
    with st.form('prediction'):
        a, b = st.columns(2)
        values = {
            'tensile_strength': a.number_input('Tensile strength (MPa)', min_value=1.0, value=650.0),
            'yield_strength': b.number_input('Yield strength (MPa)', min_value=1.0, value=300.0),
            'density': a.number_input('Density (kg/m³)', min_value=1.0, value=7900.0),
            'cost_per_kg': b.number_input('Cost (units/kg)', min_value=0.01, value=5.0),
            'corrosion_resistance': a.number_input('Corrosion resistance (1–10)', min_value=1.0, max_value=10.0, value=8.0),
            'hydrogen_compatibility': b.number_input('Hydrogen compatibility (1–10)', min_value=1.0, max_value=10.0, value=7.0),
            'embrittlement_resistance': a.number_input('Embrittlement resistance (1–10)', min_value=1.0, max_value=10.0, value=7.0),
        }
        submitted = st.form_submit_button('Predict Suitability')
    if submitted:
        try:
            prediction = predict_suitability(result['model'], values)
            st.success(f'Predicted educational category: {prediction}')
            st.dataframe(pd.DataFrame({'Property': list(values), 'Input value': list(values.values())}), hide_index=True, width='stretch')
        except ValueError as error:
            st.error(str(error))
    importance = pd.Series(result['importance'], index=FEATURES).sort_values(ascending=False)
    st.write('Most important factors across the trained model:', ', '.join(importance.head(3).index.str.replace('_', ' ')))
    st.caption('These are global tree importances, not an explanation of one individual prediction.')
    st.subheader('Candidate material comparison')
    st.write('The table uses synthetic dataset averages. Weight means density as a proxy for equal-volume parts; performance is the mean of the three ratings. This score is separate from the ML model.')
    w1, w2, w3 = st.columns(3)
    wc = w1.slider('Cost importance', 0, 10, 3)
    ww = w2.slider('Weight importance', 0, 10, 3)
    wp = w3.slider('Performance importance', 0, 10, 4)
    comparison = data.groupby('material_name')[['cost_per_kg', 'density', 'corrosion_resistance', 'hydrogen_compatibility', 'embrittlement_resistance']].mean()
    comparison['performance'] = comparison[['corrosion_resistance', 'hydrogen_compatibility', 'embrittlement_resistance']].mean(axis=1)
    def normalize(series):
        span = series.max() - series.min()
        return (series - series.min()) / span if span else pd.Series(1.0, index=series.index)
    if wc + ww + wp:
        comparison['weighted score / 100'] = 100 * (wc * (1-normalize(comparison.cost_per_kg)) + ww * (1-normalize(comparison.density)) + wp * normalize(comparison.performance)) / (wc + ww + wp)
        st.dataframe(comparison[['cost_per_kg', 'density', 'performance', 'weighted score / 100']].sort_values('weighted score / 100', ascending=False).round(2), width='stretch')
    else:
        st.warning('Choose at least one nonzero comparison weight.')
        st.dataframe(comparison[['cost_per_kg', 'density', 'performance']].round(2), width='stretch')
    st.caption('Scores are relative to these five candidates; equal-volume density is not the mass of an engineered cylinder.')

with performance:
    st.subheader('Model evaluation on held-out synthetic data')
    st.write('Labels come from predefined rating rules. The tree learns those rules; a high score does not establish real-world safety.')
    st.dataframe(data.head(10), width='stretch')
    st.write(f'Records: {len(data)} | Training: {result["train_size"]} | Testing: {result["test_size"]} | Stratified 80/20 split; random seed 42')
    st.caption(f'Missing feature values in loaded dataset: {int(data[FEATURES].isna().sum().sum())}. The pipeline fits median imputation on training data only.')
    cols = st.columns(4)
    for col, (label, key) in zip(cols, [('Accuracy','accuracy'), ('Precision (weighted)','precision'), ('Recall (weighted)','recall'), ('F1 (weighted)','f1')]):
        col.metric(label, f'{result[key]:.2%}')
    st.subheader('Confusion matrix')
    st.caption('Rows are actual labels; columns are predicted labels.')
    st.dataframe(pd.DataFrame(result['confusion'], index=LABELS, columns=LABELS), width='stretch')
    st.subheader('Feature importance')
    st.bar_chart(importance.rename('Importance'))

