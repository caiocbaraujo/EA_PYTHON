import pandas as pd
import numpy as np
import os
import sys
import matplotlib.pyplot as plt

# Adicionar diretório pai ao path
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(current_dir))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from expert_advisor_python.config.parameters import EAParameters
from expert_advisor_python.simulation.backtest_engine import BacktestEngine

def analyze_hourly_performance():
    print("="*60)
    print("ANÁLISE DE EFICIÊNCIA HORÁRIA (CONFIGURAÇÃO CAMPEÃ)")
    print("="*60)
    
    # 1. Configurar Parâmetros Otimizados
    params = EAParameters()
    params.usar_tp_dinamico = True
    params.tp_dinamico_fator = 0.6  # Campeão
    params.usar_filtro_volatilidade = True
    params.filtro_volatilidade_mult = 2.0  # Campeão
    params.score_c_in = 25.0 # Campeão
    params.score_v_in = 25.0
    
    # 2. Executar Backtest
    base_path = parent_dir
    metalogs_path = os.path.join(base_path, "metalogs")
    tick_data_path = os.path.join(metalogs_path, "OHLC.csv")
        
    engine = BacktestEngine(tick_data_path, params, indicator_base_path=metalogs_path)
    res = engine.run()
    
    if not res['trades']:
        print("Nenhum trade realizado.")
        return

    # 3. Processar Resultados por Hora
    trades = res['trades']
    df_trades = pd.DataFrame(trades)
    df_trades['entry_time'] = pd.to_datetime(df_trades['entry_time'])
    df_trades['hour'] = df_trades['entry_time'].dt.hour
    
    hourly_stats = df_trades.groupby('hour').agg({
        'profit': ['count', 'sum', 'mean', lambda x: (x > 0).mean() * 100],
        'volume': 'mean'
    })
    
    # Renomear colunas
    hourly_stats.columns = ['Trades', 'Lucro_Total', 'Lucro_Medio', 'Win_Rate', 'Volume_Medio']
    hourly_stats = hourly_stats.sort_index()
    
    print("\n=== PERFORMANCE POR HORA ===")
    print(hourly_stats)
    
    # 4. Salvar CSV
    output_file = os.path.join(base_path, "analise_horaria_otimizada.csv")
    hourly_stats.to_csv(output_file)
    print(f"\nDados salvos em: {output_file}")
    
    # 5. Identificar Melhor Janela
    best_hour = hourly_stats['Lucro_Total'].idxmax()
    worst_hour = hourly_stats['Lucro_Total'].idxmin()
    
    print(f"\nMelhor Hora (Janela de Ouro): {best_hour}:00 - {best_hour}:59 (R$ {hourly_stats.loc[best_hour, 'Lucro_Total']:.2f})")
    print(f"Pior Hora (Evitar): {worst_hour}:00 - {worst_hour}:59 (R$ {hourly_stats.loc[worst_hour, 'Lucro_Total']:.2f})")

if __name__ == "__main__":
    analyze_hourly_performance()

