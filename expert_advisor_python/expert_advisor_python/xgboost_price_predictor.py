"""
XGBoost Price Prediction Model
Standalone script for predicting future closing prices using XGBoost ML algorithm
"""

import os
import sys
import glob
import pandas as pd
import numpy as np
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# ML Libraries
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    mean_absolute_error, mean_squared_error, r2_score,
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report, roc_auc_score, roc_curve
)
import joblib
import matplotlib.pyplot as plt
import seaborn as sns

# Configuration
PREDICTION_HORIZON = 5  # Predict 5 candles ahead
TRAIN_RATIO = 0.70
VAL_RATIO = 0.15
TEST_RATIO = 0.15

# XGBoost Hyperparameters (Improved)
XGB_PARAMS = {
    'learning_rate': 0.05,  # Increased from 0.01 for faster convergence
    'max_depth': 5,  # Reduced from 6 to prevent overfitting
    'n_estimators': 1000,  # Increased from 500
    'early_stopping_rounds': 100,  # Increased from 50
    'min_child_weight': 3,  # Added regularization
    'subsample': 0.8,  # Added to prevent overfitting
    'colsample_bytree': 0.8,  # Added to prevent overfitting
    'gamma': 0.1,  # Added regularization
    'reg_alpha': 0.1,  # L1 regularization
    'reg_lambda': 1.0,  # L2 regularization
    'random_state': 42,
    'n_jobs': -1
}

# Feature selection threshold
MAX_NAN_PERCENTAGE = 0.5  # Remove features with >50% NaN

# ============================================================================
# 1. DATA LOADING MODULE
# ============================================================================

def find_metalogs_folder():
    """
    Search for metalogs folder starting from current directory and going up.
    Returns the path to metalogs folder if found, None otherwise.
    """
    current_dir = os.path.abspath(os.getcwd())
    max_depth = 5  # Limit search depth
    
    for depth in range(max_depth):
        # Check current directory
        metalogs_path = os.path.join(current_dir, "metalogs")
        if os.path.exists(metalogs_path) and os.path.isdir(metalogs_path):
            print(f"✓ Found metalogs folder: {metalogs_path}")
            return metalogs_path
        
        # Go up one level
        parent_dir = os.path.dirname(current_dir)
        if parent_dir == current_dir:  # Reached root
            break
        current_dir = parent_dir
    
    # Also check common locations
    script_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(script_dir)
    metalogs_path = os.path.join(parent_dir, "metalogs")
    if os.path.exists(metalogs_path) and os.path.isdir(metalogs_path):
        print(f"✓ Found metalogs folder: {metalogs_path}")
        return metalogs_path
    
    raise FileNotFoundError("Could not find metalogs folder. Please ensure it exists in the project directory.")


def load_ohlc_data(metalogs_path):
    """
    Load OHLC.csv file (tab-separated format).
    Returns DataFrame with datetime index.
    """
    ohlc_file = os.path.join(metalogs_path, "OHLC.csv")
    
    if not os.path.exists(ohlc_file):
        raise FileNotFoundError(f"OHLC.csv not found in {metalogs_path}")
    
    print(f"\nLoading OHLC data from: {ohlc_file}")
    
    # Read tab-separated CSV
    df = pd.read_csv(ohlc_file, sep='\t', low_memory=False)
    
    # Parse datetime
    df['datetime'] = pd.to_datetime(
        df['<DATE>'].astype(str) + ' ' + df['<TIME>'].astype(str),
        format='%Y.%m.%d %H:%M:%S',
        errors='coerce'
    )
    
    # Set datetime as index
    df = df.set_index('datetime').sort_index()
    
    # Rename columns (remove angle brackets)
    df = df.rename(columns={
        '<OPEN>': 'Open',
        '<HIGH>': 'High',
        '<LOW>': 'Low',
        '<CLOSE>': 'Close',
        '<TICKVOL>': 'Volume',
        '<VOL>': 'RealVolume',
        '<SPREAD>': 'Spread'
    })
    
    # Select relevant columns
    df = df[['Open', 'High', 'Low', 'Close', 'Volume', 'RealVolume', 'Spread']]
    
    # Remove rows with invalid datetime
    df = df.dropna(subset=['Close'])
    
    print(f"  ✓ Loaded {len(df):,} candles")
    print(f"  ✓ Date range: {df.index.min()} to {df.index.max()}")
    
    return df


