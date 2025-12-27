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

def run_optimization_late_start():
    print("="*60)
    print("OTIMIZAÇÃO 10:30+ (LATE START)")
    print("="*60)
    
    # 1. Ranges de Otimização (Mesmos do anterior para comparação justa)
    tp_fators = [0.4, 0.5, 0.6, 0.7]  # Ajustado levemente para cima
    vol_mults = [1.8, 2.0, 2.5]
    scores_in = [25.0, 30.0]
    
    combinations = list(itertools.product(tp_fators, vol_mults, scores_in))
    total_combs = len(combinations)
    
    print(f"Combinções: {total_combs}")
    print("-" * 60)
    
    # 2. Configuração
    base_path = parent_dir
    metalogs_path = os.path.join(base_path, "metalogs")
    tick_data_path = os.path.join(metalogs_path, "OHLC.csv")
    
    results = []
    
    start_time = time.time()
    
    for i, (tp_fator, vol_mult, score_in) in enumerate(combinations):
        print(f"\n[{i+1}/{total_combs}] 10:30+: TP={tp_fator}, Vol={vol_mult}, Score={score_in}")
        
        params = EAParameters()
        # CONFIGURAÇÃO DE HORÁRIO CRÍTICA
        params.inicio_op = "10:30" 
        params.limite_op = "17:30" # Testando dia cheio pós-abertura
        
        params.usar_tp_dinamico = True
        params.tp_dinamico_fator = tp_fator
        params.usar_filtro_volatilidade = True
        params.filtro_volatilidade_mult = vol_mult
        params.score_c_in = score_in
        params.score_v_in = score_in
        
        try:
            engine = BacktestEngine(tick_data_path, params, indicator_base_path=metalogs_path)
            res = engine.run()
            
            # Coletar Métricas
            metrics = {
                'TP_Fator': tp_fator,
                'Vol_Mult': vol_mult,
                'Score_In': score_in,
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
    if not results: return
        
    df_results = pd.DataFrame(results)
    output_file = os.path.join(base_path, "resultados", "otimizacao_1030_resultados.csv")
    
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
    
    print("\n=== MELHOR RESULTADO (10:30+) ===")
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
    run_optimization_late_start()

