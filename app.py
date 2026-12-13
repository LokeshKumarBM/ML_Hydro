"""In-memory educational monitoring server. Not a protective control system."""
import hmac
import math
import os
import threading
import time
from collections import deque
from datetime import datetime, timezone
from flask import Flask, jsonify, render_template, request
from ml_model import train_model, predict

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024
model, model_info = train_model()
lock = threading.RLock()
# Demonstration values, never certified operating limits. Override using env vars.
LIMITS = {
    'hydrogenConcentration': (float(os.getenv('H2_WARNING', '1')), float(os.getenv('H2_CRITICAL', '2'))),
    'temperature': (float(os.getenv('TEMP_WARNING', '40')), float(os.getenv('TEMP_CRITICAL', '60'))),
    'pressure': (float(os.getenv('PRESSURE_WARNING', '300')), float(os.getenv('PRESSURE_CRITICAL', '350'))),
}
if any(not math.isfinite(w) or not math.isfinite(c) or w < 0 or w >= c for w, c in LIMITS.values()):
    raise ValueError('Thresholds must be finite, nonnegative and warning < critical.')
if LIMITS['hydrogenConcentration'][1] >= 100:
    raise ValueError('H2_CRITICAL must be below 100 percent by volume.')
STALE_SECONDS = 10
API_TOKEN = os.getenv('HYDROGEN_API_TOKEN', '')
NAMES = {'hydrogenConcentration': 'Hydrogen concentration', 'temperature': 'Temperature', 'pressure': 'Pressure'}


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def new_state():
    return {'data': None, 'received_at': None, 'received_clock': None, 'history': deque(maxlen=60),
            'events': deque(maxlen=100), 'levels': {}, 'offline': None}


states = {'live': new_state()}


def event(state, message):
    state['events'].appendleft({'time': now(), 'message': message})


def condition(value, limits):
    if value > limits[1]:
        return 'Critical'
    elif value > limits[0]:
        return 'Warning'
    return 'Normal'


def validate_telemetry(data):
    if not isinstance(data, dict):
        raise ValueError('Expected a JSON object.')
    required = list(LIMITS) + ['valveStatus', 'alarmStatus', 'shutdownStatus']
    if any(key not in data or data[key] is None for key in required):
        raise ValueError('All six telemetry fields are required and cannot be null.')
    for key in LIMITS:
        value = data[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError(f'{key} must be a finite nonnegative number.')
    if data['hydrogenConcentration'] > 100:
        raise ValueError('hydrogenConcentration cannot exceed 100% by volume.')
    if data['valveStatus'] not in ('OPEN', 'CLOSED'):
        raise ValueError('valveStatus must be OPEN or CLOSED.')
    if type(data['alarmStatus']) is not bool or type(data['shutdownStatus']) is not bool:
        raise ValueError('alarmStatus and shutdownStatus must be booleans.')
    return {key: data[key] for key in required}


def record(mode, data):
    state = states[mode]
    data = validate_telemetry(data)
    levels = {key: condition(data[key], limits) for key, limits in LIMITS.items()}
    overall = 'Critical' if 'Critical' in levels.values() else 'Warning' if 'Warning' in levels.values() else 'Normal'
    for key, level in levels.items():
        previous = state['levels'].get(key, 'Normal')
        if level != previous and level != 'Normal':
            event(state, f'{NAMES[key]}: {level.lower()} level')
    if overall == 'Normal' and state['levels'] != levels:
        event(state, 'Normal operating conditions')
    state['levels'] = levels
    previous_data = state['data']
    state['data'] = data
    if data['valveStatus'] == 'CLOSED' and (previous_data is None or previous_data['valveStatus'] != 'CLOSED'):
        event(state, 'Valve closure reported by ESP32 telemetry')
    state['received_at'] = now()
    state['received_clock'] = time.monotonic()
    state['history'].append({'time': state['received_at'], **{key: data[key] for key in LIMITS}})
    return overall


def offline(mode, state):
    return state['received_clock'] is None or time.monotonic() - state['received_clock'] > STALE_SECONDS


def snapshot(mode):
    state = states[mode]
    disconnected = offline(mode, state)
    if state['offline'] is not disconnected:
        if disconnected:
            event(state, 'ESP32 disconnected or telemetry stale')
        elif state['offline'] is True:
            event(state, 'ESP32 telemetry received')
        state['offline'] = disconnected
    levels = state['levels']
    overall = 'Critical' if 'Critical' in levels.values() else 'Warning' if 'Warning' in levels.values() else 'Normal' if levels else 'Unknown'
    return {'mode': mode, 'data': state['data'], 'last_received': state['received_at'], 'offline': disconnected,
            'condition': overall, 'levels': levels, 'history': list(state['history']), 'events': list(state['events']),
            'limits': LIMITS, 'stale_seconds': STALE_SECONDS,
            'model': model_info}


def authorized():
    supplied = request.headers.get('X-API-Key', '')
    return bool(API_TOKEN) and hmac.compare_digest(supplied, API_TOKEN)


def failure(message, code=400):
    return jsonify({'error': message}), code


@app.get('/')
def index():
    return render_template('index.html')


@app.get('/api/status')
def status():
    mode = request.args.get('mode', 'live')
    if mode not in states:
        return failure('mode must be live')
    with lock:
        return jsonify(snapshot(mode))


@app.post('/api/sensor-data')
def sensor_data():
    if not authorized():
        return failure('Live API token is missing or invalid.', 401)
    try:
        with lock:
            record('live', request.get_json(silent=True))
        return jsonify({'ok': True, 'received_at': states['live']['received_at']})
    except ValueError as error:
        return failure(str(error))


@app.post('/api/predict')
def material_predict():
    try:
        return jsonify({'prediction': predict(model, request.get_json(silent=True))})
    except ValueError as error:
        return failure(str(error))


if __name__ == '__main__':
    app.run(host=os.getenv('HOST', '127.0.0.1'), port=int(os.getenv('PORT', '5000')), debug=False)
