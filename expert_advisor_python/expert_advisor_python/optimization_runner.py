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

def run_optimization():
    print("="*60)
    print("INICIANDO OTIMIZAÇÃO (GRID SEARCH)")
    print("="*60)
    
    # 1. Definir Espaço de Busca (Ranges)
    # Focando nos parâmetros que impactam Lucro Líquido
    
    # Estratégia de Saída (TP Dinâmico)
    tp_fators = [0.3, 0.4, 0.5, 0.6]  # Quão agressivo é o TP (30% a 60% da onda)
    
    # Filtros de Entrada
    vol_mults = [1.8, 2.0, 2.5, 3.0]  # Filtro de "furacão" (1.8x a 3.0x a média)
    
    # Gatilhos de Entrada (Score)
    # Aumentar gatilho pode filtrar entradas ruins
    scores_in = [25.0, 30.0, 35.0]
    
    # Combinações
    combinations = list(itertools.product(tp_fators, vol_mults, scores_in))
    total_combs = len(combinations)
    
    print(f"Total de combinações a testar: {total_combs}")
    print(f"Estimativa de tempo: {total_combs * 5 / 60:.1f} minutos (assumindo 5s/backtest)")
    print("-" * 60)
    
    # 2. Configuração Base
    base_path = parent_dir
    metalogs_path = os.path.join(base_path, "metalogs")
    tick_data_path = os.path.join(metalogs_path, "OHLC.csv")
    
    results = []
    
    # 3. Loop de Otimização
    start_time = time.time()
    
    for i, (tp_fator, vol_mult, score_in) in enumerate(combinations):
        print(f"\n[{i+1}/{total_combs}] Testando: TP_Fator={tp_fator}, Vol_Mult={vol_mult}, Score_In={score_in}")
        
        # Configurar parâmetros
        params = EAParameters()
        params.usar_tp_dinamico = True
        params.tp_dinamico_fator = tp_fator
        params.usar_filtro_volatilidade = True
        params.filtro_volatilidade_mult = vol_mult
        params.score_c_in = score_in
        params.score_v_in = score_in # Simétrico por enquanto
        
        try:
            # Instanciar e rodar engine (modo silencioso idealmente, mas vamos deixar logs mínimos)
            # Vamos suprimir prints do engine para não poluir
            # engine = BacktestEngine(tick_data_path, params, indicator_base_path=base_path)
            # res = engine.run()
            
            # Hack para suprimir prints durante execução do engine
            # (Opcional, mas recomendado para logs limpos)
            engine = BacktestEngine(tick_data_path, params, indicator_base_path=metalogs_path)
            
            # Desativar logs detalhados do engine se houver flag (não tem, então vai printar)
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
            
            # Calcular Drawdown (se disponível nos logs ou trades)
            # Simplificação: DD máximo dos trades fechados
            cumulative = 0
            peak = 0
            max_dd = 0
            for t in res['trades']:
                cumulative += t['profit']
                if cumulative > peak:
                    peak = cumulative
                dd = peak - cumulative
                if dd > max_dd:
                    max_dd = dd
            
            metrics['Drawdown_Max'] = -max_dd # Negativo para padrão
            
            # Profit Factor
            gross_profit = sum(t['profit'] for t in res['trades'] if t['profit'] > 0)
            gross_loss = abs(sum(t['profit'] for t in res['trades'] if t['profit'] < 0))
            metrics['Profit_Factor'] = gross_profit / gross_loss if gross_loss > 0 else 99.9
            
            results.append(metrics)
            print(f"   -> Resultado: Lucro R$ {metrics['Lucro_Liquido']:.2f}, PF {metrics['Profit_Factor']:.2f}")
            
        except Exception as e:
            print(f"   -> ERRO: {e}")
    
    # 4. Salvar e Analisar Resultados
    if not results:
        print("Nenhum resultado gerado.")
        return
        
    df_results = pd.DataFrame(results)
    output_file = os.path.join(base_path, "resultados", "otimizacao_resultados.csv")
    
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
    
    # Encontrar Melhores
    best_profit = df_results.loc[df_results['Lucro_Liquido'].idxmax()]
    best_pf = df_results.loc[df_results['Profit_Factor'].idxmax()]
    
    print("\n=== MELHOR RESULTADO (LUCRO LÍQUIDO) ===")
    print(best_profit)
    
    print("\n=== MELHOR RESULTADO (FATOR DE LUCRO) ===")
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
    run_optimization()

