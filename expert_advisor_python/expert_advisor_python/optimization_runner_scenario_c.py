import itertools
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

def run_optimization_scenario_c():
    print("="*60)
    print("OTIMIZAÇÃO CENÁRIO C (10:30 - 15:00) - Parâmetros MT5")
    print("="*60)
    
    # 1. Ranges de Otimização (Alinhados com expert_adviser_params.md)
    mult_tps = [0.6, 0.8, 1.0, 1.2, 1.5]          # mult_tp (Padrão 1.0)
    lucros_min = [5.0, 10.0, 15.0, 20.0]     # lucro_min (Padrão 10.0)
    scores_in = [25.0, 30.0, 35.0]           # score_c_in/score_v_in (Padrão 35.0)
    scores_out = [10.0, 12.0, 15.0, 18.0]    # score_c_out/score_v_out (Padrão 15.0)
    grid_multipliers = ['X10_GRID', 'X12_GRID', 'X15_GRID', 'X20_GRID'] # gm
    
    combinations = list(itertools.product(mult_tps, lucros_min, scores_in, scores_out, grid_multipliers))
    total_combs = len(combinations)
    
    print(f"Combinações: {total_combs}")
    print("-" * 60)
    
    # 2. Configuração
    base_path = parent_dir
    metalogs_path = os.path.join(base_path, "metalogs")
    tick_data_path = os.path.join(metalogs_path, "OHLC.csv")
    
    results = []
    
    start_time = time.time()
    
    for i, (mult_tp_val, lucro_min_val, score_in, score_out, gm) in enumerate(combinations):
        print(f"\n[{i+1}/{total_combs}] Cenário C: TP={mult_tp_val}, LucroMin={lucro_min_val}, ScoreIn={score_in}, ScoreOut={score_out}, GM={gm}")
        
        params = EAParameters()
        # CONFIGURAÇÃO DE HORÁRIO CENÁRIO C
        params.inicio_op = "10:30" 
        params.limite_op = "14:55" # Cortar antes das 15h
        
        # Parâmetros MT5
        params.mult_tp = mult_tp_val
        params.lucro_min = lucro_min_val
        params.score_c_in = score_in
        params.score_v_in = score_in
        params.score_c_out = score_out
        params.score_v_out = score_out
        params.gm = gm
        
        # Desabilitar parâmetros extras do Python para fidelidade ao MT5
        params.usar_tp_dinamico = False
        params.usar_filtro_volatilidade = False
        
        try:
            engine = BacktestEngine(tick_data_path, params, indicator_base_path=metalogs_path)
            res = engine.run()
            
            # Coletar Métricas
            metrics = {
                'Mult_TP': mult_tp_val,
                'Lucro_Min': lucro_min_val,
                'Score_In': score_in,
                'Score_Out': score_out,
                'Grid_Mult': gm,
                'Lucro_Liquido': res['total_profit'],
                'Trades': res['total_trades'],
                'Win_Rate': res['win_rate'],
                'Avg_Profit': res['avg_profit']
            }
            
            # Profit Factor
            gross_profit = sum(t['profit'] for t in res['trades'] if t['profit'] > 0)
            gross_loss = abs(sum(t['profit'] for t in res['trades'] if t['profit'] < 0))
            metrics['Profit_Factor'] = gross_profit / gross_loss if gross_loss > 0 else 99.9
            
            results.append(metrics)
            print(f"   -> Resultado: Lucro R$ {metrics['Lucro_Liquido']:.2f}, PF {metrics['Profit_Factor']:.2f}")
            
        except Exception as e:
            print(f"   -> ERRO: {e}")
    
    # 4. Salvar
    if not results: 
        print("\n⚠️  NENHUM RESULTADO PARA SALVAR!")
        return
        
    df_results = pd.DataFrame(results)
    output_file = os.path.join(base_path, "resultados", "otimizacao_cenario_c_resultados.csv")
    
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
    
    # Melhores
    best_profit = df_results.loc[df_results['Lucro_Liquido'].idxmax()]
    best_pf = df_results.loc[df_results['Profit_Factor'].idxmax()]
    
    print("\n=== MELHOR RESULTADO (CENÁRIO C) - LUCRO ===")
    print(best_profit)
    
    print("\n=== MELHOR RESULTADO (CENÁRIO C) - EFICIÊNCIA (PF) ===")
    print(best_pf)
    
    # Tempo de execução
    elapsed_time = time.time() - start_time
    hours = int(elapsed_time // 3600)
    minutes = int((elapsed_time % 3600) // 60)
    seconds = elapsed_time % 60
    print("\n" + "="*60)
    print(f"⏱️  TEMPO DE EXECUÇÃO: {hours}h {minutes}m {seconds:.2f}s ({elapsed_time:.2f} segundos)")
    print("="*60)

if __name__ == "__main__":
    run_optimization_scenario_c()
