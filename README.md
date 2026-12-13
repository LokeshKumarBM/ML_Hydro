# ML-Based Hydrogen Safety and Optimization System

A beginner-friendly Streamlit simulation for an Electrical and Electronics Engineering project. It demonstrates two different ideas: threshold-based virtual hydrogen monitoring and educational material classification with a decision tree. No ESP32 or real equipment is connected. **All thresholds, data, predictions and comparison results are educational, not certified safety limits or cylinder design recommendations.**

## Problem and objective

Hydrogen monitoring and cylinder material choice involve many factors. This project illustrates the software workflow with controllable simulated readings and synthetic material data, without claiming to solve engineering certification or real-world safety.

## Technology and architecture

Python provides logic, Pandas processes CSV data, scikit-learn trains and evaluates the model, and Streamlit provides the dashboard and built-in charts. Git and GitHub can manage source code; Streamlit Community Cloud is an optional host.

```text
Simulated sliders -> threshold rules -> virtual alarm, valve, shutdown
materials.csv -> Pandas -> median imputer -> decision tree -> category
Candidate means + adjustable weights -> independent comparison score
```

## Safety workflow

Select a scenario or adjust the sidebar sliders. Limits are deliberately invented demonstration values:

| Reading | Normal at or below | Warning above | Critical above |
|---|---:|---:|---:|
| Hydrogen (% by volume) | 1 | 1 | 2 |
| Temperature (°C) | 40 | 40 | 60 |
| Pressure (bar) | 150 | 150 | 200 |

The highest severity across readings determines the current reading status. A critical reading latches the simulated shutdown, closes the virtual valve and activates the virtual alarm. The alarm also activates in warning. A latch persists through warning and normal readings until the user presses reset while **all** readings are normal. The reading status and latch are shown separately. Session history stores up to 50 distinct reading sets in memory and resets when the session ends; it is not continuous acquisition.

## Dataset and ML

`materials.csv` contains 400 synthetic rows, 80 variations for each of five illustrative material categories. These are not experimental measurements or verified properties. Running `python train_model.py` regenerates the file using Python's random seed 42 and prints test metrics. Synthetic starting centers are in `CENTERS` in that file. For each row, the generator samples Gaussian values around each center: 20% standard deviation for tensile strength, yield strength and cost, 10% for density, and 1.5 rating points for each resistance/compatibility rating. Strengths are bounded below, yield is capped at tensile strength, density and cost are positive, and ratings are rounded and clipped to 1–10.

| Column | Meaning and units |
|---|---|
| material_name | Illustrative category, not a model feature |
| tensile_strength, yield_strength | Synthetic values in MPa |
| density | Synthetic kg/m³ |
| cost_per_kg | Illustrative currency units/kg; not market prices |
| corrosion_resistance | Synthetic rating from 1 to 10, higher is better |
| hydrogen_compatibility | Synthetic rating from 1 to 10, higher is better |
| embrittlement_resistance | Synthetic rating from 1 to 10, higher is better |
| suitability | Artificial target category |

The generator creates the target using `0.25 × corrosion + 0.35 × compatibility + 0.40 × embrittlement`: at least 7 is high, at least 5 and below 7 is moderate, and below 5 is low. The tree learns these invented rules, not independently established material safety. The score itself and the target are **not** features. The model receives seven properties, but only the three ratings determine labels; associations with other features arise from synthetic generation.

Pandas loads and checks the CSV, converts invalid numeric entries to missing, and drops rows with missing targets. A scikit-learn pipeline fits a median imputer on the training split and applies it consistently to test and prediction inputs. A stratified 80/20 split with seed 42 evaluates a decision tree limited to depth 5. Metrics are actual held-out results; precision, recall and F1 are support-weighted across classes. The confusion matrix has actual labels as rows and predictions as columns. Feature importance is global tree importance, not a causal or individual explanation. Cached data and model are loaded and trained in the app, with no model file or server.

The separate comparison averages the synthetic data for each material. It min-max normalizes cost, density and average rating performance across candidates, reverses cost and density (lower is preferred), then calculates `100 × weighted sum / sum of weights`. Density represents weight only for equal-volume parts; real cylinder design is not equal-volume. Results change with candidates and chosen weights, and are not ML predictions.

## Files

```text
app.py               Streamlit UI and simulated safety rules
train_model.py       Synthetic generation, loading, validation, training and evaluation
materials.csv        Reproducible synthetic data
requirements.txt     Three direct dependencies
README.md            Setup and project documentation
INTERVIEW_GUIDE.md   Interview explanations and questions
```

## Windows PowerShell setup and local run

Install a recent Python 3 version, open PowerShell in the project directory, and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

If activation is blocked by local execution policy, use the environment's interpreter directly instead:

```powershell
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m streamlit run app.py
```

Open http://localhost:8501 and stop the server with Ctrl+C. No frontend server, database, API key or paid service is needed. The dataset is already supplied; regeneration is optional and overwrites `materials.csv`.

## GitHub upload

Create an empty repository on GitHub, then from this directory run the following, replacing the URL with your own. Do not upload `.venv` or Python cache files. Review files and repository visibility before pushing.

```powershell
git init
git add app.py train_model.py materials.csv requirements.txt README.md INTERVIEW_GUIDE.md
git commit -m "Add educational hydrogen safety dashboard"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

## Optional Streamlit Community Cloud deployment

After pushing to your own GitHub repository, sign in to Streamlit Community Cloud, create a new app, select the repository and branch, and choose `app.py` as the entry point. Deploy and use the resulting URL. Requirements are installed from `requirements.txt`. Deployment is optional and is not performed by this project.

## Limitations and future work

The app is a teaching prototype, not a safety system; the arbitrary thresholds, virtual actuators, synthetic properties and artificial labels must not be used for equipment control or material certification. It does not address sensor failures, calibration, physical design, validated measurements or engineering standards. A future ESP32 integration would need a separately engineered data path, sensor validation, independent certified protective systems, domain review and extensive testing; this application must not be connected directly to real hydrogen equipment.
