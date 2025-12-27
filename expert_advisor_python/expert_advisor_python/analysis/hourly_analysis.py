import pandas as pd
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

def run_hourly_analysis():
    print("="*60)
    print("ANÁLISE DE PERFORMANCE POR HORÁRIO (CONFIGURAÇÃO OTIMIZADA)")
    print("="*60)
    
    # 1. Configurar Parâmetros Otimizados
    params = EAParameters()
    params.usar_tp_dinamico = True
    params.tp_dinamico_fator = 0.6
    params.usar_filtro_volatilidade = True
    params.filtro_volatilidade_mult = 2.0
    params.score_c_in = 25.0
    params.score_v_in = 25.0
    
    # 2. Executar Backtest
    base_path = parent_dir
    metalogs_path = os.path.join(base_path, "metalogs")
    tick_data_path = os.path.join(metalogs_path, "OHLC.csv")
        
    engine = BacktestEngine(tick_data_path, params, indicator_base_path=metalogs_path)
    results = engine.run()
    
    # 3. Processar Resultados
    trades = results.get('trades', [])
    if not trades:
        print("Nenhum trade realizado.")
        return
        
    df_trades = pd.DataFrame(trades)
    
    # Converter timestamps
    df_trades['entry_time'] = pd.to_datetime(df_trades['entry_time'])
    df_trades['hour'] = df_trades['entry_time'].dt.hour
    
    # Agrupar por hora
    hourly_stats = df_trades.groupby('hour').agg({
        'profit': ['count', 'sum', 'mean', lambda x: (x > 0).mean() * 100]
    })
    
    hourly_stats.columns = ['Trades', 'Total_Profit', 'Avg_Profit', 'Win_Rate']
    hourly_stats['Total_Profit'] = hourly_stats['Total_Profit'].round(2)
    hourly_stats['Avg_Profit'] = hourly_stats['Avg_Profit'].round(2)
    hourly_stats['Win_Rate'] = hourly_stats['Win_Rate'].round(1)
    
    print("\n=== PERFORMANCE POR HORÁRIO ===")
    print(hourly_stats)
    
    # Identificar Melhor e Pior Horário
    best_hour = hourly_stats['Total_Profit'].idxmax()
    worst_hour = hourly_stats['Total_Profit'].idxmin()
    
    print(f"\nMelhor Horário: {best_hour}:00 (Lucro: R$ {hourly_stats.loc[best_hour, 'Total_Profit']})")
    print(f"Pior Horário: {worst_hour}:00 (Lucro: R$ {hourly_stats.loc[worst_hour, 'Total_Profit']})")
    
    # Salvar CSV
    output_file = os.path.join(base_path, "analise_horaria_otimizada.csv")
    hourly_stats.to_csv(output_file)
    print(f"\nResultados detalhados salvos em: {output_file}")

if __name__ == "__main__":
    run_hourly_analysis()

