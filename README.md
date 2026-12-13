# Hydrogen Monitoring and Material Selection

A Flask dashboard that displays ESP32 telemetry and demonstrates an educational Decision Tree prediction. The website does not control a valve or provide a protective function. Local safety protection must remain independent of the website and network. The monitoring thresholds are illustrative, not certified limits.

## Start on Windows

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
$env:HYDROGEN_API_TOKEN = 'replace-with-a-long-secret'
.\.venv\Scripts\python app.py
```

Open http://localhost:5000. Without incoming ESP32 telemetry the page displays offline and unknown valve status. Flask binds to localhost by default. To receive telemetry from an ESP32 on a trusted network, configure `HOST=0.0.0.0` before startup and send to the computer's reachable LAN IP, not the ESP32's `localhost`. This exposes the server on the network; the sample uses HTTP without encryption. Use appropriate network isolation and HTTPS, and never use the prototype as a real protective system.

## ESP32 telemetry

`POST /api/sensor-data` requires a JSON body and `X-API-Key` matching the `HYDROGEN_API_TOKEN` environment variable. Without a configured token, the endpoint rejects submissions. Example payload:

```json
{"hydrogenConcentration": 0.2, "temperature": 30, "pressure": 250,
 "valveStatus": "OPEN", "alarmStatus": false, "shutdownStatus": false}
```

Hydrogen is % by volume, temperature is °C and pressure is bar. The readings must be finite nonnegative numbers (hydrogen at most 100), the valve must be `OPEN` or `CLOSED`, and the two status fields must be JSON booleans. Missing or invalid fields are rejected. All status values are reports from the ESP32, not verified physical measurements. The dashboard polls `GET /api/status` every two seconds. More than 10 seconds without telemetry is offline; the current valve and shutdown state become unknown. History and events are in memory and are lost on restart. Run one process and one instance so the data is shared. There is no valve control endpoint or reopening feature.

## Thresholds

The dashboard uses warning/critical values of 1/2 % hydrogen by volume, 40/60 °C, and 300/350 bar. Equality remains in the lower category. Configure them using `H2_WARNING`, `H2_CRITICAL`, `TEMP_WARNING`, `TEMP_CRITICAL`, `PRESSURE_WARNING` and `PRESSURE_CRITICAL`. These are demonstration values, not certified safety limits. The webpage only displays monitoring conditions; it never activates protective hardware.

## Material prediction

The Decision Tree uses five synthetic inputs: tensile strength (MPa), density (kg/m³), arbitrary cost per kg, corrosion resistance and hydrogen compatibility (ratings 1–10). The dataset has 400 artificial records and is not verified material data. Labels were generated from a weighted rule using corrosion, compatibility and embrittlement resistance; embrittlement is not a model input, so the model cannot generally reproduce the rule exactly. It does not establish safety or provide certified material recommendations. The app trains once on startup using a stratified 80/20 split, seed 42, median imputation and a depth-5 decision tree. The page displays actual test accuracy, confusion matrix and feature importance. The comparison table uses artificial material category averages; density is only an equal-volume weight proxy.

## Files

`app.py` contains the monitoring API, `ml_model.py` the training and prediction logic, `materials.csv` the synthetic examples, `templates/index.html` the dashboard, and `static/` the CSS and JavaScript. `requirements.txt` lists dependencies and `INTERVIEW_GUIDE.md` explains the project. Earlier `train_model.py` and `esp32_sensing.py` files are not used by this application.

For optional Render hosting, follow [Render's Flask guide](https://render.com/docs/deploy-flask), install with `pip install -r requirements.txt`, and start with `gunicorn --workers 1 --threads 4 --bind 0.0.0.0:$PORT app:app`. Use one worker and one instance because data is process-local; restarts lose all state. Hosting does not make this application suitable for real safety protection.
