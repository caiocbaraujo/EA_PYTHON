# XGBoost Price Prediction Model Documentation

This document explains the architecture, logic, and usage of the XGBoost Machine Learning model implemented in `expert_advisor_python/xgboost_price_predictor.py`.

## 🧠 Overview

The model is designed to predict future market behavior based on a combination of:
1.  **Price Action**: OHLC (Open, High, Low, Close) and Volume data.
2.  **Technical Indicators**: Standard indicators like RSI, MACD, Bollinger Bands, ATR.
3.  **External Metadata**: Custom indicators and scores from the Expert Advisor system (stored in `metalogs/`).

It employs **XGBoost (Extreme Gradient Boosting)**, a powerful ensemble learning algorithm known for its efficiency and performance on structured tabular data.

Two separate models are trained:
1.  **Regressor**: Predicts the **percentage return** for the next N candles (default: 5).
2.  **Classifier**: Predicts the **direction** (Up/Down) for the next N candles.

---

## 🔄 Data Pipeline

### 1. Data Collection & Loading
The system aggregates data from multiple sources located in the `metalogs/` directory:

*   **`OHLC.csv`**: The primary timeframe data (Open, High, Low, Close, Volume) used as the backbone.
*   **`EA_GLOBAL_*.csv`**: Contains EA scores (`Score_Alta`, `Score_Baixa`) and ranking data (`RankDia`).
*   **`DADOS_RADAR_IBOV_*.csv`**: Market breadth or correlation data related to IBOV.
*   **`DADOS_DI_QUANT_*.csv`**: Quantitative interest rate (DI) data.
*   **`DADOS_VOLVOL_*.csv`**: Volatility analysis data.

### 2. Intelligent Data Merging (`merge_asof`)
Since the data sources have different timestamps (e.g., `OHLC` is minute-by-minute, while `EA_GLOBAL` might be second-by-second updates), a standard database join would fail.

We use **`pd.merge_asof` with backward direction**:
*   For every candle in `OHLC.csv` (e.g., at `10:05:00`), the system looks for the **most recent** record in the metadata files that occurred **at or before** `10:05:00` (e.g., `10:04:58`).
*   This ensures **No Look-Ahead Bias**: The model only sees data that would have been actually available at the moment of prediction.

### 3. Feature Engineering
Raw data is transformed into predictive features:

*   **Lag Features**: Past values of Close, High, Low, and Volume (e.g., `Close_lag_1`, `Volume_lag_5`) to capture trends.
*   **Technical Indicators**:
    *   **SMA** (Simple Moving Average): periods 5, 10, 20, 50.
    *   **RSI** (Relative Strength Index): Momentum indicator.
    *   **MACD** (Moving Average Convergence Divergence): Trend-following momentum.
    *   **Bollinger Bands**: Volatility and relative price levels.
    *   **ATR** (Average True Range): Market volatility.
*   **Returns**: Percentage price changes over different windows (1, 2, 3, 5 periods).

*Cleaning*: Features with excessive missing values (>50%) are automatically dropped to maintain data quality.

---

## 🤖 Model Architecture

### Target Variables
*   **Regression Target**: `((Future_Close - Current_Close) / Current_Close) * 100`
    *   We predict *percentage return* rather than absolute price to make the model robust to different price levels over time.
*   **Classification Target**: `1` if `Future_Close > Current_Close` else `0`.

### Hyperparameters
The XGBoost models are configured with parameters optimized for financial time series:

*   `learning_rate`: 0.05 (Controls how much each tree contributes; lower is more robust).
*   `max_depth`: 5 (Limits tree complexity to prevent overfitting).
*   `n_estimators`: 1000 (Number of trees, with early stopping enabled).
*   `early_stopping_rounds`: 100 (Stops training if validation error doesn't improve).
*   `scale_pos_weight`: Automatically adjusted in the Classifier to handle class imbalance (e.g., if there are far fewer "Up" candles).

### Validation Strategy
Time-series data cannot be shuffled randomly. We use a **chronological split**:
1.  **Train (70%)**: First portion of data for learning patterns.
2.  **Validation (15%)**: Middle portion for tuning and early stopping.
3.  **Test (15%)**: Most recent data for final unbiased evaluation.

---

## 📊 Outputs & Evaluation

Running the script produces:

### 1. Saved Models (`models/`)
*   `xgboost_regression_model.pkl`: The trained regressor.
*   `xgboost_classification_model.pkl`: The trained classifier.
*   `feature_scaler.pkl`: The exact scaler used (essential for making new predictions).

### 2. Analysis Results (`results/`)
*   **`predictions.csv`**: Detailed file comparing Actual vs. Predicted values for the test set.
*   **`feature_importance_plots.png`**: Visualizes which indicators drove the decisions (e.g., "Is `Score_Alta` more important than `RSI`?").
*   **`model_evaluation_report.txt`**: Comprehensive metrics (RMSE, R², Accuracy, Precision, Recall).

## 🚀 How to Use

1.  **Ensure Data Exists**: verify `metalogs/OHLC.csv` and other metadata files are present.
2.  **Run Training**:
    ```bash
    python -m expert_advisor_python.xgboost_price_predictor
    ```
3.  **Interpret Results**: Check the console output and the `results/` folder to see how well the metadata features are predicting price movements.

## ⚠️ Notes on Metadata
The model's performance relies heavily on the quality of the metadata in `metalogs`. Because `merge_asof` is used, gaps in metadata will result in the model using the last known value (forward fill effect) or being dropped if gaps are too large at the start of the dataset. Ensure your metadata files cover the same time range as your OHLC data.
