# Dengue Early Warning System for Bangladesh

> Forecasting next month's dengue alert level for all 8 divisions of Bangladesh, because dengue is no longer just a Dhaka problem.

![Python](https://img.shields.io/badge/Python-3.x-blue) ![XGBoost](https://img.shields.io/badge/model-XGBoost-orange) ![SHAP](https://img.shields.io/badge/explainability-SHAP-purple) ![Streamlit](https://img.shields.io/badge/dashboard-Streamlit-FF4B4B) ![Supervised Learning](https://img.shields.io/badge/ML-supervised_learning-blueviolet)

**🔗 Live dashboard:** [dengue-early-warning-bd.streamlit.app](https://dengue-early-warning-bd.streamlit.app)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Sabah5552/Dengue_Early_Warning_Bangladesh/blob/main/Dengue_Early_Warning_Bangladesh.ipynb)

## The Problem

Bangladesh suffered its worst dengue outbreak on record in 2023, with **321,179 hospitalisations and 1,705 deaths** (DGHS). Public attention and resources have long focused on Dhaka, but the disease is spreading: in this dataset, the share of cases **outside Dhaka division rose from 29% in 2022 to 52% in 2025**.

Health officers in every division need warning **before** an outbreak grows, not after. This project asks:

> **Can recent case and climate data give each division of Bangladesh one month's early warning of a dengue surge?**

<p align="center">
  <img src="cases_by_division.png" alt="Monthly dengue cases by division, 2020–2025" width="760">
</p>

## Key Results

The model was trained on 2020–2023 and tested on **192 unseen division-months from 2024–2025**. It was compared with a "same as last month" baseline, which is hard to beat because outbreaks last several months.

| Model | Accuracy | Macro F1 | Correct when the alert changed | **Warned of a rising outbreak** | Within one alert level |
|---|---|---|---|---|---|
| Baseline (same as last month) | 66.1% | 0.610 | 0% | 0% | 98.4% |
| Logistic Regression | 64.6% | 0.565 | 50.8% | 64.5% | 98.4% |
| SVM | 62.0% | 0.551 | 43.1% | 41.9% | 97.9% |
| Random Forest | 68.2% | 0.616 | 52.3% | 64.5% | 99.0% |
| **XGBoost (final)** | **66.1%** | 0.598 | **56.9%** | **74.2%** | **99.5%** |

**At the same overall accuracy as the baseline, XGBoost warned of 74% of rising outbreaks (23 of 31) one month ahead**, which a "same as last month" forecast can never do. It was within one alert level of the truth 99.5% of the time, so it almost never makes a dangerous mistake.

For an early-warning system, catching rises is what matters, so XGBoost was selected as the final model.

<p align="center">
  <img src="model_comparison.png" alt="Model comparison" width="560">
  <img src="confusion_matrix.png" alt="XGBoost confusion matrix" width="420">
</p>

## What Drives a HIGH Alert? (SHAP)

<p align="center">
  <img src="shap_high_alert.png" alt="SHAP feature importance for HIGH alerts" width="600">
</p>

- **Current cases and deaths** are the strongest signals: outbreaks that are already growing tend to persist.
- **Low air pressure pushes predictions towards a HIGH alert.** Low pressure goes with the monsoon season, so even though the dataset has **no rainfall data**, the model learned a monsoon signal from pressure.
- **Higher temperature** also raises risk, consistent with faster mosquito breeding and virus development.

## Interactive Dashboard

The Streamlit dashboard turns the model into a tool a non-expert can use:
- 🗺️ **Forecast map** of all 8 divisions, coloured by next month's predicted alert level
- 📋 **Division cards** showing the current → forecast alert and the probability of a HIGH alert
- 📈 **Division explorer** with case history and a month-by-month "model vs reality" table for 2024–2025
- 🔍 **"What drives a HIGH alert?"** explanations from SHAP

## Data

**Source:** *Monthly Division-Level Dengue Cases & Mortality with Climate and Environmental Indicators in Bangladesh (2020–2025)*, Mendeley Data, DOI [10.17632/cgwjshkx5k.2](https://doi.org/10.17632/cgwjshkx5k.2), CC BY 4.0.

| | |
|---|---|
| Rows | 576 (8 divisions × 72 months, January 2020 to December 2025) |
| Variables | Division, Year, Month, Pollution, Density, Infected, Death, Temperature, Humidity, Pressure, Class (alert level) |
| Target | **Next month's** alert level: Very Low / Low / Medium / High |

### Data cleaning

The raw file needed real cleaning before modelling:
- **Merged Excel cells:** Division and Year were only written once per block, so they were forward-filled.
- **Units inside numbers:** temperature (`'19 °C'` with a hidden non-breaking space) and pressure (`'1017 mbar'`) were stored as text, so the numbers were extracted with regular expressions.
- **Month names** were converted to numbers, and a proper date was built so each division could be sorted in time order.
- **An unexpected category:** Pollution and Density contained a fourth level, "Very Low", which was added to the encoding.

## Methodology

1. **Target creation:** each row's target is the **following month's** alert level for the same division (`groupby('Division').shift(-1)`).
2. **Lag features:** cases, temperature and humidity from **1 and 2 months earlier**, because mosquito breeding and virus spread take weeks to respond.
3. **Log transform** of case and death counts (cases range from 0 to 40,615 a month).
4. **Encoding:** division (one-hot), pollution and density (ordered 0–3), and current alert level (ordered 0–3).
5. **Time-based split:** train on predictions up to December 2023 and test on January 2024 to December 2025. **No random split**, so the model never learns from the future.
6. **Baseline:** "next month = this month" (persistence).
7. **Models:** Logistic Regression, SVM (both with scaling in a pipeline), Random Forest and XGBoost.
8. **Early-warning metrics:** besides accuracy and macro F1, the models were scored on **months when the alert changed** and **months when it rose**.
9. **Explainability:** SHAP values for the HIGH-alert class.

**A negative result, reported honestly:** adding growth-rate, national-trend and cyclical-month features did **not** improve performance. This suggests recent case history already captures most of the predictive signal.

## Limitations

- **Monthly, division-level data:** district- or weekly-level data would allow earlier and more local warnings.
- **No rainfall data**, one of the best-known drivers of dengue. Pressure acts only as a partial proxy.
- **Small test set:** 192 months and 31 rises, so one extra correct prediction moves "warned of rise" by about 3 points. Per-division results are indicative only.
- **Alert levels are defined by the dataset** from both infection and death rates, so the class ranges overlap in case numbers.
- **Research prototype**, not an official public-health tool.

## Future Work

- Add **rainfall** (e.g. from Bangladesh Meteorological Department data) and test longer lags (3–4 months).
- Move to **district and weekly** resolution.
- Add **probability calibration and alert thresholds** chosen with public-health experts.
- Update the dashboard automatically as new DGHS bulletins are published.

## Repository Contents

| File | Description |
|---|---|
| `Dengue_Early_Warning_Bangladesh.ipynb` | Full analysis: cleaning, features, models, evaluation, SHAP |
| `app.py` | Streamlit dashboard |
| `forecast.csv`, `history.csv`, `importance.csv`, `cases.csv` | Data produced by the notebook and used by the dashboard |
| `*.png` | Figures used in this README |
| `requirements.txt` | Python libraries |

## How to Run

**Notebook:** click **Open in Colab** above, run all cells and upload `dataset.xlsx` from the Mendeley link when asked.

**Dashboard locally:**
```bash
git clone https://github.com/Sabah5552/Dengue_Early_Warning_Bangladesh.git
cd Dengue_Early_Warning_Bangladesh
pip install -r requirements.txt
streamlit run app.py
```

## Tech Stack

Python · pandas · NumPy · scikit-learn · XGBoost · SHAP · Matplotlib · Plotly · Streamlit · Google Colab

## Acknowledgements

Dataset by Mehadi Hasan, Eshraque Jabid Ifti and Fihab Ifty (American International University-Bangladesh), Mendeley Data, CC BY 4.0. National outbreak figures from the Directorate General of Health Services (DGHS), Bangladesh.

## Author

**Sabah Azrin Karim**
[LinkedIn](https://www.linkedin.com/in/sabah-azrin-karim-387bb4215) · [GitHub](https://github.com/Sabah5552)
