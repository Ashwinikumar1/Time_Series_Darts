# Time Series Forecasting with Darts

**Benchmarking statistical, ML and deep-learning forecasters (Prophet, ARIMA, Theta, N-BEATS, TCN, Transformer and more) on weekly warehouse demand data, then comparing them against an existing baseline forecast.**

![Python](https://img.shields.io/badge/Python-3.7-3776AB?logo=python&logoColor=white)
![Darts](https://img.shields.io/badge/Darts-0.17-0A7BBB)
![PyTorch](https://img.shields.io/badge/PyTorch-1.10-EE4C2C?logo=pytorch&logoColor=white)
![Prophet](https://img.shields.io/badge/Prophet-1.0-1877F2)
![Weights & Biases](https://img.shields.io/badge/Weights_%26_Biases-sweeps-FFBE00?logo=weightsandbiases&logoColor=black)
![Streamlit](https://img.shields.io/badge/Streamlit-1.7-FF4B4B?logo=streamlit&logoColor=white)
![Jupyter](https://img.shields.io/badge/Jupyter-notebooks-F37626?logo=jupyter&logoColor=white)

---

## 📌 Overview

This project explores weekly demand forecasting for warehouse request volumes (2017 – early 2022) using the
[Darts](https://github.com/unit8co/darts) library. Each target series came with an existing **benchmark forecast**, and the goals were to:

1. **Try many Darts models** and find which ones beat the benchmark. Models are scored with **Mean Absolute Error (MAE)**; data before `2021-01-04` is used for training and data after it for validation.
2. **Tune hyperparameters** of the best model for each series using Weights & Biases grid-search sweeps.
3. **Build a reusable pipeline** (load → filter → split → train → evaluate → plot) that can be run on other series and datasets.
4. **Test covariates**: check whether sales-order quantities used as past/future covariates make forecasts better.

Target series: `req_ThunB2B_AA`, `req_ThunB2B_PP`, `req_ThunB2B_Sorter`, `req_ThunB2C`, their sum, and sub-series of the Sorter stream.

## 🏗️ Architecture

> **Reference deployment, not deployed.** This project runs locally (Jupyter notebooks + a Streamlit app). The diagram shows how the same pipeline would run on Google Cloud.

![Google Cloud Architecture](docs/architecture/gcp_architecture.png)

- **Cloud Storage + BigQuery**: the weekly master CSVs and `SO_QTY_*` covariate files land in Cloud Storage and are loaded into BigQuery. BigQuery also stores the benchmark forecast, model forecasts and MAE results.
- **Vertex AI Workbench**: the place to run the existing Darts notebooks (model benchmarking, GP filtering, covariate trials).
- **Vertex AI Pipelines + Cloud Scheduler**: the notebook steps (load → filter → split → train → evaluate) packaged as a pipeline and retrained weekly to match the `W-MON` data frequency.
- **Vertex AI Experiments / Model Registry**: tracks sweep runs and MAE vs. benchmark (a managed alternative to the W&B sweeps used here) and versions the best model per series.
- **Cloud Run**: hosts the Streamlit app (`Codes/main.py`) behind IAP. Cloud Build and Artifact Registry build and ship the container.
- **Secret Manager, IAM, Cloud Logging/Monitoring**: hold the W&B API key, give each component its own least-privilege service account, and provide logs and alerts.

Diagram source: [`docs/architecture/gcp_architecture.py`](docs/architecture/gcp_architecture.py) (built with the `diagrams` library).

### Experiment loop (hyperparameter tuning)

```mermaid
sequenceDiagram
    participant NB as Notebook
    participant W as W&B Sweep
    participant D as Darts model
    NB->>W: wandb.sweep(sweep_config) (grid)
    loop each config
        W->>NB: train() with wandb.config
        NB->>D: fit(train_data_filter)
        D-->>NB: predict(len(val))
        NB->>W: log loss_train, loss_benchmark, chart
    end
    W-->>NB: best hyperparameters
```

## ✨ Key Features

- **Multi-model benchmarking**: one function trains and scores many Darts models on each series.
- **Noise filtering**: a Gaussian Process filter smooths sudden peaks and troughs, which made forecasts better than training on the raw series.
- **Benchmark comparison**: every model's MAE is reported next to the MAE of the existing benchmark forecast.
- **Hyperparameter sweeps** with Weights & Biases (Prophet and Exponential Smoothing grids).
- **Covariate experiments**: sales-order quantities (`SO_QTY_*`) used as past and future covariates for N-BEATS, TCN, BlockRNN, Transformer, LinearRegression and RandomForest.
- **Interactive Streamlit app**: upload a CSV, pick a target series, a baseline column and a model, then train/test and see the MAE.

## 🧭 What I built — step by step

1. **Loaded the data**: read the weekly master CSV, set a `Date` index with `W-MON` frequency, and turned each column into a Darts `TimeSeries`.
2. **Split train/validation** at `2021-01-04` and lined each series up with its existing benchmark forecast.
3. **Smoothed the noise** with a `GaussianProcessFilter` (ExpSineSquared + RBF kernel), then scaled the series.
4. **Benchmarked many models** (Prophet, AutoARIMA, Theta, ExponentialSmoothing, FFT, N-BEATS, TCN, RNN, Transformer) on raw and filtered data, scoring each by MAE against the benchmark.
5. **Tuned the best models** with Weights & Biases grid sweeps (Prophet for Sorter, ExponentialSmoothing for B2C).
6. **Tested covariates**: used sales-order quantities (`SO_QTY_*`) as past/future covariates for N-BEATS, TCN, BlockRNN, Transformer and regression models.
7. **Saved outputs** (plots, `valid_data.csv`, summary CSVs) under `Outputs/` and `Codes/`.
8. **Built a Streamlit app** (`Codes/main.py`) to upload a CSV, pick a series, baseline and model, then see the forecast and MAE.

## 🧰 Tech Stack

| Area | Tools |
|------|-------|
| Forecasting | Darts 0.17 (Prophet, AutoARIMA/pmdarima, Theta, ExponentialSmoothing, FFT, N-BEATS, TCN, RNN, Transformer, TFT, RegressionModel, RandomForest) |
| Deep learning | PyTorch 1.10 / PyTorch Lightning |
| Data | pandas, NumPy, scikit-learn (GP kernels) |
| Experiment tracking | Weights & Biases |
| Visualisation / UI | matplotlib, Plotly, Streamlit |
| Environment | Python 3.7, Conda |

## 📁 Repository Structure

```
Time_Series_Darts/
├── Codes/
│   ├── All_Model_Trial.ipynb                       # Objective 1: try all models on raw vs filtered series
│   ├── Forecast_AllTime_Series.ipynb               # Reusable model_pipeline() over every series
│   ├── TimeSeries_Experimentation.ipynb            # W&B sweep: Prophet tuning (req_ThunB2B_Sorter)
│   ├── TimeSeries_Experimentation-Req_ThunB2c.ipynb# W&B sweep: Exponential Smoothing tuning (req_ThunB2C)
│   ├── Time_Series_Models_Covariates.ipynb         # Past-covariate experiments (SO_QTY_*)
│   ├── Time_Series_Models_Future_Covariates.ipynb  # Future-covariate experiments
│   ├── Demo_Weight_Bias_DART.ipynb                 # Small W&B + Darts sweep demo (N-BEATS)
│   ├── main.py                                     # Streamlit forecasting app
│   ├── requirements.txt                            # pip freeze of the working environment
│   └── *.csv                                       # Model summary tables written by the notebooks
├── Outputs/
│   ├── Insights/                                   # Filtered vs raw plot, summary tables
│   ├── Before_Filtering/                           # Per-series model plots, raw and filtered
│   ├── Sum_All_Variables*/                         # Results for the summed series
│   ├── Hyperparam_tuning/                          # Sweep results + best model plot
│   ├── Past_Covariates_Trials/                     # Covariate model plots per forecast window
│   └── req_ThunB2B_*/                              # Prophet runs on Sorter sub-series
├── environment_variables/environment.yml           # Conda environment export (Windows, Python 3.7)
├── _Final_master_df_2022_2017_v9_with_Bolzano.csv  # Weekly master dataset
└── _Final_master_df_2022_2017_v9_with_Bolzano-sales_joined.csv  # Same + SO_QTY_* covariates
```

## 🚀 Getting Started

### Prerequisites
- Python 3.7 (the original environment used 3.7.11)
- Conda (recommended) or pip
- A Weights & Biases account, if you want to run the sweep notebooks

### Setup

```bash
git clone https://github.com/Ashwinikumar1/Time_Series_Darts.git
cd Time_Series_Darts

# Option A: Conda (exported on Windows; some platform-specific builds may need to be relaxed)
conda env create -f environment_variables/environment.yml
conda activate practice

# Option B: pip
python -m venv .venv && source .venv/bin/activate
pip install -r Codes/requirements.txt
pip install wandb jupyter
```

### Environment variables
Only the W&B notebooks need credentials. Run `wandb login` once, or set:

```bash
export WANDB_API_KEY=<your-wandb-api-key>
```

The notebooks call `wandb.init(project="TimeSeries", entity=...)`. Change `entity` to your own W&B user or team.

### Run

```bash
# Notebooks
jupyter notebook Codes/

# Streamlit app (run from the repo root so the default CSV path resolves)
streamlit run Codes/main.py
```

> **Note:** `Codes/main.py` imports a helper module named `forecast` (`load_dataframe`, `eval_model`) that is not in this repo. Before the app will run, add that module, for example by pulling the `load_dataframe` / evaluation helpers out of the notebooks.

Some notebooks set `filename` to a local Windows path. Point it at the CSVs in the repo root.

## 📊 Results

All numbers below come from the notebook outputs saved in `Outputs/` and `Codes/*.csv`. MAE is computed on the validation period starting `2021-01-04`.

### Objective 1: best model per series (filtered data)

| Series | Best model | Benchmark MAE | Model MAE | Plot |
|--------|-----------|---------------|-----------|------|
| Sum of all series | Prophet | 51,986 | 47,985 | [plot](Outputs/Sum_All_Variablesfiltered/Prophet.png) |
| req_ThunB2B_AA | Theta | 23,509.7 | 16,320.1 | [plot](Outputs/Before_Filtering/req_ThunB2B_AAfiltered/Theta.png) |
| req_ThunB2B_PP | N-BEATS | 11,758.0 | 11,494.8 | [plot](Outputs/Before_Filtering/req_ThunB2B_PPfiltered/NBEATSModel.png) |
| req_ThunB2B_Sorter | Prophet | 33,980.2 | 38,167.9 | [plot](Outputs/Before_Filtering/req_ThunB2B_Sorterfiltered/Prophet.png) |
| req_ThunB2C | AutoARIMA | 4,775 | 5,456 | [plot](Outputs/Before_Filtering/req_ThunB2Cfiltered/AutoARIMA.png) |

For `req_ThunB2B_AA`, Theta, TCN, AutoARIMA, N-BEATS and Prophet all beat the benchmark. For `req_ThunB2B_PP`, TCN (9,843.7), Theta, AutoARIMA and N-BEATS beat it. In both cases N-BEATS was preferred because its forecast curve fit the data best.

**Why filter?** The raw series are noisy, with sharp peaks and troughs. Gaussian Process filtering smooths these while keeping the overall shape, and models trained on filtered data did better.

![Raw vs filtered series](Outputs/Insights/filtered_data.PNG)

### Objective 2: hyperparameter tuning (W&B grid sweeps)

| Series | Model | Search space | Best params | MAE before → after | Benchmark |
|--------|-------|--------------|-------------|--------------------|-----------|
| req_ThunB2B_Sorter | Prophet | `seasonality_mode`, `n_changepoints` (5–80), `changepoint_range` (0.5–0.9), `seasonality_prior_scale` (5–50) | additive, 30 changepoints, range 0.8, prior 30 | 38,167 → 35,630 | 33,980 |
| req_ThunB2C | ExponentialSmoothing | `trend`, `damped`, `seasonal`, `seasonal_periods` (4–72) | additive trend, damped, additive seasonal, 52 periods | ~6,000 → 4,038 | 4,774 |

Ideas that did **not** help the Sorter series: replacing the 2020 COVID dip with 2019 values, ensembling Prophet with Exponential Smoothing and FFT, and leaving out the COVID period.
Full sweep results: [`Outputs/Hyperparam_tuning/req_ThunB2B_Sorter-hyperparms_tuning.csv`](Outputs/Hyperparam_tuning/req_ThunB2B_Sorter-hyperparms_tuning.csv).

### Past covariates (sales-order quantity)

Four separate models predict four windows, each using its own `SO_QTY_*` covariate:

| Covariate | Forecast window | Weeks |
|-----------|-----------------|-------|
| SO_QTY_20210315 | 2021-03-22 → 2021-06-07 | 12 |
| SO_QTY_20210607 | 2021-06-14 → 2021-08-30 | 12 |
| SO_QTY_20210830 | 2021-09-06 → 2021-11-22 | 12 |
| SO_QTY_20211122 | 2021-11-29 → 2022-01-31 | 10 |

MAE without and with covariates (benchmark in brackets):

| Model | 2021-03-15 (73,494.5) | 2021-06-07 (41,794.7) | 2021-08-30 (58,756.5) | 2021-11-22 (48,203.2) |
|-------|-----------------------|-----------------------|-----------------------|-----------------------|
| N-BEATS | 30,325.7 → 26,818.5 | 113,385.3 → 29,018.7 | 153,271.0 → 138,060.4 | 104,097.1 → 42,380.9 |
| LinearRegression | 23,482.4 → 23,347.5 | 26,744.6 → 26,737.7 | 42,084.5 → 41,696.6 | 30,778.4 → 29,069.3 |
| RandomForest | 37,304.9 → 37,266.0 | 53,048.8 → 54,403.5 | 95,228.3 → 97,509.2 | 92,189.4 → 88,316.2 |
| TCN | 54,464.1 → 42,427.5 | 47,941.3 → 60,461.0 | 130,264.8 → 133,425.2 | 91,607.0 → 83,487.6 |
| BlockRNN | 183,724.4 → 183,654.2 | 160,021.4 → 159,951.2 | 249,280.5 → 249,210.3 | 218,586.8 → 218,516.5 |
| Transformer | 183,546.5 → 180,871.4 | 159,443.3 → 156,036.6 | 248,105.7 → 243,976.0 | 216,624.4 → 211,777.5 |

N-BEATS gained the most from past covariates. Plots are in [`Outputs/Past_Covariates_Trials/`](Outputs/Past_Covariates_Trials).

### Sorter sub-series (Prophet)

| Series | MAPE (%) | MAE |
|--------|----------|-----|
| req_ThunB2B_Sorter | 31.1 | 37,018.3 |
| req_ThunB2B_Sort_BVB | 31.4 | 6,704.9 |
| req_ThunB2B_Sort_SM | 34.1 | 33,424.9 |
| req_ThunB2B_SortSM_10more_no | 31.1 | 2,128.4 |
| req_ThunB2B_SortSM_10more_yes | 37.8 | 33,307.3 |

For most sub-series, the MAPE is about the same as for the aggregate Sorter series.

## 🔐 Security

- **Secrets**: the W&B API key should come from `wandb login` / an environment variable locally and from **Secret Manager** on Google Cloud. Never hard-code it in notebooks. No secrets are committed to this repo.
- **IAM least privilege**: separate service accounts for the pipeline (BigQuery Data Editor on the forecast dataset, Storage Object Viewer on the input bucket) and for Cloud Run (BigQuery Data Viewer only).
- **Data handling**: the inputs are aggregated weekly volumes with no personal data. Keep raw business data in a private bucket/dataset. Clear notebook outputs or use sample data before sharing, because this repo commits notebook outputs and CSVs.
- **Input validation**: the Streamlit uploader only accepts CSV. Before training, check for a `Date` column, numeric target/baseline columns and a weekly frequency, and cap the file size.
- **Endpoint auth**: put the Cloud Run app behind **Identity-Aware Proxy** rather than allowing unauthenticated access.
- **Audit logging**: turn on Cloud Audit Logs for BigQuery and Cloud Storage data access, and send app logs to Cloud Logging.

## 🚀 Path to Production

1. **Package the code**: move the `load_dataframe` / `eval_model` helpers into the missing `forecast` module and pin dependencies (Darts, PyTorch, Prophet) in a container image.
2. **Pipeline**: turn the notebook steps into **Vertex AI Pipelines** components, triggered weekly by Cloud Scheduler. Write forecasts and MAE to BigQuery.
3. **Model selection & evaluation**: backtest each series (`historical_forecasts`) on rolling windows, and only promote a model to the **Vertex AI Model Registry** if it beats the benchmark MAE.
4. **Serving**: deploy the Streamlit app to **Cloud Run**, reading precomputed forecasts from BigQuery instead of training models inside the request.
5. **CI/CD**: **Cloud Build** runs lint/tests, builds images into Artifact Registry and deploys the pipeline and app.
6. **Observability**: Cloud Logging and Monitoring for pipeline failures and latency, plus alerts when forecast error drifts above the benchmark.
7. **Cost & scaling**: CPU is enough for the statistical models. Use GPU training only for N-BEATS/TCN/Transformer. Cloud Run scales to zero.
8. **Governance**: label resources, set dataset-level access, and record model lineage in Vertex AI Experiments.

## 👤 Author

**Ashwini Kumar**: [github.com/Ashwinikumar1](https://github.com/Ashwinikumar1)