def load_metadata_files(metalogs_path):
    """
    Load all metadata CSV files (EA_GLOBAL, DADOS_RADAR_IBOV, DADOS_DI_QUANT, DADOS_VOLVOL).
    Returns dictionary with keys: 'ea_global', 'radar_ibov', 'di_quant', 'volvol'
    """
    print(f"\nLoading metadata files from: {metalogs_path}")
    
    metadata = {}
    
    # Pattern for each file type
    patterns = {
        'ea_global': 'EA_GLOBAL_*.csv',
        'radar_ibov': 'DADOS_RADAR_IBOV_*.csv',
        'di_quant': 'DADOS_DI_QUANT_*.csv',
        'volvol': 'DADOS_VOLVOL_*.csv'
    }
    
    for key, pattern in patterns.items():
        files = glob.glob(os.path.join(metalogs_path, pattern))
        
        if not files:
            print(f"  ⚠ Warning: No files found for {pattern}")
            metadata[key] = None
            continue
        
        # Load and concatenate all files of this type
        dfs = []
        for file in sorted(files):
            try:
                df = pd.read_csv(file, sep=';', low_memory=False)
                
                # Parse DataHora
                df['DataHora'] = pd.to_datetime(df['DataHora'], errors='coerce')
                df = df.dropna(subset=['DataHora'])
                df = df.set_index('DataHora').sort_index()
                
                dfs.append(df)
            except Exception as e:
                print(f"  ⚠ Error loading {os.path.basename(file)}: {e}")
        
        if dfs:
            combined_df = pd.concat(dfs, ignore_index=False)
            combined_df = combined_df.sort_index()
            # Remove duplicates keeping last
            combined_df = combined_df[~combined_df.index.duplicated(keep='last')]
            
            metadata[key] = combined_df
            print(f"  ✓ Loaded {len(combined_df):,} records for {key}")
        else:
            metadata[key] = None
    
    return metadata


def merge_all_data(ohlc_df, metadata_dict):
    """
    Merge OHLC data with all metadata files using asof merge.
    This matches each OHLC timestamp with the most recent metadata timestamp (backward search).
    Returns merged DataFrame.
    """
    print("\nMerging all datasets...")
    
    # Start with OHLC data
    merged_df = ohlc_df.copy().sort_index()
    
    # Merge each metadata file
    for key, metadata_df in metadata_dict.items():
        if metadata_df is not None and len(metadata_df) > 0:
            # Ensure metadata is sorted
            metadata_df = metadata_df.sort_index()
            
            # Use merge_asof to find the last available metadata for each OHLC timestamp
            # direction='backward' ensures no look-ahead bias (uses data from <= current time)
            merged_df = pd.merge_asof(
                merged_df,
                metadata_df,
                left_index=True,
                right_index=True,
                direction='backward',
                suffixes=('', f'_{key}')
            )
            print(f"  ✓ Merged {key}: {len(metadata_df):,} records (using merge_asof)")
    
    # Forward fill missing values (use previous known values)
    merged_df = merged_df.fillna(method='ffill')
    # Backward fill any remaining NaN (use next known values - only for initial rows)
    merged_df = merged_df.fillna(method='bfill')
    
    print(f"\n✓ Final merged dataset: {len(merged_df):,} rows, {len(merged_df.columns)} columns")
    print(f"  Date range: {merged_df.index.min()} to {merged_df.index.max()}")
    
    return merged_df


# ============================================================================
# 2. FEATURE ENGINEERING MODULE
# ============================================================================

