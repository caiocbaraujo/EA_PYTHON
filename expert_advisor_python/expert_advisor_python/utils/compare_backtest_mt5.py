"""
Script para comparar resultados do backtest engine com ordens executadas no MetaTrader 5

Compara:
- Total de trades/posições
- Lucro total
- Métricas de performance
- Trade-a-trade matching
- Análise de discrepâncias
"""

import os
import sys
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from pathlib import Path

# Adicionar diretório pai ao path
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
if project_root not in sys.path:
    sys.path.insert(0, project_root)


class BacktestMT5Comparator:
    """Compara resultados do backtest com dados do MT5"""
    
    def __init__(self, mt5_posicoes_path: str, mt5_transacoes_path: str, 
                 backtest_trades_path: str, output_dir: str):
        """
        Args:
            mt5_posicoes_path: Caminho para EA_posicoes.csv do MT5
            mt5_transacoes_path: Caminho para EA_transacoes.csv do MT5
            backtest_trades_path: Caminho para all_trades_detailed.csv do backtest
            output_dir: Diretório para salvar relatórios
        """
        self.mt5_posicoes_path = mt5_posicoes_path
        self.mt5_transacoes_path = mt5_transacoes_path
        self.backtest_trades_path = backtest_trades_path
        self.output_dir = output_dir
        
        self.mt5_posicoes_df = None
        self.mt5_transacoes_df = None
        self.backtest_trades_df = None
        
        # Resultados das comparações
        self.matches = []
        self.unmatched_mt5 = []
        self.unmatched_backtest = []
        self.discrepancies = []
        self.specific_cases_analysis = None
        
    def load_and_normalize_data(self):
        """Carrega e normaliza dados do MT5 e backtest"""
        print("="*70)
        print("CARREGANDO E NORMALIZANDO DADOS")
        print("="*70)
        
        # 1. Carregar EA_posicoes.csv do MT5
        print("\n1. Carregando EA_posicoes.csv do MT5...")
        mt5_pos = pd.read_csv(self.mt5_posicoes_path, encoding='utf-8')
        
        # Pandas renomeia colunas duplicadas automaticamente (Horário.1, Preço.1)
        # Primeira ocorrência é entry, segunda é exit
        mt5_pos = mt5_pos.rename(columns={
            'Horário': 'entry_time',
            'Horário.1': 'exit_time',
            'Preço': 'entry_price',
            'Preço.1': 'exit_price'
        })
        
        # Converter datas
        mt5_pos['entry_time'] = pd.to_datetime(mt5_pos['entry_time'], format='%Y.%m.%d %H:%M:%S')
        mt5_pos['exit_time'] = pd.to_datetime(mt5_pos['exit_time'], format='%Y.%m.%d %H:%M:%S')
        
        # Normalizar tipo (buy/sell -> LONG/SHORT)
        mt5_pos['type'] = mt5_pos['Tipo'].apply(lambda x: 'LONG' if x == 'buy' else 'SHORT')
        
        # Renomear outras colunas
        mt5_pos = mt5_pos.rename(columns={
            'Volume': 'volume',
            'Lucro': 'profit',
            'Position': 'position_id'
        })
        
        # Selecionar colunas relevantes
        self.mt5_posicoes_df = mt5_pos[['entry_time', 'exit_time', 'entry_price', 
                                        'exit_price', 'type', 'volume', 'profit', 'position_id']].copy()
        
        print(f"   ✓ {len(self.mt5_posicoes_df)} posições carregadas do MT5")
        
        # 2. Carregar EA_transacoes.csv do MT5
        print("\n2. Carregando EA_transacoes.csv do MT5...")
        mt5_trans = pd.read_csv(self.mt5_transacoes_path, encoding='utf-8')
        
        # Filtrar linhas inválidas (como "Posições Abertas" no final do arquivo)
        # Apenas manter linhas onde Horário é uma data válida
        mt5_trans = mt5_trans[mt5_trans['Horário'].str.match(r'^\d{4}\.\d{2}\.\d{2}', na=False)].copy()
        
        # Converter data
        mt5_trans['Horário'] = pd.to_datetime(mt5_trans['Horário'], format='%Y.%m.%d %H:%M:%S', errors='coerce')
        mt5_trans = mt5_trans.dropna(subset=['Horário'])  # Remover linhas com data inválida
        mt5_trans = mt5_trans.rename(columns={'Horário': 'timestamp'})
        
        # Normalizar tipo
        mt5_trans['type'] = mt5_trans['Tipo'].apply(lambda x: 'buy' if x == 'buy' else 'sell')
        
        self.mt5_transacoes_df = mt5_trans.copy()
        print(f"   ✓ {len(self.mt5_transacoes_df)} transações carregadas do MT5")
        
        # 3. Carregar all_trades_detailed.csv do backtest
        print("\n3. Carregando all_trades_detailed.csv do backtest...")
        bt_trades = pd.read_csv(self.backtest_trades_path, encoding='utf-8')
        
        # Converter datas
        bt_trades['entry_time'] = pd.to_datetime(bt_trades['entry_time'])
        bt_trades['exit_time'] = pd.to_datetime(bt_trades['exit_time'])
        
        # Normalizar tipo (LONG/SHORT já está correto)
        
        self.backtest_trades_df = bt_trades.copy()
        print(f"   ✓ {len(self.backtest_trades_df)} trades carregados do backtest")
        
        print("\n" + "="*70)
        print("DADOS CARREGADOS COM SUCESSO")
        print("="*70)
        
    def compare_aggregated_metrics(self) -> Dict:
        """Compara métricas agregadas"""
        print("\n" + "="*70)
        print("COMPARAÇÃO DE MÉTRICAS AGREGADAS")
        print("="*70)
        
        mt5 = self.mt5_posicoes_df
        bt = self.backtest_trades_df
        
        # Métricas MT5
        mt5_total_trades = len(mt5)
        mt5_total_profit = mt5['profit'].sum()
        mt5_winning = len(mt5[mt5['profit'] > 0])
        mt5_losing = len(mt5[mt5['profit'] <= 0])
        mt5_win_rate = (mt5_winning / mt5_total_trades * 100) if mt5_total_trades > 0 else 0
        
        gross_profit_mt5 = mt5[mt5['profit'] > 0]['profit'].sum()
        gross_loss_mt5 = abs(mt5[mt5['profit'] <= 0]['profit'].sum())
        profit_factor_mt5 = gross_profit_mt5 / gross_loss_mt5 if gross_loss_mt5 > 0 else 99.9
        
        avg_profit_mt5 = mt5['profit'].mean()
        avg_win_mt5 = mt5[mt5['profit'] > 0]['profit'].mean() if mt5_winning > 0 else 0
        avg_loss_mt5 = mt5[mt5['profit'] <= 0]['profit'].mean() if mt5_losing > 0 else 0
        
        # Métricas Backtest
        bt_total_trades = len(bt)
        bt_total_profit = bt['profit'].sum()
        bt_winning = len(bt[bt['profit'] > 0])
        bt_losing = len(bt[bt['profit'] <= 0])
        bt_win_rate = (bt_winning / bt_total_trades * 100) if bt_total_trades > 0 else 0
        
        gross_profit_bt = bt[bt['profit'] > 0]['profit'].sum()
        gross_loss_bt = abs(bt[bt['profit'] <= 0]['profit'].sum())
        profit_factor_bt = gross_profit_bt / gross_loss_bt if gross_loss_bt > 0 else 99.9
        
        avg_profit_bt = bt['profit'].mean()
        avg_win_bt = bt[bt['profit'] > 0]['profit'].mean() if bt_winning > 0 else 0
        avg_loss_bt = bt[bt['profit'] <= 0]['profit'].mean() if bt_losing > 0 else 0
        
        # Calcular diferenças
        diff_trades = bt_total_trades - mt5_total_trades
        diff_profit = bt_total_profit - mt5_total_profit
        diff_profit_pct = (diff_profit / abs(mt5_total_profit) * 100) if mt5_total_profit != 0 else 0
        
        metrics = {
            'mt5': {
                'total_trades': mt5_total_trades,
                'total_profit': mt5_total_profit,
                'win_rate': mt5_win_rate,
                'profit_factor': profit_factor_mt5,
                'gross_profit': gross_profit_mt5,
                'gross_loss': gross_loss_mt5,
                'avg_profit': avg_profit_mt5,
                'avg_win': avg_win_mt5,
                'avg_loss': avg_loss_mt5,
                'winning_trades': mt5_winning,
                'losing_trades': mt5_losing
            },
            'backtest': {
                'total_trades': bt_total_trades,
                'total_profit': bt_total_profit,
                'win_rate': bt_win_rate,
                'profit_factor': profit_factor_bt,
                'gross_profit': gross_profit_bt,
                'gross_loss': gross_loss_bt,
                'avg_profit': avg_profit_bt,
                'avg_win': avg_win_bt,
                'avg_loss': avg_loss_bt,
                'winning_trades': bt_winning,
                'losing_trades': bt_losing
            },
            'differences': {
                'trades': diff_trades,
                'profit': diff_profit,
                'profit_pct': diff_profit_pct,
                'win_rate': bt_win_rate - mt5_win_rate,
                'profit_factor': profit_factor_bt - profit_factor_mt5
            }
        }
        
        # Imprimir resultados
        print(f"\nTotal de Trades:")
        print(f"  MT5:       {mt5_total_trades}")
        print(f"  Backtest:  {bt_total_trades}")
        print(f"  Diferença: {diff_trades}")
        
        print(f"\nLucro Total:")
        print(f"  MT5:       R$ {mt5_total_profit:.2f}")
        print(f"  Backtest:  R$ {bt_total_profit:.2f}")
        print(f"  Diferença: R$ {diff_profit:.2f} ({diff_profit_pct:.2f}%)")
        
        print(f"\nWin Rate:")
        print(f"  MT5:       {mt5_win_rate:.2f}%")
        print(f"  Backtest:  {bt_win_rate:.2f}%")
        print(f"  Diferença: {bt_win_rate - mt5_win_rate:.2f}%")
        
        print(f"\nProfit Factor:")
        print(f"  MT5:       {profit_factor_mt5:.2f}")
        print(f"  Backtest:  {profit_factor_bt:.2f}")
        print(f"  Diferença: {profit_factor_bt - profit_factor_mt5:.2f}")
        
        return metrics
    
    def compare_by_day(self) -> pd.DataFrame:
        """Compara performance por dia"""
        print("\n" + "="*70)
        print("COMPARAÇÃO POR DIA")
        print("="*70)
        
        mt5 = self.mt5_posicoes_df.copy()
        bt = self.backtest_trades_df.copy()
        
        # Agrupar por dia
        mt5['date'] = mt5['entry_time'].dt.date
        bt['date'] = bt['entry_time'].dt.date
        
        mt5_daily = mt5.groupby('date').agg({
            'profit': ['sum', 'count'],
            'entry_time': 'first'
        }).reset_index()
        mt5_daily.columns = ['date', 'daily_profit', 'daily_trades', 'first_trade']
        
        bt_daily = bt.groupby('date').agg({
            'profit': ['sum', 'count'],
            'entry_time': 'first'
        }).reset_index()
        bt_daily.columns = ['date', 'daily_profit', 'daily_trades', 'first_trade']
        
        # Merge
        comparison = pd.merge(
            mt5_daily, bt_daily, 
            on='date', 
            suffixes=('_mt5', '_bt'),
            how='outer'
        ).fillna(0)
        
        comparison['profit_diff'] = comparison['daily_profit_bt'] - comparison['daily_profit_mt5']
        comparison['trades_diff'] = comparison['daily_trades_bt'] - comparison['daily_trades_mt5']
        
        print("\nComparação Diária:")
        print(comparison.to_string(index=False))
        
        return comparison
    
    def match_trades(self, time_tolerance_minutes: int = 5, 
                     price_tolerance: float = 10.0) -> List[Dict]:
        """
        Faz matching entre trades do backtest e posições do MT5
        
        Args:
            time_tolerance_minutes: Tolerância para diferença de tempo (minutos)
            price_tolerance: Tolerância para diferença de preço (pontos)
        """
        print("\n" + "="*70)
        print("MATCHING TRADE-A-TRADE")
        print("="*70)
        
        matches = []
        matched_mt5_indices = set()
        matched_bt_indices = set()
        
        bt_trades = self.backtest_trades_df.copy()
        mt5_pos = self.mt5_posicoes_df.copy()
        
        # Para cada trade do backtest, tentar encontrar match no MT5
        for bt_idx, bt_trade in bt_trades.iterrows():
            best_match = None
            best_score = float('inf')
            
            for mt5_idx, mt5_position in mt5_pos.iterrows():
                if mt5_idx in matched_mt5_indices:
                    continue
                
                # Critérios de matching
                # 1. Tipo deve ser igual
                if bt_trade['type'] != mt5_position['type']:
                    continue
                
                # 2. Proximidade temporal (entry time)
                time_diff = abs((bt_trade['entry_time'] - mt5_position['entry_time']).total_seconds() / 60)
                if time_diff > time_tolerance_minutes:
                    continue
                
                # 3. Proximidade de preço de entrada
                price_diff = abs(bt_trade['entry_price'] - mt5_position['entry_price'])
                if price_diff > price_tolerance:
                    continue
                
                # 4. Volume similar (deve ser exato ou muito próximo)
                volume_diff = abs(bt_trade['volume'] - mt5_position['volume'])
                if volume_diff > 0.1:  # Permitir pequena diferença de arredondamento
                    continue
                
                # Calcular score de similaridade (menor é melhor)
                score = time_diff + price_diff * 0.1 + volume_diff * 10
                
                if score < best_score:
                    best_score = score
                    best_match = (mt5_idx, mt5_position)
            
            if best_match:
                mt5_idx, mt5_position = best_match
                matched_mt5_indices.add(mt5_idx)
                matched_bt_indices.add(bt_idx)
                
                # Calcular diferenças
                entry_time_diff = (bt_trade['entry_time'] - mt5_position['entry_time']).total_seconds() / 60
                exit_time_diff = (bt_trade['exit_time'] - mt5_position['exit_time']).total_seconds() / 60
                entry_price_diff = bt_trade['entry_price'] - mt5_position['entry_price']
                exit_price_diff = bt_trade['exit_price'] - mt5_position['exit_price']
                volume_diff = bt_trade['volume'] - mt5_position['volume']
                profit_diff = bt_trade['profit'] - mt5_position['profit']
                profit_diff_pct = (profit_diff / abs(mt5_position['profit']) * 100) if mt5_position['profit'] != 0 else 0
                
                match = {
                    'bt_index': bt_idx,
                    'mt5_index': mt5_idx,
                    'bt_entry_time': bt_trade['entry_time'],
                    'mt5_entry_time': mt5_position['entry_time'],
                    'entry_time_diff_minutes': entry_time_diff,
                    'bt_exit_time': bt_trade['exit_time'],
                    'mt5_exit_time': mt5_position['exit_time'],
                    'exit_time_diff_minutes': exit_time_diff,
                    'bt_entry_price': bt_trade['entry_price'],
                    'mt5_entry_price': mt5_position['entry_price'],
                    'entry_price_diff': entry_price_diff,
                    'bt_exit_price': bt_trade['exit_price'],
                    'mt5_exit_price': mt5_position['exit_price'],
                    'exit_price_diff': exit_price_diff,
                    'bt_volume': bt_trade['volume'],
                    'mt5_volume': mt5_position['volume'],
                    'volume_diff': volume_diff,
                    'bt_profit': bt_trade['profit'],
                    'mt5_profit': mt5_position['profit'],
                    'profit_diff': profit_diff,
                    'profit_diff_pct': profit_diff_pct,
                    'type': bt_trade['type'],
                    'match_score': best_score
                }
                
                matches.append(match)
        
        # Identificar não-matched
        self.unmatched_backtest = bt_trades.loc[~bt_trades.index.isin(matched_bt_indices)].copy()
        self.unmatched_mt5 = mt5_pos.loc[~mt5_pos.index.isin(matched_mt5_indices)].copy()
        
        self.matches = matches
        
        print(f"\nMatches encontrados: {len(matches)}")
        print(f"Trades do backtest sem match: {len(self.unmatched_backtest)}")
        print(f"Posições do MT5 sem match: {len(self.unmatched_mt5)}")
        
        if len(matches) > 0:
            matches_df = pd.DataFrame(matches)
            print(f"\nEstatísticas de Diferenças (após matching):")
            print(f"  Entry time diff (min): média={matches_df['entry_time_diff_minutes'].abs().mean():.2f}, max={matches_df['entry_time_diff_minutes'].abs().max():.2f}")
            print(f"  Exit time diff (min): média={matches_df['exit_time_diff_minutes'].abs().mean():.2f}, max={matches_df['exit_time_diff_minutes'].abs().max():.2f}")
            print(f"  Entry price diff: média={matches_df['entry_price_diff'].abs().mean():.2f}, max={matches_df['entry_price_diff'].abs().max():.2f}")
            print(f"  Exit price diff: média={matches_df['exit_price_diff'].abs().mean():.2f}, max={matches_df['exit_price_diff'].abs().max():.2f}")
            print(f"  Profit diff (R$): média={matches_df['profit_diff'].abs().mean():.2f}, max={matches_df['profit_diff'].abs().max():.2f}")
            print(f"  Profit diff (%): média={matches_df['profit_diff_pct'].abs().mean():.2f}%, max={matches_df['profit_diff_pct'].abs().max():.2f}%")
        
        return matches
    
    def analyze_transactions(self):
        """Analisa transações individuais do MT5"""
        print("\n" + "="*70)
        print("ANÁLISE DE TRANSAÇÕES INDIVIDUAIS (MT5)")
        print("="*70)
        
        trans = self.mt5_transacoes_df.copy()
        
        # Separar entradas e saídas
        entries = trans[trans['Direção'] == 'in'].copy()
        exits = trans[trans['Direção'] == 'out'].copy()
        
        print(f"\nTotal de transações: {len(trans)}")
        print(f"  Entradas: {len(entries)}")
        print(f"  Saídas: {len(exits)}")
        
        # Agrupar por tipo
        entries_by_type = entries.groupby('type').size()
        exits_by_type = exits.groupby('type').size()
        
        print(f"\nEntradas por tipo:")
        for tipo, count in entries_by_type.items():
            print(f"  {tipo}: {count}")
        
        print(f"\nSaídas por tipo:")
        for tipo, count in exits_by_type.items():
            print(f"  {tipo}: {count}")
        
        return {
            'total': len(trans),
            'entries': len(entries),
            'exits': len(exits),
            'entries_by_type': entries_by_type.to_dict(),
            'exits_by_type': exits_by_type.to_dict()
        }
    
    def analyze_specific_cases(self) -> Dict:
        """Analisa casos específicos: maiores discrepâncias, grid orders, SL/TP"""
        print("\n" + "="*70)
        print("ANÁLISE DE CASOS ESPECÍFICOS")
        print("="*70)
        
        results = {}
        
        # 1. Maiores discrepâncias de P/L
        if len(self.matches) > 0:
            matches_df = pd.DataFrame(self.matches)
            matches_df['profit_diff_abs'] = matches_df['profit_diff'].abs()
            top_discrepancies = matches_df.nlargest(5, 'profit_diff_abs')
            
            print("\n1. Top 5 Maiores Discrepâncias de P/L:")
            for idx, row in top_discrepancies.iterrows():
                print(f"\n   Match {idx}:")
                print(f"     Backtest: Entry={row['bt_entry_time']}, Exit={row['bt_exit_time']}, Profit=R${row['bt_profit']:.2f}")
                print(f"     MT5:      Entry={row['mt5_entry_time']}, Exit={row['mt5_exit_time']}, Profit=R${row['mt5_profit']:.2f}")
                print(f"     Diferença: R${row['profit_diff']:.2f} ({row['profit_diff_pct']:.2f}%)")
            
            results['top_profit_discrepancies'] = top_discrepancies.to_dict('records')
        
        # 2. Análise de grid orders (posições com volume > 1 no MT5)
        mt5_multi_volume = self.mt5_posicoes_df[self.mt5_posicoes_df['volume'] > 1].copy()
        
        print(f"\n2. Análise de Grid Orders (Volume > 1):")
        print(f"   Posições MT5 com volume > 1: {len(mt5_multi_volume)}")
        if len(mt5_multi_volume) > 0:
            print(f"   Volumes: {sorted(mt5_multi_volume['volume'].unique())}")
            print(f"   Exemplos:")
            for idx, pos in mt5_multi_volume.head(5).iterrows():
                print(f"     Position {pos['position_id']}: Volume={pos['volume']}, Entry={pos['entry_time']}, Profit=R${pos['profit']:.2f}")
        
        results['grid_orders_analysis'] = {
            'count': len(mt5_multi_volume),
            'volumes': sorted([int(v) for v in mt5_multi_volume['volume'].unique()]) if len(mt5_multi_volume) > 0 else [],
            'examples': mt5_multi_volume.head(10).to_dict('records') if len(mt5_multi_volume) > 0 else []
        }
        
        # 3. Análise de Stop Loss / Take Profit
        # Verificar transações do MT5 para identificar execuções de SL/TP
        if self.mt5_transacoes_df is not None:
            # Procurar comentários que indicam TP/SL
            tp_executions = self.mt5_transacoes_df[
                self.mt5_transacoes_df['Comentário'].str.contains('tp|TP', case=False, na=False)
            ]
            sl_executions = self.mt5_transacoes_df[
                self.mt5_transacoes_df['Comentário'].str.contains('sl|SL|stop', case=False, na=False)
            ]
            
            print(f"\n3. Análise de Stop Loss / Take Profit:")
            print(f"   Execuções de TP no MT5: {len(tp_executions)}")
            print(f"   Execuções de SL no MT5: {len(sl_executions)}")
            
            results['sl_tp_analysis'] = {
                'tp_count': len(tp_executions),
                'sl_count': len(sl_executions),
                'tp_examples': tp_executions.head(10).to_dict('records') if len(tp_executions) > 0 else [],
                'sl_examples': sl_executions.head(10).to_dict('records') if len(sl_executions) > 0 else []
            }
        
        # 4. Análise de agrupamento (múltiplas posições MT5 vs uma posição backtest)
        print(f"\n4. Análise de Agrupamento:")
        print(f"   Backtest agrupa posições? {len(self.backtest_trades_df) < len(self.mt5_posicoes_df)}")
        print(f"   Razão posições MT5 / trades backtest: {len(self.mt5_posicoes_df) / len(self.backtest_trades_df):.2f}x")
        
        # Tentar identificar agrupamentos: posições MT5 próximas temporalmente que podem estar agrupadas
        mt5_sorted = self.mt5_posicoes_df.sort_values('entry_time').copy()
        mt5_sorted['time_diff'] = mt5_sorted['entry_time'].diff()
        
        # Posições que começam em menos de 5 minutos uma da outra podem estar agrupadas
        clustered = mt5_sorted[mt5_sorted['time_diff'] < pd.Timedelta(minutes=5)]
        print(f"   Posições MT5 com entrada < 5min de diferença: {len(clustered)}")
        
        results['grouping_analysis'] = {
            'backtest_groups': len(self.backtest_trades_df),
            'mt5_positions': len(self.mt5_posicoes_df),
            'grouping_ratio': len(self.mt5_posicoes_df) / len(self.backtest_trades_df),
            'clustered_positions': len(clustered)
        }
        
        self.specific_cases_analysis = results
        return results
    
    def identify_discrepancies(self) -> List[Dict]:
        """Identifica e classifica discrepâncias"""
        print("\n" + "="*70)
        print("IDENTIFICAÇÃO DE DISCREPÂNCIAS")
        print("="*70)
        
        discrepancies = []
        
        # 1. Trades faltantes (MT5 sem match)
        for idx, mt5_pos in self.unmatched_mt5.iterrows():
            discrepancies.append({
                'type': 'TRADE_FALTANTE',
                'description': f'Posição MT5 sem correspondente no backtest',
                'mt5_index': idx,
                'mt5_entry_time': mt5_pos['entry_time'],
                'mt5_profit': mt5_pos['profit'],
                'mt5_volume': mt5_pos['volume'],
                'severity': 'HIGH'
            })
        
        # 2. Trades extras (backtest sem match)
        for idx, bt_trade in self.unmatched_backtest.iterrows():
            discrepancies.append({
                'type': 'TRADE_EXTRA',
                'description': f'Trade do backtest sem correspondente no MT5',
                'bt_index': idx,
                'bt_entry_time': bt_trade['entry_time'],
                'bt_profit': bt_trade['profit'],
                'bt_volume': bt_trade['volume'],
                'severity': 'HIGH'
            })
        
        # 3. Diferenças nos matches
        for match in self.matches:
            # Timing
            if abs(match['entry_time_diff_minutes']) > 2:
                discrepancies.append({
                    'type': 'TIMING_DIFF',
                    'description': f'Diferença de timing na entrada: {match["entry_time_diff_minutes"]:.1f} min',
                    'bt_index': match['bt_index'],
                    'mt5_index': match['mt5_index'],
                    'value': match['entry_time_diff_minutes'],
                    'severity': 'MEDIUM'
                })
            
            if abs(match['exit_time_diff_minutes']) > 2:
                discrepancies.append({
                    'type': 'TIMING_DIFF',
                    'description': f'Diferença de timing na saída: {match["exit_time_diff_minutes"]:.1f} min',
                    'bt_index': match['bt_index'],
                    'mt5_index': match['mt5_index'],
                    'value': match['exit_time_diff_minutes'],
                    'severity': 'MEDIUM'
                })
            
            # Preço
            if abs(match['entry_price_diff']) > 5:
                discrepancies.append({
                    'type': 'PRICE_DIFF',
                    'description': f'Diferença de preço de entrada: {match["entry_price_diff"]:.2f} pontos',
                    'bt_index': match['bt_index'],
                    'mt5_index': match['mt5_index'],
                    'value': match['entry_price_diff'],
                    'severity': 'MEDIUM'
                })
            
            if abs(match['exit_price_diff']) > 5:
                discrepancies.append({
                    'type': 'PRICE_DIFF',
                    'description': f'Diferença de preço de saída: {match["exit_price_diff"]:.2f} pontos',
                    'bt_index': match['bt_index'],
                    'mt5_index': match['mt5_index'],
                    'value': match['exit_price_diff'],
                    'severity': 'MEDIUM'
                })
            
            # Volume
            if abs(match['volume_diff']) > 0.1:
                discrepancies.append({
                    'type': 'VOLUME_DIFF',
                    'description': f'Diferença de volume: {match["volume_diff"]:.2f}',
                    'bt_index': match['bt_index'],
                    'mt5_index': match['mt5_index'],
                    'value': match['volume_diff'],
                    'severity': 'HIGH'
                })
            
            # P/L
            if abs(match['profit_diff_pct']) > 1:
                discrepancies.append({
                    'type': 'PROFIT_DIFF',
                    'description': f'Diferença de P/L: {match["profit_diff"]:.2f} R$ ({match["profit_diff_pct"]:.2f}%)',
                    'bt_index': match['bt_index'],
                    'mt5_index': match['mt5_index'],
                    'value': match['profit_diff'],
                    'value_pct': match['profit_diff_pct'],
                    'severity': 'HIGH'
                })
        
        self.discrepancies = discrepancies
        
        # Agrupar por tipo
        discrepancy_counts = {}
        for disc in discrepancies:
            disc_type = disc['type']
            discrepancy_counts[disc_type] = discrepancy_counts.get(disc_type, 0) + 1
        
        print(f"\nTotal de discrepâncias identificadas: {len(discrepancies)}")
        print("\nDiscrepâncias por tipo:")
        for disc_type, count in discrepancy_counts.items():
            print(f"  {disc_type}: {count}")
        
        return discrepancies
    
    def generate_report(self):
        """Gera relatório completo de comparação"""
        print("\n" + "="*70)
        print("GERANDO RELATÓRIO")
        print("="*70)
        
        os.makedirs(self.output_dir, exist_ok=True)
        
        # 1. Relatório texto
        report_path = os.path.join(self.output_dir, 'comparison_report.txt')
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write("="*70 + "\n")
            f.write("RELATÓRIO DE COMPARAÇÃO: BACKTEST ENGINE vs METATRADER 5\n")
            f.write("="*70 + "\n\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            # Métricas agregadas
            metrics = self.compare_aggregated_metrics()
            f.write("\n" + "="*70 + "\n")
            f.write("MÉTRICAS AGREGADAS\n")
            f.write("="*70 + "\n\n")
            
            f.write("Total de Trades:\n")
            f.write(f"  MT5:       {metrics['mt5']['total_trades']}\n")
            f.write(f"  Backtest:  {metrics['backtest']['total_trades']}\n")
            f.write(f"  Diferença: {metrics['differences']['trades']}\n\n")
            
            f.write("Lucro Total:\n")
            f.write(f"  MT5:       R$ {metrics['mt5']['total_profit']:.2f}\n")
            f.write(f"  Backtest:  R$ {metrics['backtest']['total_profit']:.2f}\n")
            f.write(f"  Diferença: R$ {metrics['differences']['profit']:.2f} ({metrics['differences']['profit_pct']:.2f}%)\n\n")
            
            f.write("Win Rate:\n")
            f.write(f"  MT5:       {metrics['mt5']['win_rate']:.2f}%\n")
            f.write(f"  Backtest:  {metrics['backtest']['win_rate']:.2f}%\n")
            f.write(f"  Diferença: {metrics['differences']['win_rate']:.2f}%\n\n")
            
            # Matching
            f.write("\n" + "="*70 + "\n")
            f.write("MATCHING TRADE-A-TRADE\n")
            f.write("="*70 + "\n\n")
            f.write(f"Matches encontrados: {len(self.matches)}\n")
            f.write(f"Trades do backtest sem match: {len(self.unmatched_backtest)}\n")
            f.write(f"Posições do MT5 sem match: {len(self.unmatched_mt5)}\n\n")
            
            # Discrepâncias
            f.write("\n" + "="*70 + "\n")
            f.write("DISCREPÂNCIAS IDENTIFICADAS\n")
            f.write("="*70 + "\n\n")
            f.write(f"Total de discrepâncias: {len(self.discrepancies)}\n\n")
            
            # Agrupar por tipo
            discrepancy_counts = {}
            for disc in self.discrepancies:
                disc_type = disc['type']
                discrepancy_counts[disc_type] = discrepancy_counts.get(disc_type, 0) + 1
            
            f.write("Discrepâncias por tipo:\n")
            for disc_type, count in discrepancy_counts.items():
                f.write(f"  {disc_type}: {count}\n")
            
            # Análise de casos específicos
            if self.specific_cases_analysis:
                f.write("\n" + "="*70 + "\n")
                f.write("ANÁLISE DE CASOS ESPECÍFICOS\n")
                f.write("="*70 + "\n\n")
                
                if 'grouping_analysis' in self.specific_cases_analysis:
                    ga = self.specific_cases_analysis['grouping_analysis']
                    f.write("Análise de Agrupamento:\n")
                    f.write(f"  Trades do backtest: {ga['backtest_groups']}\n")
                    f.write(f"  Posições do MT5: {ga['mt5_positions']}\n")
                    f.write(f"  Razão de agrupamento: {ga['grouping_ratio']:.2f}x\n")
                    f.write(f"  Posições clusterizadas (< 5min): {ga['clustered_positions']}\n\n")
                
                if 'grid_orders_analysis' in self.specific_cases_analysis:
                    goa = self.specific_cases_analysis['grid_orders_analysis']
                    f.write("Análise de Grid Orders:\n")
                    f.write(f"  Posições MT5 com volume > 1: {goa['count']}\n")
                    if goa['volumes']:
                        f.write(f"  Volumes únicos: {goa['volumes']}\n\n")
                
                if 'sl_tp_analysis' in self.specific_cases_analysis:
                    sta = self.specific_cases_analysis['sl_tp_analysis']
                    f.write("Análise de Stop Loss / Take Profit:\n")
                    f.write(f"  Execuções de TP no MT5: {sta['tp_count']}\n")
                    f.write(f"  Execuções de SL no MT5: {sta['sl_count']}\n\n")
        
        print(f"✓ Relatório texto salvo: {report_path}")
        
        # 2. CSV de matches
        if len(self.matches) > 0:
            matches_df = pd.DataFrame(self.matches)
            matches_path = os.path.join(self.output_dir, 'trade_matching.csv')
            matches_df.to_csv(matches_path, index=False)
            print(f"✓ Trade matching CSV salvo: {matches_path}")
        
        # 3. CSV de discrepâncias
        if len(self.discrepancies) > 0:
            discrepancies_df = pd.DataFrame(self.discrepancies)
            discrepancies_path = os.path.join(self.output_dir, 'discrepancies.csv')
            discrepancies_df.to_csv(discrepancies_path, index=False)
            print(f"✓ Discrepancies CSV salvo: {discrepancies_path}")
        
        # 4. CSV de trades não-matched
        if len(self.unmatched_backtest) > 0:
            unmatched_bt_path = os.path.join(self.output_dir, 'unmatched_backtest.csv')
            self.unmatched_backtest.to_csv(unmatched_bt_path, index=False)
            print(f"✓ Unmatched backtest trades CSV salvo: {unmatched_bt_path}")
        
        if len(self.unmatched_mt5) > 0:
            unmatched_mt5_path = os.path.join(self.output_dir, 'unmatched_mt5.csv')
            self.unmatched_mt5.to_csv(unmatched_mt5_path, index=False)
            print(f"✓ Unmatched MT5 positions CSV salvo: {unmatched_mt5_path}")
        
        print("\n" + "="*70)
        print("RELATÓRIOS GERADOS COM SUCESSO")
        print("="*70)


def main():
    """Função principal"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Compara resultados do backtest engine com dados do MetaTrader 5'
    )
    parser.add_argument('--mt5-posicoes', type=str, required=True,
                       help='Caminho para EA_posicoes.csv do MT5')
    parser.add_argument('--mt5-transacoes', type=str, required=True,
                       help='Caminho para EA_transacoes.csv do MT5')
    parser.add_argument('--backtest-trades', type=str, required=True,
                       help='Caminho para all_trades_detailed.csv do backtest')
    parser.add_argument('--output', type=str, default='resultados/comparison',
                       help='Diretório de saída para relatórios')
    
    args = parser.parse_args()
    
    # Criar comparador
    comparator = BacktestMT5Comparator(
        mt5_posicoes_path=args.mt5_posicoes,
        mt5_transacoes_path=args.mt5_transacoes,
        backtest_trades_path=args.backtest_trades,
        output_dir=args.output
    )
    
    # Executar comparação
    comparator.load_and_normalize_data()
    comparator.compare_aggregated_metrics()
    comparator.compare_by_day()
    comparator.match_trades()
    comparator.analyze_transactions()
    comparator.identify_discrepancies()
    comparator.analyze_specific_cases()
    comparator.generate_report()
    
    print("\n" + "="*70)
    print("COMPARAÇÃO CONCLUÍDA")
    print("="*70)


if __name__ == "__main__":
    main()

