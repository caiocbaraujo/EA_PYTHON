"""
Comprehensive Backtest Evaluator
Runs backtest with optimized parameters and generates detailed analysis:
- All trades executed
- P/L analysis by day/hour/period
- Position analysis
- Equity curve
- Drawdown analysis
- Win/loss distribution
- Performance metrics

Supported Parameters:
- mult_tp: Take profit multiplier
- lucro_min: Minimum profit threshold (R$)
- score_c_in / score_v_in: Score thresholds for entry signals (buy/sell)
- score_c_out / score_v_out: Score thresholds for exit signals (buy/sell)
- gm: Grid multiplier (X10_GRID, X12_GRID, X15_GRID, X20_GRID)
- inicio_op / limite_op: Trading hours (HH:MM format)

The evaluator can load parameters from optimization CSV files or accept them directly.
It generates comprehensive reports, CSV files, and visualization plots.
"""

import os
import sys
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict, Optional

# Try to import scipy for advanced statistics, fallback to numpy/pandas if not available
try:
    from scipy import stats
    HAS_SCIPY = True
except ImportError:
    HAS_SCIPY = False

# Adicionar diretório pai ao path
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
if project_root not in sys.path:
    sys.path.insert(0, project_root)
parent_dir = os.path.dirname(current_dir)

from expert_advisor_python.config.parameters import EAParameters
from expert_advisor_python.simulation.backtest_engine import BacktestEngine
from expert_advisor_python.simulation.performance_analyzer import PerformanceAnalyzer

# Configure matplotlib for better plots
try:
    plt.style.use('seaborn-v0_8-darkgrid')
except:
    plt.style.use('seaborn-darkgrid')
sns.set_palette("husl")