def calculate_technical_indicators(df):
    """
    Calculate technical indicators: SMA, RSI, MACD, Bollinger Bands, ATR.
    """
    print("\nCalculating technical indicators...")
    
    df = df.copy()
    
    # Moving Averages
    for period in [5, 10, 20, 50]:
        df[f'SMA_{period}'] = df['Close'].rolling(window=period).mean()
    
    # RSI (14 period)
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))
    
    # MACD (12, 26, 9)
    ema_12 = df['Close'].ewm(span=12, adjust=False).mean()
    ema_26 = df['Close'].ewm(span=26, adjust=False).mean()
    df['MACD'] = ema_12 - ema_26
    df['MACD_Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
    df['MACD_Hist'] = df['MACD'] - df['MACD_Signal']
    
    # Bollinger Bands (20 period, 2 std)
    sma_20 = df['Close'].rolling(window=20).mean()
    std_20 = df['Close'].rolling(window=20).std()
    df['BB_Upper'] = sma_20 + (2 * std_20)
    df['BB_Lower'] = sma_20 - (2 * std_20)
    df['BB_Width'] = df['BB_Upper'] - df['BB_Lower']
    df['BB_Position'] = (df['Close'] - df['BB_Lower']) / (df['BB_Width'] + 1e-10)
    
    # ATR (Average True Range) - 14 period
    high_low = df['High'] - df['Low']
    high_close = np.abs(df['High'] - df['Close'].shift())
    low_close = np.abs(df['Low'] - df['Close'].shift())
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    df['ATR'] = true_range.rolling(window=14).mean()
    
    print("  ✓ Technical indicators calculated")
    
    return df


def create_lag_features(df, lags=[1, 2, 3, 5, 10]):
    """
    Create lag features for Close, High, Low, Volume.
    """
    print(f"\nCreating lag features (lags: {lags})...")
    
    df = df.copy()
    
    # Lag features for Close, High, Low, Volume
    for lag in lags:
        df[f'Close_lag_{lag}'] = df['Close'].shift(lag)
        df[f'High_lag_{lag}'] = df['High'].shift(lag)
        df[f'Low_lag_{lag}'] = df['Low'].shift(lag)
        df[f'Volume_lag_{lag}'] = df['Volume'].shift(lag)
    
    # Price changes (returns)
    for period in [1, 2, 3, 5]:
        df[f'Return_{period}'] = df['Close'].pct_change(period)
        df[f'High_Return_{period}'] = df['High'].pct_change(period)
        df[f'Low_Return_{period}'] = df['Low'].pct_change(period)
    
    print("  ✓ Lag features created")
    
    return df


def create_targets(df, horizon=PREDICTION_HORIZON):
    """
    Create target variables for regression and classification.
    Uses percentage returns instead of absolute prices for better numerical stability.
    """
    print(f"\nCreating targets (horizon: {horizon} candles)...")
    
    df = df.copy()
    
    # Get future close price
    future_close = df['Close'].shift(-horizon)
    current_close = df['Close']
    
    # Regression target: Percentage return (normalized) - more stable than absolute price
    df[f'target_return_{horizon}'] = ((future_close - current_close) / current_close) * 100
    
    # Also keep absolute price for reference (but use return for training)
    df[f'target_close_{horizon}'] = future_close
    
    # Classification target: 1 if price goes up, 0 if down
    df[f'target_direction_{horizon}'] = (
        (future_close > current_close).astype(int)
    )
    
    # Remove rows where target is NaN (last N rows)
    df = df.dropna(subset=[f'target_return_{horizon}', f'target_close_{horizon}', f'target_direction_{horizon}'])
    
    print(f"  ✓ Targets created: {len(df):,} valid samples")
    print(f"    Average return: {df[f'target_return_{horizon}'].mean():.4f}%")
    print(f"    Direction balance: {df[f'target_direction_{horizon}'].value_counts().to_dict()}")
    
    return df


def remove_bad_features(df, max_nan_percentage=MAX_NAN_PERCENTAGE):
    """
    Remove features with excessive NaN values.
    """
    print(f"\nRemoving features with >{max_nan_percentage*100:.0f}% NaN...")
    
    initial_cols = len(df.columns)
    
    # Calculate NaN percentage for each column
    nan_percentages = df.isna().sum() / len(df)
    
    # Find columns to remove
    bad_cols = nan_percentages[nan_percentages > max_nan_percentage].index.tolist()
    
    # Don't remove target columns
    target_cols = [col for col in df.columns if 'target_' in col]
    bad_cols = [col for col in bad_cols if col not in target_cols]
    
    if bad_cols:
        print(f"  Removing {len(bad_cols)} features with excessive NaN:")
        for col in bad_cols[:10]:  # Show first 10
            print(f"    - {col}: {nan_percentages[col]*100:.1f}% NaN")
        if len(bad_cols) > 10:
            print(f"    ... and {len(bad_cols) - 10} more")
        df = df.drop(columns=bad_cols)
    
    final_cols = len(df.columns)
    print(f"  ✓ Removed {initial_cols - final_cols} features, kept {final_cols} features")
    
    return df


def engineer_features(df):
    """
    Complete feature engineering pipeline.
    """
    print("\n" + "="*70)
    print("FEATURE ENGINEERING")
    print("="*70)
    
    initial_rows = len(df)
    
    # Calculate technical indicators
    df = calculate_technical_indicators(df)
    
    # Create lag features
    df = create_lag_features(df)
    
    # Create targets
    df = create_targets(df, horizon=PREDICTION_HORIZON)
    
    # Remove features with excessive NaN BEFORE filling
    df = remove_bad_features(df, max_nan_percentage=MAX_NAN_PERCENTAGE)
    
    # Check NaN before filling
    nan_before = df.isna().sum().sum()
    print(f"\n  NaN values before filling: {nan_before:,}")
    
    # Fill NaN with forward fill, then backward fill for any remaining
    df = df.ffill().bfill()
    
    # Replace infinite values with NaN, then fill again
    df = df.replace([np.inf, -np.inf], np.nan)
    nan_after_inf = df.isna().sum().sum()
    if nan_after_inf > 0:
        print(f"  NaN after replacing inf: {nan_after_inf:,}, filling again...")
        df = df.ffill().bfill()
    
    # Final check: remove rows where targets are still NaN (shouldn't happen after create_targets)
    target_reg = f'target_return_{PREDICTION_HORIZON}'
    target_clf = f'target_direction_{PREDICTION_HORIZON}'
    df = df.dropna(subset=[target_reg, target_clf])
    
    final_rows = len(df)
    nan_final = df.isna().sum().sum()
    
    print(f"\n✓ Feature engineering complete")
    print(f"  Rows after feature engineering: {final_rows:,} (removed {initial_rows - final_rows:,} rows)")
    print(f"  Remaining NaN values: {nan_final:,}")
    
    if final_rows < 100:
        raise ValueError(f"Insufficient data after feature engineering: only {final_rows} rows. Need at least 100 rows for training.")
    
    return df


# ============================================================================
# 3. MODEL TRAINING MODULE
# ============================================================================

def prepare_data(df, target_reg, target_clf):
    """
    Prepare data for training: select features, split, scale.
    """
    print("\n" + "="*70)
    print("DATA PREPARATION")
    print("="*70)
    
    # Select feature columns (exclude targets and datetime-related columns)
    exclude_cols = [
        target_reg, target_clf, 
        f'target_close_{PREDICTION_HORIZON}',  # Exclude absolute price target
        'Open', 'High', 'Low', 'Close',
        'RealVolume', 'Spread'  # Keep Volume as feature
    ]
    
    feature_cols = [col for col in df.columns if col not in exclude_cols]
    
    # Select data
    df_clean = df[feature_cols + [target_reg, target_clf]].copy()
    
    # Replace infinite values with NaN
    df_clean = df_clean.replace([np.inf, -np.inf], np.nan)
    
    # Fill remaining NaN (should be minimal after engineer_features)
    df_clean = df_clean.ffill().bfill()
    
    # Remove rows where targets are still NaN (shouldn't happen, but safety check)
    df_clean = df_clean.dropna(subset=[target_reg, target_clf])
    
    # Remove columns that are still all NaN (shouldn't happen, but safety check)
    feature_cols = [col for col in feature_cols if col in df_clean.columns and not df_clean[col].isna().all()]
    
    # Final check: remove any rows with NaN in features (should be none after fillna)
    df_clean = df_clean[feature_cols + [target_reg, target_clf]].dropna()
    
    if len(df_clean) == 0:
        raise ValueError("No valid data after cleaning. Check for excessive NaN values in features.")
    
    X = df_clean[feature_cols].values
    y_reg = df_clean[target_reg].values
    y_clf = df_clean[target_clf].values
    
    print(f"  Features: {len(feature_cols)}")
    print(f"  Samples: {len(X):,}")
    
    # Check class balance for classification
    unique, counts = np.unique(y_clf, return_counts=True)
    class_balance = dict(zip(unique, counts))
    balance_ratio = min(class_balance.values()) / max(class_balance.values()) if len(class_balance) == 2 else 0
    print(f"  Class balance: {class_balance} (ratio: {balance_ratio:.3f})")
    if balance_ratio < 0.3:
        print(f"  ⚠ Warning: Severe class imbalance detected. Consider using class_weight='balanced'.")
    
    if len(X) < 100:
        raise ValueError(f"Insufficient samples for training: {len(X)}. Need at least 100 samples.")
    
    # Split data: train -> val -> test
    X_temp, X_test, y_reg_temp, y_reg_test, y_clf_temp, y_clf_test = train_test_split(
        X, y_reg, y_clf,
        test_size=TEST_RATIO,
        random_state=42,
        shuffle=False  # Time series - don't shuffle
    )
    
    val_size = VAL_RATIO / (TRAIN_RATIO + VAL_RATIO)
    X_train, X_val, y_reg_train, y_reg_val, y_clf_train, y_clf_val = train_test_split(
        X_temp, y_reg_temp, y_clf_temp,
        test_size=val_size,
        random_state=42,
        shuffle=False
    )
    
    print(f"\n  Data splits:")
    print(f"    Train: {len(X_train):,} samples ({len(X_train)/len(X)*100:.1f}%)")
    print(f"    Validation: {len(X_val):,} samples ({len(X_val)/len(X)*100:.1f}%)")
    print(f"    Test: {len(X_test):,} samples ({len(X_test)/len(X)*100:.1f}%)")
    
    # Scale features
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_val_scaled = scaler.transform(X_val)
    X_test_scaled = scaler.transform(X_test)
    
    print(f"  ✓ Features scaled")
    
    return {
        'X_train': X_train_scaled,
        'X_val': X_val_scaled,
        'X_test': X_test_scaled,
        'y_reg_train': y_reg_train,
        'y_reg_val': y_reg_val,
        'y_reg_test': y_reg_test,
        'y_clf_train': y_clf_train,
        'y_clf_val': y_clf_val,
        'y_clf_test': y_clf_test,
        'feature_cols': feature_cols,
        'scaler': scaler
    }


def train_regression_model(data_dict):
    """
    Train XGBoost regression model.
    """
    print("\n" + "="*70)
    print("TRAINING REGRESSION MODEL")
    print("="*70)
    
    model = xgb.XGBRegressor(
        objective='reg:squarederror',
        **XGB_PARAMS
    )
    
    model.fit(
        data_dict['X_train'],
        data_dict['y_reg_train'],
        eval_set=[(data_dict['X_val'], data_dict['y_reg_val'])],
        verbose=100
    )
    
    print("  ✓ Regression model trained")
    
    return model


def train_classification_model(data_dict):
    """
    Train XGBoost classification model with class balancing.
    """
    print("\n" + "="*70)
    print("TRAINING CLASSIFICATION MODEL")
    print("="*70)
    
    # Check class balance
    unique, counts = np.unique(data_dict['y_clf_train'], return_counts=True)
    class_balance = dict(zip(unique, counts))
    
    # Calculate scale_pos_weight for imbalanced classes
    if len(class_balance) == 2:
        scale_pos_weight = class_balance[0] / class_balance[1] if class_balance[1] > 0 else 1.0
        print(f"  Class distribution: {class_balance}")
        print(f"  Using scale_pos_weight: {scale_pos_weight:.3f}")
    else:
        scale_pos_weight = 1.0
    
    model = xgb.XGBClassifier(
        objective='binary:logistic',
        eval_metric='logloss',
        scale_pos_weight=scale_pos_weight,  # Handle class imbalance
        **XGB_PARAMS
    )
    
    model.fit(
        data_dict['X_train'],
        data_dict['y_clf_train'],
        eval_set=[(data_dict['X_val'], data_dict['y_clf_val'])],
        verbose=100
    )
    
    print("  ✓ Classification model trained")
    
    return model


# ============================================================================
# 4. MODEL EVALUATION MODULE
# ============================================================================

def evaluate_regression_model(model, data_dict):
    """
    Evaluate regression model and return metrics.
    """
    print("\n" + "="*70)
    print("REGRESSION MODEL EVALUATION")
    print("="*70)
    
    # Predictions
    y_pred_train = model.predict(data_dict['X_train'])
    y_pred_val = model.predict(data_dict['X_val'])
    y_pred_test = model.predict(data_dict['X_test'])
    
    # Metrics
    metrics = {
        'train': {
            'MAE': mean_absolute_error(data_dict['y_reg_train'], y_pred_train),
            'RMSE': np.sqrt(mean_squared_error(data_dict['y_reg_train'], y_pred_train)),
            'R2': r2_score(data_dict['y_reg_train'], y_pred_train)
        },
        'val': {
            'MAE': mean_absolute_error(data_dict['y_reg_val'], y_pred_val),
            'RMSE': np.sqrt(mean_squared_error(data_dict['y_reg_val'], y_pred_val)),
            'R2': r2_score(data_dict['y_reg_val'], y_pred_val)
        },
        'test': {
            'MAE': mean_absolute_error(data_dict['y_reg_test'], y_pred_test),
            'RMSE': np.sqrt(mean_squared_error(data_dict['y_reg_test'], y_pred_test)),
            'R2': r2_score(data_dict['y_reg_test'], y_pred_test)
        }
    }
    
    # MAPE (Mean Absolute Percentage Error) - for returns, this is already percentage
    for split in ['train', 'val', 'test']:
        y_true = data_dict[f'y_reg_{split}']
        y_pred = y_pred_test if split == 'test' else (y_pred_val if split == 'val' else y_pred_train)
        # Since target is already percentage return, MAPE is just MAE of returns
        mape = np.mean(np.abs(y_true - y_pred))
        metrics[split]['MAPE'] = mape
    
    # Print metrics
    print("\n  Test Set Metrics:")
    print(f"    MAE:  {metrics['test']['MAE']:.4f}% (return prediction error)")
    print(f"    RMSE: {metrics['test']['RMSE']:.4f}% (return prediction error)")
    print(f"    MAPE: {metrics['test']['MAPE']:.4f}% (mean absolute return error)")
    print(f"    R²:   {metrics['test']['R2']:.4f}")
    
    if metrics['test']['R2'] < 0:
        print(f"    ⚠ Warning: Negative R² indicates model performs worse than predicting mean.")
    
    return {
        'metrics': metrics,
        'y_pred_test': y_pred_test,
        'y_true_test': data_dict['y_reg_test']
    }


def evaluate_classification_model(model, data_dict):
    """
    Evaluate classification model and return metrics.
    """
    print("\n" + "="*70)
    print("CLASSIFICATION MODEL EVALUATION")
    print("="*70)
    
    # Predictions
    y_pred_train = model.predict(data_dict['X_train'])
    y_pred_val = model.predict(data_dict['X_val'])
    y_pred_test = model.predict(data_dict['X_test'])
    
    # Probabilities
    y_proba_test = model.predict_proba(data_dict['X_test'])[:, 1]
    
    # Metrics
    metrics = {
        'train': {
            'Accuracy': accuracy_score(data_dict['y_clf_train'], y_pred_train),
            'Precision': precision_score(data_dict['y_clf_train'], y_pred_train, zero_division=0),
            'Recall': recall_score(data_dict['y_clf_train'], y_pred_train, zero_division=0),
            'F1': f1_score(data_dict['y_clf_train'], y_pred_train, zero_division=0)
        },
        'val': {
            'Accuracy': accuracy_score(data_dict['y_clf_val'], y_pred_val),
            'Precision': precision_score(data_dict['y_clf_val'], y_pred_val, zero_division=0),
            'Recall': recall_score(data_dict['y_clf_val'], y_pred_val, zero_division=0),
            'F1': f1_score(data_dict['y_clf_val'], y_pred_val, zero_division=0)
        },
        'test': {
            'Accuracy': accuracy_score(data_dict['y_clf_test'], y_pred_test),
            'Precision': precision_score(data_dict['y_clf_test'], y_pred_test, zero_division=0),
            'Recall': recall_score(data_dict['y_clf_test'], y_pred_test, zero_division=0),
            'F1': f1_score(data_dict['y_clf_test'], y_pred_test, zero_division=0)
        }
    }
    
    # ROC AUC
    try:
        metrics['test']['ROC_AUC'] = roc_auc_score(data_dict['y_clf_test'], y_proba_test)
    except:
        metrics['test']['ROC_AUC'] = 0.0
    
    # Print metrics
    print("\n  Test Set Metrics:")
    print(f"    Accuracy:  {metrics['test']['Accuracy']:.4f}")
    print(f"    Precision: {metrics['test']['Precision']:.4f}")
    print(f"    Recall:    {metrics['test']['Recall']:.4f}")
    print(f"    F1-Score:  {metrics['test']['F1']:.4f}")
    print(f"    ROC-AUC:   {metrics['test']['ROC_AUC']:.4f}")
    
    # Confusion Matrix
    cm = confusion_matrix(data_dict['y_clf_test'], y_pred_test)
    print(f"\n  Confusion Matrix:")
    print(f"    True Negatives:  {cm[0,0]}")
    print(f"    False Positives: {cm[0,1]}")
    print(f"    False Negatives: {cm[1,0]}")
    print(f"    True Positives:  {cm[1,1]}")
    
    return {
        'metrics': metrics,
        'y_pred_test': y_pred_test,
        'y_proba_test': y_proba_test,
        'y_true_test': data_dict['y_clf_test'],
        'confusion_matrix': cm
    }


def plot_feature_importance(models_dict, feature_cols, output_dir):
    """
    Plot feature importance for both models.
    """
    print("\nGenerating feature importance plots...")
    
    fig, axes = plt.subplots(1, 2, figsize=(16, 8))
    
    # Regression model
    reg_importance = models_dict['regression'].feature_importances_
    reg_indices = np.argsort(reg_importance)[-20:][::-1]
    
    axes[0].barh(range(20), reg_importance[reg_indices])
    axes[0].set_yticks(range(20))
    axes[0].set_yticklabels([feature_cols[i] for i in reg_indices])
    axes[0].set_xlabel('Importance')
    axes[0].set_title('Regression Model - Top 20 Features')
    axes[0].invert_yaxis()
    
    # Classification model
    clf_importance = models_dict['classification'].feature_importances_
    clf_indices = np.argsort(clf_importance)[-20:][::-1]
    
    axes[1].barh(range(20), clf_importance[clf_indices])
    axes[1].set_yticks(range(20))
    axes[1].set_yticklabels([feature_cols[i] for i in clf_indices])
    axes[1].set_xlabel('Importance')
    axes[1].set_title('Classification Model - Top 20 Features')
    axes[1].invert_yaxis()
    
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'feature_importance_plots.png'), dpi=150, bbox_inches='tight')
    print(f"  ✓ Saved: {os.path.join(output_dir, 'feature_importance_plots.png')}")
    plt.close()


