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

def run_optimization_volatility_filters():
    print("="*70)
    print("OTIMIZAÇÃO AVANÇADA: FILTRO DE VOLATILIDADE + GRID")
    print("="*70)
    
    # 1. Ranges de Otimização focado em Volatilidade
    # Testando quão restritivo o robô deve ser em momentos de alta volatilidade
    vol_mults = [1.5, 2.0, 2.5, 3.0]         # 1.5 (Bem restritivo) a 3.0 (Mais permissivo)
    scores_in = [30.0, 35.0]                 # Filtro de qualidade de sinal
    grid_multipliers = ['X10_GRID', 'X15_GRID', 'X20_GRID'] # Tamanho do Grid
    
    # Mantemos TP fixo e Lucro Min fixo para isolar o efeito da volatilidade
    mult_tp_fixo = 1.0
    lucro_min_fixo = 10.0
    
    combinations = list(itertools.product(vol_mults, scores_in, grid_multipliers))
    total_combs = len(combinations)
    
    print(f"Total de Combinações: {total_combs}")
    print(f"Parâmetros Fixos: TP={mult_tp_fixo}, LucroMin={lucro_min_fixo}")
    print("-" * 70)
    
    # 2. Configuração de Dados
    base_path = parent_dir
    metalogs_path = os.path.join(base_path, "metalogs")
    tick_data_path = os.path.join(metalogs_path, "OHLC.csv")
    
    results = []
    
    start_time = time.time()
    
    for i, (vol_mult, score_in, gm) in enumerate(combinations):
        print(f"\n[{i+1}/{total_combs}] Teste: VolMult={vol_mult}x, Score={score_in}, GM={gm}")
        
        params = EAParameters()
        
        # --- Configuração Base ---
        params.inicio_op = "10:30" 
        params.limite_op = "16:00" 
        params.mult_tp = mult_tp_fixo
        params.lucro_min = lucro_min_fixo
        params.score_c_in = score_in
        params.score_v_in = score_in
        params.gm = gm
        
        # --- ATIVANDO O FILTRO DE VOLATILIDADE ---
        # Isso simula a lógica descrita em logica_bot_3.md
        params.usar_filtro_volatilidade = True
        params.filtro_volatilidade_mult = vol_mult
        
        try:
            engine = BacktestEngine(tick_data_path, params, indicator_base_path=metalogs_path)
            res = engine.run()
            
            # Coletar Métricas
            metrics = {
                'Vol_Mult': vol_mult,
                'Score_In': score_in,
                'Grid_Mult': gm,
                'Lucro_Liquido': res['total_profit'],
                'Trades': res['total_trades'],
                'Win_Rate': res['win_rate'],
                'Drawdown_Max': res.get('max_drawdown', 0.0), # Se disponível
                'Avg_Profit': res['avg_profit']
            }
            
            # Calcular Profit Factor
            gross_profit = sum(t['profit'] for t in res['trades'] if t['profit'] > 0)
            gross_loss = abs(sum(t['profit'] for t in res['trades'] if t['profit'] < 0))
            metrics['Profit_Factor'] = gross_profit / gross_loss if gross_loss > 0 else 99.9
            
            results.append(metrics)
            
            # Feedback visual simples
            pf_str = f"{metrics['Profit_Factor']:.2f}"
            print(f"   -> Res: Lucro R$ {metrics['Lucro_Liquido']:.2f} | PF: {pf_str} | Trades: {metrics['Trades']}")
            
        except Exception as e:
            print(f"   -> ERRO: {e}")
    
    # 4. Salvar Resultados
    if not results: return
        
    df_results = pd.DataFrame(results)
    output_file = os.path.join(base_path, "resultados", "otimizacao_filtros_volatilidade.csv")
    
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
    
    # Análise dos Melhores
    print("\n" + "="*70)
    print("RESULTADOS DA ANÁLISE DE VOLATILIDADE")
    print("="*70)
    
    if not df_results.empty:
        best_profit = df_results.loc[df_results['Lucro_Liquido'].idxmax()]
        best_pf = df_results.loc[df_results['Profit_Factor'].idxmax()]
        
        print("\n>>> MELHOR LUCRO LÍQUIDO:")
        print(best_profit[['Vol_Mult', 'Grid_Mult', 'Lucro_Liquido', 'Profit_Factor', 'Trades']].to_string())
        
        print("\n>>> MELHOR FATOR DE LUCRO (Eficiência):")
        print(best_pf[['Vol_Mult', 'Grid_Mult', 'Lucro_Liquido', 'Profit_Factor', 'Trades']].to_string())
    
    # Tempo de execução
    elapsed_time = time.time() - start_time
    hours = int(elapsed_time // 3600)
    minutes = int((elapsed_time % 3600) // 60)
    seconds = elapsed_time % 60
    print("\n" + "="*70)
    print(f"⏱️  TEMPO DE EXECUÇÃO: {hours}h {minutes}m {seconds:.2f}s ({elapsed_time:.2f} segundos)")
    print("="*70)

if __name__ == "__main__":
    run_optimization_volatility_filters()
