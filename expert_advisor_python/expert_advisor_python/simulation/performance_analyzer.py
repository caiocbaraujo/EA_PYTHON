"""
Análise de Performance e Comparação
"""

import pandas as pd
from typing import Dict, List, Optional
import numpy as np


class PerformanceAnalyzer:
    """Analisa performance do backtest"""
    
    def __init__(self, results: Dict):
        self.results = results
        self.trades_df = None
        
        if results.get('trades'):
            self.trades_df = pd.DataFrame(results['trades'])
    
    def calculate_metrics(self) -> Dict:
        """Calcula métricas de performance"""
        if self.trades_df is None or len(self.trades_df) == 0:
            return {}
        
        trades = self.trades_df
        
        # Métricas básicas
        total_trades = len(trades)
        total_profit = trades['profit'].sum()
        winning_trades = trades[trades['profit'] > 0]
        losing_trades = trades[trades['profit'] <= 0]
        
        win_rate = len(winning_trades) / total_trades * 100 if total_trades > 0 else 0
        avg_profit = trades['profit'].mean()
        avg_win = winning_trades['profit'].mean() if len(winning_trades) > 0 else 0
        avg_loss = losing_trades['profit'].mean() if len(losing_trades) > 0 else 0
        
        # Drawdown
        cumulative = trades['profit'].cumsum()
        running_max = cumulative.cummax()
        drawdown = cumulative - running_max
        max_drawdown = drawdown.min()
        
        # Sharpe Ratio (simplificado)
        if len(trades) > 1:
            returns = trades['profit']
            sharpe = returns.mean() / returns.std() * np.sqrt(252) if returns.std() > 0 else 0
        else:
            sharpe = 0
        
        return {
            'total_trades': total_trades,
            'total_profit': total_profit,
            'win_rate': win_rate,
            'avg_profit': avg_profit,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'max_drawdown': max_drawdown,
            'sharpe_ratio': sharpe,
            'profit_factor': abs(winning_trades['profit'].sum() / losing_trades['profit'].sum()) if len(losing_trades) > 0 and losing_trades['profit'].sum() != 0 else 0
        }
    
    def generate_report(self) -> str:
        """Gera relatório textual de performance"""
        metrics = self.calculate_metrics()
        
        report = "\n" + "="*60 + "\n"
        report += "RELATÓRIO DE PERFORMANCE\n"
        report += "="*60 + "\n\n"
        
        report += f"Total de Trades: {metrics.get('total_trades', 0)}\n"
        report += f"Lucro Total: R$ {metrics.get('total_profit', 0):.2f}\n"
        report += f"Taxa de Acerto: {metrics.get('win_rate', 0):.2f}%\n"
        report += f"Lucro Médio: R$ {metrics.get('avg_profit', 0):.2f}\n"
        report += f"Lucro Médio (Ganhos): R$ {metrics.get('avg_win', 0):.2f}\n"
        report += f"Prejuízo Médio: R$ {metrics.get('avg_loss', 0):.2f}\n"
        report += f"Drawdown Máximo: R$ {metrics.get('max_drawdown', 0):.2f}\n"
        report += f"Sharpe Ratio: {metrics.get('sharpe_ratio', 0):.2f}\n"
        report += f"Profit Factor: {metrics.get('profit_factor', 0):.2f}\n"
        
        report += "\n" + "="*60 + "\n"
        
        return report


class ComparisonAnalyzer:
    """Compara resultados Python vs MT5"""
    
    def __init__(self, python_results: Dict, mt5_results: Optional[Dict] = None):
        self.python_results = python_results
        self.mt5_results = mt5_results
    
    def compare_signals(self, python_logs: List[Dict], mt5_logs: List[Dict]) -> Dict:
        """
        Compara sinais gerados em Python vs MT5
        """
        python_signals = [log for log in python_logs if log.get('event') == 'ENTRY_SIGNAL']
        mt5_signals = [log for log in mt5_logs if log.get('event') == 'ENTRY_SIGNAL'] if mt5_logs else []
        
        if len(mt5_signals) == 0:
            return {
                'python_signals': len(python_signals),
                'mt5_signals': 0,
                'match_rate': 0,
                'message': 'Sem dados MT5 para comparação'
            }
        
        # Alinhar por timestamp (com tolerância de 1 minuto)
        matches = 0
        for py_sig in python_signals:
            py_time = py_sig['timestamp']
            for mt5_sig in mt5_signals:
                mt5_time = mt5_sig['timestamp']
                time_diff = abs((py_time - mt5_time).total_seconds())
                if time_diff <= 60 and py_sig.get('type') == mt5_sig.get('type'):
                    matches += 1
                    break
        
        match_rate = (matches / len(python_signals) * 100) if len(python_signals) > 0 else 0
        
        return {
            'python_signals': len(python_signals),
            'mt5_signals': len(mt5_signals),
            'matches': matches,
            'match_rate': match_rate
        }
    
    def compare_trades(self, python_trades: List[Dict], mt5_trades: List[Dict]) -> Dict:
        """
        Compara trades executados
        """
        if len(mt5_trades) == 0:
            return {
                'python_trades': len(python_trades),
                'mt5_trades': 0,
                'match_rate': 0,
                'message': 'Sem dados MT5 para comparação'
            }
        
        matches = 0
        profit_diff = []
        
        for py_trade in python_trades:
            py_time = py_trade['entry_time']
            for mt5_trade in mt5_trades:
                mt5_time = mt5_trade.get('entry_time')
                if mt5_time:
                    time_diff = abs((py_time - mt5_time).total_seconds())
                    if time_diff <= 60:  # Tolerância de 1 minuto
                        matches += 1
                        profit_diff.append(abs(py_trade['profit'] - mt5_trade.get('profit', 0)))
                        break
        
        avg_profit_diff = np.mean(profit_diff) if profit_diff else 0
        
        return {
            'python_trades': len(python_trades),
            'mt5_trades': len(mt5_trades),
            'matches': matches,
            'match_rate': (matches / len(python_trades) * 100) if len(python_trades) > 0 else 0,
            'avg_profit_diff': avg_profit_diff
        }
    
    def generate_comparison_report(self) -> str:
        """Gera relatório de comparação"""
        report = "\n" + "="*60 + "\n"
        report += "RELATÓRIO DE COMPARAÇÃO PYTHON vs MT5\n"
        report += "="*60 + "\n\n"
        
        if self.mt5_results:
            signal_comparison = self.compare_signals(
                self.python_results.get('logs', []),
                self.mt5_results.get('logs', [])
            )
            
            trade_comparison = self.compare_trades(
                self.python_results.get('trades', []),
                self.mt5_results.get('trades', [])
            )
            
            report += "SINAIS:\n"
            report += f"  Python: {signal_comparison['python_signals']}\n"
            report += f"  MT5: {signal_comparison['mt5_signals']}\n"
            report += f"  Taxa de Concordância: {signal_comparison['match_rate']:.2f}%\n\n"
            
            report += "TRADES:\n"
            report += f"  Python: {trade_comparison['python_trades']}\n"
            report += f"  MT5: {trade_comparison['mt5_trades']}\n"
            report += f"  Taxa de Concordância: {trade_comparison['match_rate']:.2f}%\n"
            report += f"  Diferença Média de Lucro: R$ {trade_comparison['avg_profit_diff']:.2f}\n"
        else:
            report += "Sem dados MT5 para comparação\n"
        
        report += "\n" + "="*60 + "\n"
        
        return report