def plot_evaluation_results(reg_results, clf_results, output_dir):
    """
    Plot evaluation results: scatter plot for regression, ROC curve for classification.
    """
    print("\nGenerating evaluation plots...")
    
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))
    
    # Regression: Actual vs Predicted (returns)
    axes[0].scatter(reg_results['y_true_test'], reg_results['y_pred_test'], alpha=0.5, s=10)
    min_val = min(reg_results['y_true_test'].min(), reg_results['y_pred_test'].min())
    max_val = max(reg_results['y_true_test'].max(), reg_results['y_pred_test'].max())
    axes[0].plot([min_val, max_val], [min_val, max_val], 'r--', lw=2)
    axes[0].set_xlabel('Actual Return (%)')
    axes[0].set_ylabel('Predicted Return (%)')
    axes[0].set_title('Regression: Actual vs Predicted Return')
    axes[0].grid(True, alpha=0.3)
    
    # Classification: ROC Curve
    fpr, tpr, _ = roc_curve(clf_results['y_true_test'], clf_results['y_proba_test'])
    axes[1].plot(fpr, tpr, lw=2, label=f"ROC (AUC = {clf_results['metrics']['test']['ROC_AUC']:.3f})")
    axes[1].plot([0, 1], [0, 1], 'r--', lw=2, label='Random')
    axes[1].set_xlabel('False Positive Rate')
    axes[1].set_ylabel('True Positive Rate')
    axes[1].set_title('Classification: ROC Curve')
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'evaluation_plots.png'), dpi=150, bbox_inches='tight')
    print(f"  ✓ Saved: {os.path.join(output_dir, 'evaluation_plots.png')}")
    plt.close()


