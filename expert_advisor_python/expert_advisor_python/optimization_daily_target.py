import pandas as pd
import os
import sys
import time
from datetime import datetime

# Adicionar diretório pai ao path
current_dir = os.path.dirname(os.path.abspath(__file__))
# Para sys.path: precisa ir dois níveis acima (raiz do projeto)
project_root = os.path.dirname(os.path.dirname(current_dir))
if project_root not in sys.path:
    sys.path.insert(0, project_root)
# Para base_path: precisa ir apenas um nível acima (EA_GLOBAL)
parent_dir = os.path.dirname(current_dir)

from expert_advisor_python.config.parameters import EAParameters
from expert_advisor_python.simulation.backtest_engine import BacktestEngine

def run_optimization_daily_target():
    print("="*60)
    print("OTIMIZAÇÃO DE META DIÁRIA (CENÁRIO C: 10:30-15:00)")
    print("="*60)
    
    # 1. Targets para Teste (em Reais)
    daily_targets = [300.0, 500.0, 750.0, 1000.0, 1500.0, 2000.0, 5000.0] # 5000 = Meta "infinita" para controle
    
    print(f"Metas a testar: {daily_targets}")
    print("-" * 60)
    
    # 2. Configuração Base (Cenário C Campeão)
    base_path = parent_dir
    metalogs_path = os.path.join(base_path, "metalogs")
    print(f"Diretório Base: {base_path}")
    
    tick_data_path = os.path.join(metalogs_path, "OHLC.csv")
    
    results = []
    start_time = time.time()
    
    for meta in daily_targets:
        print(f"\nTestando Meta Diária: R$ {meta:.2f}")
        
        params = EAParameters()
        # Cenário C
        params.inicio_op = "10:30" 
        params.limite_op = "14:55"
        params.usar_tp_dinamico = True
        params.tp_dinamico_fator = 0.7
        params.usar_filtro_volatilidade = True
        params.filtro_volatilidade_mult = 2.5
        params.score_c_in = 25.0
        params.score_v_in = 25.0
        
        # Variável de Otimização
        params.meta_diaria_real = meta
        
        try:
            engine = BacktestEngine(tick_data_path, params, indicator_base_path=metalogs_path)
            res = engine.run()
            
            # Análise por Dia
            trades = res.get('trades', [])
            if not trades:
                continue
                
            df_trades = pd.DataFrame(trades)
            df_trades['date'] = pd.to_datetime(df_trades['exit_time']).dt.date
            
            daily_pnl = df_trades.groupby('date')['profit'].sum()
            
            total_days = len(daily_pnl)
            winning_days = (daily_pnl > 0).sum()
            daily_win_rate = (winning_days / total_days * 100) if total_days > 0 else 0
            
            avg_daily_profit = daily_pnl.mean()
            max_daily_drawdown = daily_pnl.min()
            
            # Coletar Métricas
            metrics = {
                'Meta_Diaria': meta,
                'Total_Lucro': res['total_profit'],
                'Dias_Operados': total_days,
                'Dias_Positivos': winning_days,
                'Daily_Win_Rate': daily_win_rate,
                'Media_Lucro_Dia': avg_daily_profit,
                'Pior_Dia': max_daily_drawdown
            }
            
            results.append(metrics)
            print(f"   -> Resultado: Win Rate Diário {daily_win_rate:.1f}% ({winning_days}/{total_days} dias)")
            print(f"   -> Lucro Total: R$ {res['total_profit']:.2f}")
            
        except Exception as e:
            print(f"   -> ERRO: {e}")
    
    # 4. Salvar
    if not results: return
        
    df_results = pd.DataFrame(results)
    output_file = os.path.join(base_path, "resultados", "otimizacao_meta_diaria.csv")
    
    # Criar diretório se não existir
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    try:
        df_results.to_csv(output_file, index=False)
        if os.path.exists(output_file):
            file_size = os.path.getsize(output_file)
            print(f"\n✅ ARQUIVO SALVO COM SUCESSO!")
            print(f"   📁 Localização: {output_file}")
            print(f"   📊 Tamanho: {file_size} bytes")
            print(f"   📈 Registros: {len(df_results)} combinações")
        else:
            print(f"\n❌ ERRO: Arquivo não foi criado em {output_file}")
    except Exception as e:
        print(f"\n❌ ERRO ao salvar arquivo: {e}")
        print(f"   Tentativa de salvar em: {output_file}")
    
    # Melhor por Consistência
    best_consistency = df_results.loc[df_results['Daily_Win_Rate'].idxmax()]
    best_profit = df_results.loc[df_results['Total_Lucro'].idxmax()]
    
    print("\n=== MELHOR META (CONSISTÊNCIA) ===")
    print(best_consistency)
    
    print("\n=== MELHOR META (LUCRO TOTAL) ===")
    print(best_profit)
    
    # Tempo de execução
    elapsed_time = time.time() - start_time
    hours = int(elapsed_time // 3600)
    minutes = int((elapsed_time % 3600) // 60)
    seconds = elapsed_time % 60
    print("\n" + "="*60)
    print(f"⏱️  TEMPO DE EXECUÇÃO: {hours}h {minutes}m {seconds:.2f}s ({elapsed_time:.2f} segundos)")
    print("="*60)

if __name__ == "__main__":
    run_optimization_daily_target()