class BacktestEvaluator:
    """Comprehensive backtest evaluation and analysis"""
    
    def __init__(self, params: EAParameters, results: Dict):
        self.params = params
        self.results = results
        self.trades_df = None
        self.logs_df = None
        
        if results.get('trades'):
            self.trades_df = pd.DataFrame(results['trades'])
            # Convert timestamps to datetime if they're strings
            if 'entry_time' in self.trades_df.columns:
                self.trades_df['entry_time'] = pd.to_datetime(self.trades_df['entry_time'])
            if 'exit_time' in self.trades_df.columns:
                self.trades_df['exit_time'] = pd.to_datetime(self.trades_df['exit_time'])
        
        if results.get('logs'):
            self.logs_df = pd.DataFrame(results['logs'])
            if 'timestamp' in self.logs_df.columns:
                self.logs_df['timestamp'] = pd.to_datetime(self.logs_df['timestamp'])
    
    def calculate_detailed_metrics(self) -> Dict:
        """Calculate comprehensive performance metrics"""
        if self.trades_df is None or len(self.trades_df) == 0:
            return {}
        
        trades = self.trades_df.copy()
        
        # Basic metrics
        total_trades = len(trades)
        total_profit = trades['profit'].sum()
        winning_trades = trades[trades['profit'] > 0]
        losing_trades = trades[trades['profit'] <= 0]
        
        win_rate = len(winning_trades) / total_trades * 100 if total_trades > 0 else 0
        avg_profit = trades['profit'].mean()
        avg_win = winning_trades['profit'].mean() if len(winning_trades) > 0 else 0
        avg_loss = losing_trades['profit'].mean() if len(losing_trades) > 0 else 0
        
        # Profit Factor
        gross_profit = winning_trades['profit'].sum() if len(winning_trades) > 0 else 0
        gross_loss = abs(losing_trades['profit'].sum()) if len(losing_trades) > 0 else 0
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else 99.9
        
        # Drawdown analysis
        trades_sorted = trades.sort_values('entry_time')
        cumulative = trades_sorted['profit'].cumsum()
        running_max = cumulative.cummax()
        drawdown = cumulative - running_max
        max_drawdown = drawdown.min()
        max_drawdown_pct = (max_drawdown / running_max.max() * 100) if running_max.max() > 0 else 0
        
        # Recovery factor
        recovery_factor = abs(total_profit / max_drawdown) if max_drawdown < 0 else 0
        
        # Sharpe Ratio
        if len(trades) > 1:
            returns = trades['profit']
            sharpe = returns.mean() / returns.std() * np.sqrt(252) if returns.std() > 0 else 0
        else:
            sharpe = 0
        
        # Trade duration
        if 'entry_time' in trades.columns and 'exit_time' in trades.columns:
            trades['duration'] = (trades['exit_time'] - trades['entry_time']).dt.total_seconds() / 60  # minutes
            avg_duration = trades['duration'].mean()
            median_duration = trades['duration'].median()
        else:
            avg_duration = 0
            median_duration = 0
        
        # Largest win/loss
        largest_win = winning_trades['profit'].max() if len(winning_trades) > 0 else 0
        largest_loss = losing_trades['profit'].min() if len(losing_trades) > 0 else 0
        
        # Consecutive wins/losses
        trades_sorted['is_win'] = trades_sorted['profit'] > 0
        consecutive_wins = self._calculate_max_consecutive(trades_sorted['is_win'], True)
        consecutive_losses = self._calculate_max_consecutive(trades_sorted['is_win'], False)
        
        return {
            'total_trades': total_trades,
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades),
            'total_profit': total_profit,
            'win_rate': win_rate,
            'avg_profit': avg_profit,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': profit_factor,
            'gross_profit': gross_profit,
            'gross_loss': gross_loss,
            'max_drawdown': max_drawdown,
            'max_drawdown_pct': max_drawdown_pct,
            'recovery_factor': recovery_factor,
            'sharpe_ratio': sharpe,
            'largest_win': largest_win,
            'largest_loss': largest_loss,
            'consecutive_wins': consecutive_wins,
            'consecutive_losses': consecutive_losses,
            'avg_duration_minutes': avg_duration,
            'median_duration_minutes': median_duration
        }
    
    def _calculate_max_consecutive(self, series: pd.Series, value: bool) -> int:
        """Calculate maximum consecutive True/False values"""
        if len(series) == 0:
            return 0
        groups = (series != series.shift()).cumsum()
        consecutive = series.groupby(groups).sum() if value else (~series).groupby(groups).sum()
        return int(consecutive.max()) if len(consecutive) > 0 else 0
    
    def analyze_by_day(self) -> pd.DataFrame:
        """Analyze performance by trading day"""
        if self.trades_df is None or len(self.trades_df) == 0:
            return pd.DataFrame()
        
        trades = self.trades_df.copy()
        trades['date'] = trades['entry_time'].dt.date
        
        # Sort by entry time
        trades_sorted = trades.sort_values('entry_time')
        
        # Group by date and calculate daily stats first
        daily_stats = trades_sorted.groupby('date').agg({
            'profit': ['sum', 'count', 'mean'],
            'entry_time': 'first'
        }).reset_index()
        
        daily_stats.columns = ['date', 'daily_profit', 'daily_trades', 'avg_profit_per_trade', 
                              'first_trade_time']
        daily_stats = daily_stats.sort_values('date')
        
        # Calculate daily cumulative profit (resets each day)
        # For each day, track the running profit starting from 0
        daily_runner_ups = []
        daily_min_equities = []
        
        # Process dates in sorted order to match daily_stats
        for date in sorted(daily_stats['date']):
            day_trades = trades_sorted[trades_sorted['date'] == date].copy()
            # Sort by entry time within the day
            day_trades = day_trades.sort_values('entry_time')
            # Calculate cumulative profit for this day only (starting from 0)
            day_trades['daily_cumulative'] = day_trades['profit'].cumsum()
            # Runner up is the maximum profit reached during this day
            daily_runner_ups.append(day_trades['daily_cumulative'].max())
            daily_min_equities.append(day_trades['daily_cumulative'].min())
        
        # Add runner up (maximum profit reached each day, reset each day)
        daily_stats['runner_up'] = daily_runner_ups
        daily_stats['min_equity_daily'] = daily_min_equities
        
        # Calculate overall cumulative profit (across all days)
        daily_stats['cumulative_profit'] = daily_stats['daily_profit'].cumsum()
        
        # Calculate daily drawdown (difference between max and min equity for the day)
        daily_stats['daily_drawdown'] = daily_stats['runner_up'] - daily_stats['min_equity_daily']
        
        return daily_stats
    
    def analyze_by_hour(self) -> pd.DataFrame:
        """Analyze performance by hour of day"""
        if self.trades_df is None or len(self.trades_df) == 0:
            return pd.DataFrame()
        
        trades = self.trades_df.copy()
        trades['hour'] = trades['entry_time'].dt.hour
        
        hourly_stats = trades.groupby('hour').agg({
            'profit': ['sum', 'count', 'mean'],
        }).reset_index()
        
        hourly_stats.columns = ['hour', 'hourly_profit', 'hourly_trades', 'avg_profit_per_trade']
        hourly_stats = hourly_stats.sort_values('hour')
        
        return hourly_stats
    
    def calculate_runner_up_statistics(self) -> Dict:
        """Calculate statistics for daily runner up (maximum profit per day)"""
        daily_df = self.analyze_by_day()
        if len(daily_df) == 0 or 'runner_up' not in daily_df.columns:
            return {}
        
        runner_ups = daily_df['runner_up']
        
        stats_dict = {
            'count': len(runner_ups),
            'mean': float(runner_ups.mean()),
            'median': float(runner_ups.median()),
            'std': float(runner_ups.std()),
            'min': float(runner_ups.min()),
            'max': float(runner_ups.max()),
            'q25': float(runner_ups.quantile(0.25)),
            'q75': float(runner_ups.quantile(0.75))
        }
        
        # Calculate kurtosis and skewness if we have enough data
        if len(runner_ups) > 3:
            if HAS_SCIPY:
                stats_dict['kurtosis'] = float(stats.kurtosis(runner_ups))
                stats_dict['skewness'] = float(stats.skew(runner_ups))
            else:
                stats_dict['kurtosis'] = float(runner_ups.kurtosis())
                stats_dict['skewness'] = float(runner_ups.skew())
        else:
            stats_dict['kurtosis'] = None
            stats_dict['skewness'] = None
        
        return stats_dict
    
    def analyze_by_position_type(self) -> pd.DataFrame:
        """Analyze performance by position type (COMPRA/VENDA)"""
        if self.trades_df is None or len(self.trades_df) == 0:
            return pd.DataFrame()
        
        if 'type' not in self.trades_df.columns:
            return pd.DataFrame()
        
        trades = self.trades_df.copy()
        
        type_stats = trades.groupby('type').agg({
            'profit': ['sum', 'count', 'mean'],
        }).reset_index()
        
        type_stats.columns = ['position_type', 'total_profit', 'trade_count', 'avg_profit']
        
        return type_stats
    
    def generate_equity_curve(self) -> pd.DataFrame:
        """Generate equity curve data"""
        if self.trades_df is None or len(self.trades_df) == 0:
            return pd.DataFrame()
        
        trades = self.trades_df.sort_values('entry_time').copy()
        trades['cumulative_profit'] = trades['profit'].cumsum()
        trades['equity'] = trades['cumulative_profit']
        
        # Calculate running max for drawdown
        trades['running_max'] = trades['equity'].cummax()
        trades['drawdown'] = trades['equity'] - trades['running_max']
        trades['drawdown_pct'] = (trades['drawdown'] / trades['running_max'] * 100).fillna(0)
        
        return trades[['entry_time', 'equity', 'running_max', 'drawdown', 'drawdown_pct']]
    
    def save_all_trades_csv(self, output_dir: str):
        """Save all trades to CSV with full details"""
        if self.trades_df is None or len(self.trades_df) == 0:
            print("⚠️  No trades to save")
            return
        
        os.makedirs(output_dir, exist_ok=True)
        output_file = os.path.join(output_dir, 'all_trades_detailed.csv')
        
        # Sort by entry time
        trades_sorted = self.trades_df.sort_values('entry_time').copy()
        
        # Add additional calculated columns
        if 'entry_time' in trades_sorted.columns and 'exit_time' in trades_sorted.columns:
            trades_sorted['duration_minutes'] = (
                (trades_sorted['exit_time'] - trades_sorted['entry_time']).dt.total_seconds() / 60
            )
            trades_sorted['entry_date'] = trades_sorted['entry_time'].dt.date
            trades_sorted['entry_hour'] = trades_sorted['entry_time'].dt.hour
            trades_sorted['entry_day_of_week'] = trades_sorted['entry_time'].dt.day_name()
        
        # Add cumulative profit
        trades_sorted['cumulative_profit'] = trades_sorted['profit'].cumsum()
        
        trades_sorted.to_csv(output_file, index=False)
        print(f"✓ Trades CSV: {len(trades_sorted)} trades")
    
    def save_pl_analysis_csv(self, output_dir: str):
        """Save P/L analysis to CSV files"""
        os.makedirs(output_dir, exist_ok=True)
        
        # Daily analysis
        daily_df = self.analyze_by_day()
        if len(daily_df) > 0:
            daily_file = os.path.join(output_dir, 'pl_analysis_daily.csv')
            daily_df.to_csv(daily_file, index=False)
            print(f"✓ Daily P/L CSV: {len(daily_df)} days")
        
        # Hourly analysis
        hourly_df = self.analyze_by_hour()
        if len(hourly_df) > 0:
            hourly_file = os.path.join(output_dir, 'pl_analysis_hourly.csv')
            hourly_df.to_csv(hourly_file, index=False)
            print(f"✓ Hourly P/L CSV: {len(hourly_df)} hours")
        
        # Position type analysis
        type_df = self.analyze_by_position_type()
        if len(type_df) > 0:
            type_file = os.path.join(output_dir, 'pl_analysis_by_position_type.csv')
            type_df.to_csv(type_file, index=False)
            print(f"✓ Position type CSV: {len(type_df)} types")
    
    def generate_plots(self, output_dir: str):
        """Generate visualization plots"""
        if self.trades_df is None or len(self.trades_df) == 0:
            print("⚠️  No trades to plot")
            return
        
        os.makedirs(output_dir, exist_ok=True)
        
        # 1. Equity Curve
        equity_df = self.generate_equity_curve()
        if len(equity_df) > 0:
            fig, axes = plt.subplots(2, 1, figsize=(14, 10))
            
            # Equity curve
            axes[0].plot(equity_df['entry_time'], equity_df['equity'], label='Equity', linewidth=2)
            axes[0].plot(equity_df['entry_time'], equity_df['running_max'], '--', label='Running Max', alpha=0.7)
            axes[0].set_title('Equity Curve', fontsize=14, fontweight='bold')
            axes[0].set_xlabel('Date')
            axes[0].set_ylabel('Cumulative Profit (R$)')
            axes[0].legend()
            axes[0].grid(True, alpha=0.3)
            
            # Drawdown
            axes[1].fill_between(equity_df['entry_time'], equity_df['drawdown'], 0, 
                                color='red', alpha=0.3, label='Drawdown')
            axes[1].plot(equity_df['entry_time'], equity_df['drawdown'], 'r-', linewidth=1)
            axes[1].set_title('Drawdown', fontsize=14, fontweight='bold')
            axes[1].set_xlabel('Date')
            axes[1].set_ylabel('Drawdown (R$)')
            axes[1].legend()
            axes[1].grid(True, alpha=0.3)
            
            plt.tight_layout()
            plt.savefig(os.path.join(output_dir, 'equity_curve.png'), dpi=150, bbox_inches='tight')
            plt.close()
            print(f"✓ Equity curve plot")
        
        # 2. Profit Distribution
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        
        # Histogram
        axes[0].hist(self.trades_df['profit'], bins=50, edgecolor='black', alpha=0.7)
        axes[0].axvline(0, color='red', linestyle='--', linewidth=2, label='Break Even')
        axes[0].set_title('Profit Distribution', fontsize=14, fontweight='bold')
        axes[0].set_xlabel('Profit (R$)')
        axes[0].set_ylabel('Frequency')
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)
        
        # Box plot
        axes[1].boxplot(self.trades_df['profit'], vert=True)
        axes[1].axhline(0, color='red', linestyle='--', linewidth=2)
        axes[1].set_title('Profit Box Plot', fontsize=14, fontweight='bold')
        axes[1].set_ylabel('Profit (R$)')
        axes[1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'profit_distribution.png'), dpi=150, bbox_inches='tight')
        plt.close()
        print(f"✓ Profit distribution plot")
        
        # 3. Daily P/L
        daily_df = self.analyze_by_day()
        if len(daily_df) > 0:
            fig, axes = plt.subplots(3, 1, figsize=(14, 12))
            
            # Daily profit bars
            colors = ['green' if p > 0 else 'red' for p in daily_df['daily_profit']]
            axes[0].bar(range(len(daily_df)), daily_df['daily_profit'], color=colors, alpha=0.7)
            axes[0].axhline(0, color='black', linestyle='-', linewidth=1)
            axes[0].set_title('Daily Profit/Loss', fontsize=14, fontweight='bold')
            axes[0].set_xlabel('Trading Day')
            axes[0].set_ylabel('Daily Profit (R$)')
            axes[0].grid(True, alpha=0.3)
            
            # Cumulative profit
            axes[1].plot(daily_df['date'], daily_df['cumulative_profit'], linewidth=2, color='blue', label='Cumulative Profit')
            axes[1].set_title('Cumulative Profit Over Time', fontsize=14, fontweight='bold')
            axes[1].set_xlabel('Date')
            axes[1].set_ylabel('Cumulative Profit (R$)')
            axes[1].legend()
            axes[1].grid(True, alpha=0.3)
            plt.setp(axes[1].xaxis.get_majorticklabels(), rotation=45)
            
            # Daily runner up (max profit per day, resets each day)
            axes[2].bar(range(len(daily_df)), daily_df['runner_up'], color='steelblue', alpha=0.7)
            axes[2].axhline(daily_df['runner_up'].mean(), color='red', linestyle='--', linewidth=2, 
                           label=f'Mean: R$ {daily_df["runner_up"].mean():.2f}')
            axes[2].set_title('Maximum Profit Reached Each Day (Runner Up - Resets Each Day)', fontsize=14, fontweight='bold')
            axes[2].set_xlabel('Trading Day')
            axes[2].set_ylabel('Max Profit Per Day (R$)')
            axes[2].legend()
            axes[2].grid(True, alpha=0.3)
            
            plt.tight_layout()
            plt.savefig(os.path.join(output_dir, 'daily_pl_analysis.png'), dpi=150, bbox_inches='tight')
            plt.close()
            print(f"✓ Daily P/L plot")
        
        # 4. Hourly Performance
        hourly_df = self.analyze_by_hour()
        if len(hourly_df) > 0:
            fig, axes = plt.subplots(1, 2, figsize=(14, 6))
            
            # Hourly profit
            axes[0].bar(hourly_df['hour'], hourly_df['hourly_profit'], alpha=0.7, color='steelblue')
            axes[0].axhline(0, color='red', linestyle='--', linewidth=1)
            axes[0].set_title('Profit by Hour of Day', fontsize=14, fontweight='bold')
            axes[0].set_xlabel('Hour')
            axes[0].set_ylabel('Total Profit (R$)')
            axes[0].grid(True, alpha=0.3)
            
            # Hourly trade count
            axes[1].bar(hourly_df['hour'], hourly_df['hourly_trades'], alpha=0.7, color='orange')
            axes[1].set_title('Trade Count by Hour', fontsize=14, fontweight='bold')
            axes[1].set_xlabel('Hour')
            axes[1].set_ylabel('Number of Trades')
            axes[1].grid(True, alpha=0.3)
            
            plt.tight_layout()
            plt.savefig(os.path.join(output_dir, 'hourly_performance.png'), dpi=150, bbox_inches='tight')
            plt.close()
            print(f"✓ Hourly performance plot")
    
    def generate_report(self, output_dir: str):
        """Generate comprehensive text report"""
        os.makedirs(output_dir, exist_ok=True)
        report_file = os.path.join(output_dir, 'backtest_evaluation_report.txt')
        
        metrics = self.calculate_detailed_metrics()
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("="*70 + "\n")
            f.write("COMPREHENSIVE BACKTEST EVALUATION REPORT\n")
            f.write("="*70 + "\n\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            # Parameters used
            f.write("PARAMETERS USED:\n")
            f.write("-"*70 + "\n")
            f.write(f"Mult_TP: {self.params.mult_tp}\n")
            f.write(f"Lucro_Min: {self.params.lucro_min}\n")
            f.write(f"Score_C_In: {self.params.score_c_in}\n")
            f.write(f"Score_V_In: {self.params.score_v_in}\n")
            f.write(f"Score_C_Out: {self.params.score_c_out}\n")
            f.write(f"Score_V_Out: {self.params.score_v_out}\n")
            f.write(f"Grid_Multiplier: {self.params.gm}\n")
            f.write(f"Trading Hours: {self.params.inicio_op} - {self.params.limite_op}\n")
            f.write("\n")
            
            # Performance Metrics
            f.write("PERFORMANCE METRICS:\n")
            f.write("-"*70 + "\n")
            f.write(f"Total Trades: {metrics.get('total_trades', 0)}\n")
            f.write(f"Winning Trades: {metrics.get('winning_trades', 0)}\n")
            f.write(f"Losing Trades: {metrics.get('losing_trades', 0)}\n")
            f.write(f"Win Rate: {metrics.get('win_rate', 0):.2f}%\n")
            f.write(f"\nTotal Profit: R$ {metrics.get('total_profit', 0):.2f}\n")
            f.write(f"Gross Profit: R$ {metrics.get('gross_profit', 0):.2f}\n")
            f.write(f"Gross Loss: R$ {metrics.get('gross_loss', 0):.2f}\n")
            f.write(f"Profit Factor: {metrics.get('profit_factor', 0):.2f}\n")
            f.write(f"\nAverage Profit per Trade: R$ {metrics.get('avg_profit', 0):.2f}\n")
            f.write(f"Average Win: R$ {metrics.get('avg_win', 0):.2f}\n")
            f.write(f"Average Loss: R$ {metrics.get('avg_loss', 0):.2f}\n")
            f.write(f"\nLargest Win: R$ {metrics.get('largest_win', 0):.2f}\n")
            f.write(f"Largest Loss: R$ {metrics.get('largest_loss', 0):.2f}\n")
            f.write(f"\nMax Consecutive Wins: {metrics.get('consecutive_wins', 0)}\n")
            f.write(f"Max Consecutive Losses: {metrics.get('consecutive_losses', 0)}\n")
            f.write(f"\nAverage Trade Duration: {metrics.get('avg_duration_minutes', 0):.2f} minutes\n")
            f.write(f"Median Trade Duration: {metrics.get('median_duration_minutes', 0):.2f} minutes\n")
            f.write(f"\nMax Drawdown: R$ {metrics.get('max_drawdown', 0):.2f} ({metrics.get('max_drawdown_pct', 0):.2f}%)\n")
            f.write(f"Recovery Factor: {metrics.get('recovery_factor', 0):.2f}\n")
            f.write(f"Sharpe Ratio: {metrics.get('sharpe_ratio', 0):.2f}\n")
            
            # Daily analysis summary
            daily_df = self.analyze_by_day()
            if len(daily_df) > 0:
                f.write("\n" + "="*70 + "\n")
                f.write("DAILY ANALYSIS SUMMARY:\n")
                f.write("-"*70 + "\n")
                f.write(f"Total Trading Days: {len(daily_df)}\n")
                f.write(f"Best Day: R$ {daily_df['daily_profit'].max():.2f}\n")
                f.write(f"Worst Day: R$ {daily_df['daily_profit'].min():.2f}\n")
                f.write(f"Average Daily Profit: R$ {daily_df['daily_profit'].mean():.2f}\n")
                f.write(f"Profitable Days: {len(daily_df[daily_df['daily_profit'] > 0])}\n")
                f.write(f"Losing Days: {len(daily_df[daily_df['daily_profit'] < 0])}\n")
                f.write(f"\nMaximum Profit Reached Per Day (Runner Up - Resets Each Day):\n")
                f.write(f"  Highest Daily Peak: R$ {daily_df['runner_up'].max():.2f}\n")
                f.write(f"  Average Daily Peak: R$ {daily_df['runner_up'].mean():.2f}\n")
                f.write(f"  Lowest Daily Peak: R$ {daily_df['runner_up'].min():.2f}\n")
                f.write(f"  Median Daily Peak: R$ {daily_df['runner_up'].median():.2f}\n")
                f.write(f"  Standard Deviation: R$ {daily_df['runner_up'].std():.2f}\n")
                # Calculate kurtosis and skewness
                if len(daily_df) > 3:  # Need at least 4 values for kurtosis
                    if HAS_SCIPY:
                        kurtosis = stats.kurtosis(daily_df['runner_up'])
                        skewness = stats.skew(daily_df['runner_up'])
                    else:
                        # Fallback to pandas methods
                        kurtosis = daily_df['runner_up'].kurtosis()
                        skewness = daily_df['runner_up'].skew()
                    f.write(f"  Kurtosis: {kurtosis:.4f}\n")
                    f.write(f"  Skewness (Asymmetry): {skewness:.4f}\n")
                else:
                    f.write(f"  Kurtosis: N/A (insufficient data)\n")
                    f.write(f"  Skewness (Asymmetry): N/A (insufficient data)\n")
            
            # Hourly analysis summary
            hourly_df = self.analyze_by_hour()
            if len(hourly_df) > 0:
                f.write("\n" + "="*70 + "\n")
                f.write("HOURLY ANALYSIS SUMMARY:\n")
                f.write("-"*70 + "\n")
                best_hour = hourly_df.loc[hourly_df['hourly_profit'].idxmax()]
                worst_hour = hourly_df.loc[hourly_df['hourly_profit'].idxmin()]
                f.write(f"Best Hour: {int(best_hour['hour'])}h - R$ {best_hour['hourly_profit']:.2f} ({int(best_hour['hourly_trades'])} trades)\n")
                f.write(f"Worst Hour: {int(worst_hour['hour'])}h - R$ {worst_hour['hourly_profit']:.2f} ({int(worst_hour['hourly_trades'])} trades)\n")
        
        print(f"✓ Report: {os.path.basename(report_file)}")


def run_backtest_with_params(
    mult_tp: float = 1.0,
    lucro_min: float = 10.0,
    score_c_in: float = 25.0,
    score_v_in: float = 25.0,
    score_c_out: float = 15.0,
    score_v_out: float = 15.0,
    gm: str = 'X15_GRID',
    inicio_op: str = "09:00",
    limite_op: str = "17:30",
    base_path: Optional[str] = None
) -> Dict:
    """
    Run backtest with specified parameters.
    
    Args:
        mult_tp: Take profit multiplier
        lucro_min: Minimum profit in R$
        score_c_in: Score threshold for buy entries
        score_v_in: Score threshold for sell entries
        score_c_out: Score threshold for buy exits
        score_v_out: Score threshold for sell exits
        gm: Grid multiplier (X10_GRID, X12_GRID, X15_GRID, X20_GRID)
        inicio_op: Start time (HH:MM)
        limite_op: End time (HH:MM)
        base_path: Base path (defaults to parent directory)
    
    Returns:
        Results dictionary from BacktestEngine
    """
    if base_path is None:
        base_path = parent_dir
    
    metalogs_path = os.path.join(base_path, "metalogs")
    tick_data_path = os.path.join(metalogs_path, "OHLC.csv")
    
    if not os.path.exists(tick_data_path):
        raise FileNotFoundError(f"OHLC.csv not found in {metalogs_path}")
    
    # Create parameters
    params = EAParameters()
    # Ensure mult_tp is a decimal number (double/float)
    params.mult_tp = float(mult_tp) if mult_tp is not None else 1.0
    params.lucro_min = lucro_min
    params.score_c_in = score_c_in
    params.score_v_in = score_v_in
    params.score_c_out = score_c_out
    params.score_v_out = score_v_out
    params.gm = gm
    params.inicio_op = inicio_op
    params.limite_op = limite_op
    
    # Disable extra Python parameters for MT5 fidelity
    params.usar_tp_dinamico = False
    params.usar_filtro_volatilidade = False
    
    # Run backtest
    print(f"\n▶ Running backtest | TP={mult_tp} | LucroMin={lucro_min} | ScoreIn={score_c_in}/{score_v_in} | ScoreOut={score_c_out}/{score_v_out} | GM={gm} | {inicio_op}-{limite_op}")
    
    engine = BacktestEngine(tick_data_path, params, indicator_base_path=metalogs_path)
    results = engine.run()
    
    return results


def load_params_from_csv(csv_file: str, row_index: str = 'best_profit') -> Dict:
    """
    Load parameters from optimization CSV file.
    
    Expected CSV columns:
    - Mult_TP: Take profit multiplier
    - Lucro_Min: Minimum profit threshold
    - Score_In: Score threshold for entries (used for both score_c_in and score_v_in)
    - Score_Out: Score threshold for exits (used for both score_c_out and score_v_out, default: 15.0)
    - Grid_Mult: Grid multiplier
    - Inicio_OP: Start time (optional, default: '09:00')
    - Limite_OP: End time (optional, default: '17:30')
    
    Args:
        csv_file: Path to CSV file with optimization results
        row_index: Index of row to use: 'best_profit', 'best_pf', integer index, or -1 for last
    
    Returns:
        Dictionary with parameters including:
        - mult_tp, lucro_min, score_c_in, score_v_in, score_c_out, score_v_out
        - gm, inicio_op, limite_op
    
    Note:
        If 'Score_Out' column is not present in the CSV, defaults to 15.0 for backward compatibility.
    """
    df = pd.read_csv(csv_file)
    
    if row_index == 'best_profit':
        row = df.loc[df['Lucro_Liquido'].idxmax()]
    elif row_index == 'best_pf':
        row = df.loc[df['Profit_Factor'].idxmax()]
    elif isinstance(row_index, int) and row_index == -1:
        row = df.iloc[-1]
    elif isinstance(row_index, int):
        row = df.iloc[row_index]
    else:
        raise ValueError(f"Invalid row_index: {row_index}. Use 'best_profit', 'best_pf', integer, or -1")
    
    return {
        'mult_tp': float(row['Mult_TP']),  # Ensure it's a decimal number
        'lucro_min': row['Lucro_Min'],
        'score_c_in': row['Score_In'],
        'score_v_in': row['Score_In'],
        'score_c_out': row.get('Score_Out', 15.0),  # Default 15.0 if not present
        'score_v_out': row.get('Score_Out', 15.0),  # Default 15.0 if not present
        'gm': row['Grid_Mult'],
        'inicio_op': row.get('Inicio_OP', '09:00'),
        'limite_op': row.get('Limite_OP', '17:30')
    }


def main():
    """
    Main function for comprehensive backtest evaluation.
    
    Can load parameters from CSV file or accept them via command-line arguments.
    Supports all optimization parameters including score_out (score_c_out/score_v_out).
    
    Usage examples:
        # Load from CSV (best profit row)
        python backtest_evaluator.py --csv resultados/otimizacao_todos_periodos.csv --row best_profit
        
        # Load from CSV (best profit factor row)
        python backtest_evaluator.py --csv resultados/otimizacao_todos_periodos.csv --row best_pf
        
        # Use specific parameters
        python backtest_evaluator.py --mult_tp 0.8 --lucro_min 10.0 --score_in 25.0 --score_out 15.0 --gm X12_GRID
        
        # Load specific row by index
        python backtest_evaluator.py --csv resultados/otimizacao.csv --row 5
    """
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Comprehensive Backtest Evaluator - Analyzes backtest results with detailed metrics, plots, and reports',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Load best profit from CSV:
    %(prog)s --csv resultados/otimizacao.csv --row best_profit
  
  Use specific parameters:
    %(prog)s --mult_tp 0.8 --lucro_min 10.0 --score_in 25.0 --score_out 15.0 --gm X12_GRID
  
  Load best profit factor:
    %(prog)s --csv resultados/otimizacao.csv --row best_pf
        """
    )
    parser.add_argument('--csv', type=str, help='CSV file with optimization results')
    parser.add_argument('--row', type=str, default='best_profit', 
                       help='Row to use: index (0,1,2...), "best_profit", "best_pf", or -1 for last')
    parser.add_argument('--mult_tp', type=float, help='Take profit multiplier')
    parser.add_argument('--lucro_min', type=float, help='Minimum profit')
    parser.add_argument('--score_in', type=float, help='Score threshold for entry')
    parser.add_argument('--score_out', type=float, help='Score threshold for exit')
    parser.add_argument('--gm', type=str, help='Grid multiplier')
    parser.add_argument('--inicio_op', type=str, default='09:00', help='Start time')
    parser.add_argument('--limite_op', type=str, default='17:30', help='End time')
    parser.add_argument('--output', type=str, help='Output directory (default: resultados/backtest_evaluation)')
    
    args = parser.parse_args()
    
    # Load parameters
    if args.csv:
        print(f"📂 Loading params from: {os.path.basename(args.csv)} (row: {args.row})")
        try:
            params_dict = load_params_from_csv(args.csv, args.row)
            print(f"   TP={params_dict['mult_tp']} | LucroMin={params_dict['lucro_min']} | ScoreIn={params_dict['score_c_in']} | ScoreOut={params_dict['score_c_out']} | GM={params_dict['gm']}")
        except Exception as e:
            print(f"❌ Error loading CSV: {e}")
            return
    else:
        params_dict = {
            'mult_tp': float(args.mult_tp) if args.mult_tp is not None else 1.0,  # Ensure decimal
            'lucro_min': args.lucro_min or 10.0,
            'score_c_in': args.score_in or 25.0,
            'score_v_in': args.score_in or 25.0,
            'score_c_out': args.score_out or 15.0,
            'score_v_out': args.score_out or 15.0,
            'gm': args.gm or 'X15_GRID',
            'inicio_op': args.inicio_op,
            'limite_op': args.limite_op
        }
    
    # Run backtest
    try:
        results = run_backtest_with_params(**params_dict)
    except Exception as e:
        print(f"❌ Backtest error: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Create evaluator
    params = EAParameters()
    for key, value in params_dict.items():
        setattr(params, key, value)
    
    evaluator = BacktestEvaluator(params, results)
    
    # Set output directory
    if args.output:
        output_dir = args.output
    else:
        output_dir = os.path.join(parent_dir, "resultados", "backtest_evaluation")
    
    os.makedirs(output_dir, exist_ok=True)
    
    print("\n" + "="*70)
    print("📊 GENERATING ANALYSIS")
    print("="*70)
    
    # Calculate metrics first for daily progress display
    metrics = evaluator.calculate_detailed_metrics()
    daily_df = evaluator.analyze_by_day()
    runner_up_stats = evaluator.calculate_runner_up_statistics()
    
    # Display daily progress with runner up and cumulative PnL
    if len(daily_df) > 0:
        print("\n📅 Daily Progress (Runner Up | Daily P/L | Cumulative PnL):")
        print("-" * 70)
        for idx, row in daily_df.iterrows():
            date_str = str(row['date'])
            runner_up = row['runner_up']
            daily_pl = row['daily_profit']
            cum_pnl = row['cumulative_profit']
            trades = row['daily_trades']
            print(f"  {date_str} | RU: R${runner_up:7.2f} | Daily: R${daily_pl:7.2f} | Cum: R${cum_pnl:8.2f} | Trades: {int(trades)}")
        print("-" * 70)
    
    # Save all trades
    evaluator.save_all_trades_csv(output_dir)
    
    # Save P/L analysis
    evaluator.save_pl_analysis_csv(output_dir)
    
    # Generate plots
    evaluator.generate_plots(output_dir)
    
    # Generate report
    evaluator.generate_report(output_dir)
    
    # Print compact summary
    print("\n" + "="*70)
    print("📈 SUMMARY")
    print("="*70)
    print(f"Trades: {metrics.get('total_trades', 0)} | WinRate: {metrics.get('win_rate', 0):.1f}% | PF: {metrics.get('profit_factor', 0):.2f}")
    print(f"Total PnL: R$ {metrics.get('total_profit', 0):.2f} | MaxDD: R$ {metrics.get('max_drawdown', 0):.2f}")
    
    if runner_up_stats:
        print(f"\n🏆 Runner Up Stats (Max Daily Profit - Resets Each Day):")
        print(f"   Mean: R$ {runner_up_stats.get('mean', 0):.2f} | Median: R$ {runner_up_stats.get('median', 0):.2f} | Std: R$ {runner_up_stats.get('std', 0):.2f}")
        print(f"   Min: R$ {runner_up_stats.get('min', 0):.2f} | Max: R$ {runner_up_stats.get('max', 0):.2f} | Q25: R$ {runner_up_stats.get('q25', 0):.2f} | Q75: R$ {runner_up_stats.get('q75', 0):.2f}")
        if runner_up_stats.get('kurtosis') is not None:
            print(f"   Kurtosis: {runner_up_stats.get('kurtosis', 0):.4f} | Skewness: {runner_up_stats.get('skewness', 0):.4f}")
    
    print(f"\n💾 Results saved to: {output_dir}")
    print("="*70)


if __name__ == "__main__":
    main()