# ============================================================================
# 5. MODEL PERSISTENCE MODULE
# ============================================================================

def save_models(models_dict, scaler, feature_cols, output_dir):
    """
    Save trained models and scaler to disk.
    """
    print("\n" + "="*70)
    print("SAVING MODELS")
    print("="*70)
    
    os.makedirs(output_dir, exist_ok=True)
    
    # Save models
    joblib.dump(models_dict['regression'], os.path.join(output_dir, 'xgboost_regression_model.pkl'))
    print(f"  ✓ Saved: xgboost_regression_model.pkl")
    
    joblib.dump(models_dict['classification'], os.path.join(output_dir, 'xgboost_classification_model.pkl'))
    print(f"  ✓ Saved: xgboost_classification_model.pkl")
    
    # Save scaler
    joblib.dump(scaler, os.path.join(output_dir, 'feature_scaler.pkl'))
    print(f"  ✓ Saved: feature_scaler.pkl")
    
    # Save feature columns
    joblib.dump(feature_cols, os.path.join(output_dir, 'feature_columns.pkl'))
    print(f"  ✓ Saved: feature_columns.pkl")


def save_evaluation_report(reg_results, clf_results, output_dir):
    """
    Save evaluation report to text file.
    """
    report_path = os.path.join(output_dir, 'model_evaluation_report.txt')
    
    with open(report_path, 'w') as f:
        f.write("="*70 + "\n")
        f.write("XGBOOST PRICE PREDICTION MODEL - EVALUATION REPORT\n")
        f.write("="*70 + "\n\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Prediction Horizon: {PREDICTION_HORIZON} candles\n\n")
        
        # Regression metrics
        f.write("REGRESSION MODEL METRICS (Predicting Return %)\n")
        f.write("-"*70 + "\n")
        for split in ['train', 'val', 'test']:
            f.write(f"\n{split.upper()} Set:\n")
            f.write(f"  MAE:  {reg_results['metrics'][split]['MAE']:.4f}% (return prediction error)\n")
            f.write(f"  RMSE: {reg_results['metrics'][split]['RMSE']:.4f}% (return prediction error)\n")
            f.write(f"  MAPE: {reg_results['metrics'][split]['MAPE']:.4f}% (mean absolute return error)\n")
            f.write(f"  R²:   {reg_results['metrics'][split]['R2']:.4f}\n")
        
        # Classification metrics
        f.write("\n\nCLASSIFICATION MODEL METRICS\n")
        f.write("-"*70 + "\n")
        for split in ['train', 'val', 'test']:
            f.write(f"\n{split.upper()} Set:\n")
            f.write(f"  Accuracy:  {clf_results['metrics'][split]['Accuracy']:.4f}\n")
            f.write(f"  Precision: {clf_results['metrics'][split]['Precision']:.4f}\n")
            f.write(f"  Recall:    {clf_results['metrics'][split]['Recall']:.4f}\n")
            f.write(f"  F1-Score:  {clf_results['metrics'][split]['F1']:.4f}\n")
        
        f.write(f"\n  Test Set ROC-AUC: {clf_results['metrics']['test']['ROC_AUC']:.4f}\n")
    
    print(f"  ✓ Saved: model_evaluation_report.txt")


def save_predictions(reg_results, clf_results, output_dir):
    """
    Save test set predictions to CSV.
    """
    predictions_df = pd.DataFrame({
        'Actual_Return_Pct': reg_results['y_true_test'],
        'Predicted_Return_Pct': reg_results['y_pred_test'],
        'Return_Error_Pct': reg_results['y_true_test'] - reg_results['y_pred_test'],
        'Actual_Direction': clf_results['y_true_test'],
        'Predicted_Direction': clf_results['y_pred_test'],
        'Direction_Probability': clf_results['y_proba_test']
    })
    
    predictions_df.to_csv(os.path.join(output_dir, 'predictions.csv'), index=False)
    print(f"  ✓ Saved: predictions.csv ({len(predictions_df):,} predictions)")


# ============================================================================
# 6. PREDICTION FUNCTION
# ============================================================================

def predict_future_prices(models_dict, scaler, feature_cols, current_features, current_close_price, n_steps=5):
    """
    Predict future prices and directions using trained models.
    
    Args:
        models_dict: Dictionary with 'regression' and 'classification' models
        scaler: Fitted StandardScaler
        feature_cols: List of feature column names
        current_features: DataFrame with current features (must match feature_cols)
        current_close_price: Current close price (to convert return % back to absolute price)
        n_steps: Number of steps ahead to predict
    
    Returns:
        Dictionary with predictions
    """
    # Ensure features match
    if isinstance(current_features, pd.DataFrame):
        X = current_features[feature_cols].values
    else:
        X = current_features
    
    # Scale features
    X_scaled = scaler.transform(X.reshape(1, -1) if len(X.shape) == 1 else X)
    
    # Predict return percentage
    predicted_return_pct = models_dict['regression'].predict(X_scaled)[0]
    
    # Convert return % back to absolute price
    predicted_close_price = current_close_price * (1 + predicted_return_pct / 100)
    
    # Predict direction
    predicted_direction = models_dict['classification'].predict(X_scaled)[0]
    direction_probability = models_dict['classification'].predict_proba(X_scaled)[0, 1]
    
    return {
        'predicted_return_pct': predicted_return_pct,
        'predicted_close_price': predicted_close_price,
        'predicted_direction': 'UP' if predicted_direction == 1 else 'DOWN',
        'direction_probability': direction_probability
    }


# ============================================================================
# 7. MAIN EXECUTION FLOW
# ============================================================================

def main():
    """
    Main execution flow.
    """
    print("="*70)
    print("XGBOOST PRICE PREDICTION MODEL")
    print("="*70)
    print(f"Prediction Horizon: {PREDICTION_HORIZON} candles ahead")
    print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    try:
        # 1. Find metalogs folder
        metalogs_path = find_metalogs_folder()
        
        # 2. Load all data files
        ohlc_df = load_ohlc_data(metalogs_path)
        metadata_dict = load_metadata_files(metalogs_path)
        
        # 3. Merge datasets
        merged_df = merge_all_data(ohlc_df, metadata_dict)
        
        # 4. Engineer features
        df_features = engineer_features(merged_df)
        
        # 5. Prepare data for training
        target_reg = f'target_return_{PREDICTION_HORIZON}'  # Use return instead of absolute price
        target_clf = f'target_direction_{PREDICTION_HORIZON}'
        data_dict = prepare_data(df_features, target_reg, target_clf)
        
        # 6. Train models
        reg_model = train_regression_model(data_dict)
        clf_model = train_classification_model(data_dict)
        
        models_dict = {
            'regression': reg_model,
            'classification': clf_model
        }
        
        # 7. Evaluate models
        reg_results = evaluate_regression_model(reg_model, data_dict)
        clf_results = evaluate_classification_model(clf_model, data_dict)
        
        # 8. Generate plots
        results_dir = os.path.join(os.path.dirname(metalogs_path), 'results')
        models_dir = os.path.join(os.path.dirname(metalogs_path), 'models')
        
        os.makedirs(results_dir, exist_ok=True)
        os.makedirs(models_dir, exist_ok=True)
        
        plot_feature_importance(models_dict, data_dict['feature_cols'], results_dir)
        plot_evaluation_results(reg_results, clf_results, results_dir)
        
        # 9. Save models and results
        save_models(models_dict, data_dict['scaler'], data_dict['feature_cols'], models_dir)
        save_evaluation_report(reg_results, clf_results, results_dir)
        save_predictions(reg_results, clf_results, results_dir)
        
        # 10. Print summary
        print("\n" + "="*70)
        print("SUMMARY")
        print("="*70)
        print(f"✓ Models trained and saved to: {models_dir}")
        print(f"✓ Results saved to: {results_dir}")
        print(f"\nRegression Model - Test Set (Return Prediction):")
        print(f"  MAE:  {reg_results['metrics']['test']['MAE']:.4f}%")
        print(f"  RMSE: {reg_results['metrics']['test']['RMSE']:.4f}%")
        print(f"  R²:   {reg_results['metrics']['test']['R2']:.4f}")
        print(f"\nClassification Model - Test Set:")
        print(f"  Accuracy:  {clf_results['metrics']['test']['Accuracy']:.4f}")
        print(f"  F1-Score:  {clf_results['metrics']['test']['F1']:.4f}")
        print(f"  ROC-AUC:   {clf_results['metrics']['test']['ROC_AUC']:.4f}")
        print("\n" + "="*70)
        print("COMPLETE!")
        print("="*70)
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
