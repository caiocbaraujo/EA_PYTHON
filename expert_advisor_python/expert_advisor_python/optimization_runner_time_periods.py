"""
Optimization Runner for Different Time Periods
Tests the same optimization logic across 4 different trading time periods:
1. Opening (10:00 - 12:00)
2. Closing (15:00 - 18:00)
3. Custom Short Period (10:10 - 14:55)
4. Custom Long Period (10:10 - 17:55)
"""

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

# Define the 4 time periods to test
TIME_PERIODS = {
    'opening': {
        'name': 'Opening',
        'inicio_op': '10:00',
        'limite_op': '11:55',  # Cut before 12:00
        'description': 'Opening period (10:00 - 12:00)'
    },
    'closing': {
        'name': 'Closing',
        'inicio_op': '15:00',
        'limite_op': '17:55',  # Cut before 18:00
        'description': 'Closing period (15:00 - 18:00)'
    },
    'custom_short': {
        'name': 'Custom Short Period',
        'inicio_op': '10:10',
        'limite_op': '14:55',  # Cut before 15:00
        'description': 'Custom short period (10:10 - 14:55)'
    },
    'custom_long': {
        'name': 'Custom Long Period',
        'inicio_op': '10:10',
        'limite_op': '17:55',  # Cut before 18:00
        'description': 'Custom long period (10:10 - 17:55)'
    }
}


def run_optimization_for_period(period_key, period_config, combinations, base_path, metalogs_path, tick_data_path):
    """
    Run optimization for a specific time period.
    
    Args:
        period_key: Key identifier for the period (e.g., 'all_hours')
        period_config: Dictionary with period configuration (inicio_op, limite_op, etc.)
        combinations: List of parameter combinations to test
        base_path: Base path for saving results
        metalogs_path: Path to metalogs folder
        tick_data_path: Path to OHLC.csv file
    
    Returns:
        List of results dictionaries
    """
    print("\n" + "="*70)
    print(f"OTIMIZAÇÃO - {period_config['name'].upper()}")
    print(f"Período: {period_config['description']}")
    print(f"Horário: {period_config['inicio_op']} - {period_config['limite_op']}")
    print("="*70)
    
    results = []
    total_combs = len(combinations)
    
    for i, (mult_tp_val, lucro_min_val, score_in, score_out, gm) in enumerate(combinations):
        print(f"\n[{i+1}/{total_combs}] {period_config['name']}: TP={mult_tp_val}, LucroMin={lucro_min_val}, ScoreIn={score_in}, ScoreOut={score_out}, GM={gm}")
        
        params = EAParameters()
        
        # Configure time period
        params.inicio_op = period_config['inicio_op']
        params.limite_op = period_config['limite_op']
        
        # Optimization parameters
        params.mult_tp = mult_tp_val
        params.lucro_min = lucro_min_val
        params.score_c_in = score_in
        params.score_v_in = score_in
        params.score_c_out = score_out
        params.score_v_out = score_out
        params.gm = gm
        
        # Disable extra Python parameters for MT5 fidelity
        params.usar_tp_dinamico = False
        params.usar_filtro_volatilidade = False
        
        try:
            engine = BacktestEngine(tick_data_path, params, indicator_base_path=metalogs_path)
            res = engine.run()
            
            # Collect metrics
            metrics = {
                'Period': period_config['name'],
                'Period_Key': period_key,
                'Inicio_OP': period_config['inicio_op'],
                'Limite_OP': period_config['limite_op'],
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
            print(f"   -> Resultado: Lucro R$ {metrics['Lucro_Liquido']:.2f}, Trades {metrics['Trades']}, PF {metrics['Profit_Factor']:.2f}")
            
        except Exception as e:
            print(f"   -> ERRO: {e}")
            import traceback
            traceback.print_exc()
    
    return results


def write_optimization_report(df_all_results, period_start_times, base_path, start_time):
    """
    Write a text report summarizing the best optimizations for each period
    and the overall best period.
    
    Args:
        df_all_results: DataFrame with all optimization results
        period_start_times: Dictionary with execution times per period
        base_path: Base path for saving the report
        start_time: Start time of the optimization (datetime)
    """
    report_lines = []
    
    # Header
    report_lines.append("=" * 80)
    report_lines.append("RELATÓRIO DE OTIMIZAÇÃO MULTI-PERÍODO")
    report_lines.append("=" * 80)
    report_lines.append(f"Data/Hora de Execução: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append(f"Total de Períodos Analisados: {len(TIME_PERIODS)}")
    report_lines.append(f"Total de Combinações Testadas: {len(df_all_results)}")
    report_lines.append("")
    
    # Best results per period
    report_lines.append("=" * 80)
    report_lines.append("MELHORES RESULTADOS POR PERÍODO")
    report_lines.append("=" * 80)
    report_lines.append("")
    
    period_best_results = {}
    
    for period_key, period_config in TIME_PERIODS.items():
        period_df = df_all_results[df_all_results['Period_Key'] == period_key]
        
        if len(period_df) == 0:
            report_lines.append(f"⚠️  {period_config['name']}: Nenhum resultado disponível")
            report_lines.append("")
            continue
        
        best_profit = period_df.loc[period_df['Lucro_Liquido'].idxmax()]
        best_pf = period_df.loc[period_df['Profit_Factor'].idxmax()]
        
        period_best_results[period_key] = {
            'best_profit': best_profit,
            'best_pf': best_pf,
            'config': period_config
        }
        
        report_lines.append("-" * 80)
        report_lines.append(f"PERÍODO: {period_config['name']}")
        report_lines.append(f"Horário: {period_config['inicio_op']} - {period_config['limite_op']}")
        report_lines.append(f"Descrição: {period_config['description']}")
        report_lines.append("")
        
        report_lines.append("  📊 MELHOR LUCRO LÍQUIDO:")
        report_lines.append(f"     Lucro: R$ {best_profit['Lucro_Liquido']:.2f}")
        report_lines.append(f"     Profit Factor: {best_profit['Profit_Factor']:.2f}")
        report_lines.append(f"     Trades: {best_profit['Trades']}")
        report_lines.append(f"     Win Rate: {best_profit['Win_Rate']:.2f}%")
        report_lines.append(f"     Lucro Médio: R$ {best_profit['Avg_Profit']:.2f}")
        report_lines.append("")
        report_lines.append("     Parâmetros Otimizados:")
        report_lines.append(f"       • Mult_TP: {best_profit['Mult_TP']}")
        report_lines.append(f"       • Lucro_Min: {best_profit['Lucro_Min']}")
        report_lines.append(f"       • Score_In: {best_profit['Score_In']}")
        report_lines.append(f"       • Score_Out: {best_profit['Score_Out']}")
        report_lines.append(f"       • Grid_Mult: {best_profit['Grid_Mult']}")
        report_lines.append("")
        
        report_lines.append("  ⚡ MELHOR PROFIT FACTOR:")
        report_lines.append(f"     Profit Factor: {best_pf['Profit_Factor']:.2f}")
        report_lines.append(f"     Lucro: R$ {best_pf['Lucro_Liquido']:.2f}")
        report_lines.append(f"     Trades: {best_pf['Trades']}")
        report_lines.append(f"     Win Rate: {best_pf['Win_Rate']:.2f}%")
        report_lines.append(f"     Lucro Médio: R$ {best_pf['Avg_Profit']:.2f}")
        report_lines.append("")
        report_lines.append("     Parâmetros Otimizados:")
        report_lines.append(f"       • Mult_TP: {best_pf['Mult_TP']}")
        report_lines.append(f"       • Lucro_Min: {best_pf['Lucro_Min']}")
        report_lines.append(f"       • Score_In: {best_pf['Score_In']}")
        report_lines.append(f"       • Score_Out: {best_pf['Score_Out']}")
        report_lines.append(f"       • Grid_Mult: {best_pf['Grid_Mult']}")
        report_lines.append("")
        
        exec_time = period_start_times.get(period_key, 0)
        report_lines.append(f"  ⏱️  Tempo de Execução: {exec_time/60:.2f} minutos")
        report_lines.append("")
    
    # Overall best results
    report_lines.append("=" * 80)
    report_lines.append("MELHORES RESULTADOS GERAIS (TODOS OS PERÍODOS)")
    report_lines.append("=" * 80)
    report_lines.append("")
    
    best_profit_overall = df_all_results.loc[df_all_results['Lucro_Liquido'].idxmax()]
    best_pf_overall = df_all_results.loc[df_all_results['Profit_Factor'].idxmax()]
    
    report_lines.append("🏆 MELHOR LUCRO LÍQUIDO (GERAL):")
    report_lines.append(f"   Período: {best_profit_overall['Period']}")
    report_lines.append(f"   Horário: {best_profit_overall['Inicio_OP']} - {best_profit_overall['Limite_OP']}")
    report_lines.append(f"   Lucro: R$ {best_profit_overall['Lucro_Liquido']:.2f}")
    report_lines.append(f"   Profit Factor: {best_profit_overall['Profit_Factor']:.2f}")
    report_lines.append(f"   Trades: {best_profit_overall['Trades']}")
    report_lines.append(f"   Win Rate: {best_profit_overall['Win_Rate']:.2f}%")
    report_lines.append(f"   Lucro Médio: R$ {best_profit_overall['Avg_Profit']:.2f}")
    report_lines.append("")
    report_lines.append("   Parâmetros Otimizados:")
    report_lines.append(f"     • Mult_TP: {best_profit_overall['Mult_TP']}")
    report_lines.append(f"     • Lucro_Min: {best_profit_overall['Lucro_Min']}")
    report_lines.append(f"     • Score_In: {best_profit_overall['Score_In']}")
    report_lines.append(f"     • Score_Out: {best_profit_overall['Score_Out']}")
    report_lines.append(f"     • Grid_Mult: {best_profit_overall['Grid_Mult']}")
    report_lines.append("")
    
    report_lines.append("⭐ MELHOR PROFIT FACTOR (GERAL):")
    report_lines.append(f"   Período: {best_pf_overall['Period']}")
    report_lines.append(f"   Horário: {best_pf_overall['Inicio_OP']} - {best_pf_overall['Limite_OP']}")
    report_lines.append(f"   Profit Factor: {best_pf_overall['Profit_Factor']:.2f}")
    report_lines.append(f"   Lucro: R$ {best_pf_overall['Lucro_Liquido']:.2f}")
    report_lines.append(f"   Trades: {best_pf_overall['Trades']}")
    report_lines.append(f"   Win Rate: {best_pf_overall['Win_Rate']:.2f}%")
    report_lines.append(f"   Lucro Médio: R$ {best_pf_overall['Avg_Profit']:.2f}")
    report_lines.append("")
    report_lines.append("   Parâmetros Otimizados:")
    report_lines.append(f"     • Mult_TP: {best_pf_overall['Mult_TP']}")
    report_lines.append(f"     • Lucro_Min: {best_pf_overall['Lucro_Min']}")
    report_lines.append(f"     • Score_In: {best_pf_overall['Score_In']}")
    report_lines.append(f"     • Score_Out: {best_pf_overall['Score_Out']}")
    report_lines.append(f"     • Grid_Mult: {best_pf_overall['Grid_Mult']}")
    report_lines.append("")
    
    # Summary analysis
    report_lines.append("=" * 80)
    report_lines.append("ANÁLISE COMPARATIVA")
    report_lines.append("=" * 80)
    report_lines.append("")
    
    # Find period with best profit
    best_profit_period = best_profit_overall['Period']
    best_pf_period = best_pf_overall['Period']
    
    report_lines.append("📈 RESUMO:")
    report_lines.append(f"   • Período com maior lucro: {best_profit_period}")
    report_lines.append(f"   • Período com melhor eficiência (PF): {best_pf_period}")
    report_lines.append("")
    
    # Rank periods by profit
    period_profits = {}
    for period_key, period_config in TIME_PERIODS.items():
        period_df = df_all_results[df_all_results['Period_Key'] == period_key]
        if len(period_df) > 0:
            max_profit = period_df['Lucro_Liquido'].max()
            period_profits[period_config['name']] = max_profit
    
    if period_profits:
        sorted_periods = sorted(period_profits.items(), key=lambda x: x[1], reverse=True)
        report_lines.append("🏅 RANKING DE PERÍODOS POR LUCRO:")
        for rank, (period_name, profit) in enumerate(sorted_periods, 1):
            medal = "🥇" if rank == 1 else "🥈" if rank == 2 else "🥉" if rank == 3 else f"{rank}."
            report_lines.append(f"   {medal} {period_name}: R$ {profit:.2f}")
        report_lines.append("")
    
    # Execution time summary
    total_elapsed = sum(period_start_times.values())
    hours = int(total_elapsed // 3600)
    minutes = int((total_elapsed % 3600) // 60)
    seconds = total_elapsed % 60
    
    report_lines.append("=" * 80)
    report_lines.append("TEMPO DE EXECUÇÃO")
    report_lines.append("=" * 80)
    report_lines.append(f"Tempo Total: {hours}h {minutes}m {seconds:.2f}s ({total_elapsed:.2f} segundos)")
    report_lines.append(f"Tempo Médio por Período: {total_elapsed/len(TIME_PERIODS)/60:.2f} minutos")
    report_lines.append("")
    
    # Footer
    report_lines.append("=" * 80)
    report_lines.append("FIM DO RELATÓRIO")
    report_lines.append("=" * 80)
    
    # Write report to file
    report_file = os.path.join(base_path, "resultados", "relatorio_otimizacao.txt")
    os.makedirs(os.path.dirname(report_file), exist_ok=True)
    
    try:
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(report_lines))
        
        if os.path.exists(report_file):
            file_size = os.path.getsize(report_file)
            print(f"\n✅ RELATÓRIO SALVO COM SUCESSO!")
            print(f"   📄 Arquivo: {report_file}")
            print(f"   📊 Tamanho: {file_size:,} bytes")
        else:
            print(f"\n❌ ERRO: Relatório não foi criado em {report_file}")
    except Exception as e:
        print(f"\n❌ ERRO ao salvar relatório: {e}")
        import traceback
        traceback.print_exc()


def run_optimization_all_periods():
    """
    Main function to run optimization across all time periods.
    """
    start_time = datetime.now()
    print("="*70)
    print("OTIMIZAÇÃO MULTI-PERÍODO - Análise de Horários de Trading")
    print("="*70)
    print(f"Iniciado em: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 1. Optimization ranges 
    mult_tps = [0.8]
    lucros_min = [10.0]
    scores_in = [25.0, 35.0]
    scores_out = [10.0, 12.0, 15.0, 18.0]    # score_c_out/score_v_out (Padrão 15.0)
    grid_multipliers = ['X10_GRID', 'X12_GRID']
    
    combinations = list(itertools.product(mult_tps, lucros_min, scores_in, scores_out, grid_multipliers))
    total_combs = len(combinations)
    
    num_periods = len(TIME_PERIODS)
    print(f"\nCombinações por período: {total_combs}")
    print(f"Total de execuções ({num_periods} períodos): {total_combs * num_periods}")
    print("-" * 70)
    
    # 2. Configuration
    base_path = parent_dir
    metalogs_path = os.path.join(base_path, "metalogs")
    tick_data_path = os.path.join(metalogs_path, "OHLC.csv")
    
    if not os.path.exists(tick_data_path):
        raise FileNotFoundError(f"Arquivo OHLC.csv não encontrado em: {tick_data_path}")
    
    all_results = []
    period_start_times = {}
    
    # 3. Run optimization for each period
    for period_key, period_config in TIME_PERIODS.items():
        period_start = time.time()
        
        period_results = run_optimization_for_period(
            period_key, 
            period_config, 
            combinations, 
            base_path, 
            metalogs_path, 
            tick_data_path
        )
        
        all_results.extend(period_results)
        
        period_elapsed = time.time() - period_start
        period_start_times[period_key] = period_elapsed
        
        print(f"\n✓ {period_config['name']} concluído em {period_elapsed/60:.2f} minutos")
    
    # 4. Save combined results
    if not all_results:
        print("\n⚠️  NENHUM RESULTADO PARA SALVAR!")
        return
    
    df_all_results = pd.DataFrame(all_results)
    output_file_all = os.path.join(base_path, "resultados", "otimizacao_todos_periodos.csv")
    
    # Create directory if it doesn't exist
    os.makedirs(os.path.dirname(output_file_all), exist_ok=True)
    
    try:
        df_all_results.to_csv(output_file_all, index=False)
        if os.path.exists(output_file_all):
            file_size = os.path.getsize(output_file_all)
            print(f"\n✅ ARQUIVO COMBINADO SALVO COM SUCESSO!")
            print(f"   📁 Localização: {output_file_all}")
            print(f"   📊 Tamanho: {file_size:,} bytes")
            print(f"   📈 Registros: {len(df_all_results)} combinações")
        else:
            print(f"\n❌ ERRO: Arquivo não foi criado em {output_file_all}")
    except Exception as e:
        print(f"\n❌ ERRO ao salvar arquivo combinado: {e}")
    
    # 5. Save individual period results
    print("\n" + "="*70)
    print("SALVANDO RESULTADOS POR PERÍODO")
    print("="*70)
    
    for period_key, period_config in TIME_PERIODS.items():
        period_df = df_all_results[df_all_results['Period_Key'] == period_key].copy()
        
        if len(period_df) == 0:
            print(f"\n⚠️  Nenhum resultado para {period_config['name']}")
            continue
        
        # Create filename from period key
        filename = f"otimizacao_{period_key}.csv"
        output_file = os.path.join(base_path, "resultados", filename)
        
        try:
            period_df.to_csv(output_file, index=False)
            print(f"✓ {period_config['name']}: {len(period_df)} registros -> {filename}")
        except Exception as e:
            print(f"❌ Erro ao salvar {period_config['name']}: {e}")
    
    # 6. Summary statistics by period
    print("\n" + "="*70)
    print("RESUMO POR PERÍODO")
    print("="*70)
    
    for period_key, period_config in TIME_PERIODS.items():
        period_df = df_all_results[df_all_results['Period_Key'] == period_key]
        
        if len(period_df) == 0:
            continue
        
        best_profit = period_df.loc[period_df['Lucro_Liquido'].idxmax()]
        best_pf = period_df.loc[period_df['Profit_Factor'].idxmax()]
        
        print(f"\n--- {period_config['name']} ({period_config['inicio_op']} - {period_config['limite_op']}) ---")
        print(f"  Total de combinações testadas: {len(period_df)}")
        print(f"  Melhor Lucro: R$ {best_profit['Lucro_Liquido']:.2f}")
        print(f"    Parâmetros: TP={best_profit['Mult_TP']}, LucroMin={best_profit['Lucro_Min']}, "
              f"ScoreIn={best_profit['Score_In']}, ScoreOut={best_profit['Score_Out']}, GM={best_profit['Grid_Mult']}")
        print(f"  Melhor PF: {best_pf['Profit_Factor']:.2f}")
        print(f"    Parâmetros: TP={best_pf['Mult_TP']}, LucroMin={best_pf['Lucro_Min']}, "
              f"ScoreIn={best_pf['Score_In']}, ScoreOut={best_pf['Score_Out']}, GM={best_pf['Grid_Mult']}")
        print(f"  Tempo de execução: {period_start_times.get(period_key, 0)/60:.2f} minutos")
    
    # 7. Overall best results
    print("\n" + "="*70)
    print("MELHORES RESULTADOS GERAIS")
    print("="*70)
    
    best_profit_overall = df_all_results.loc[df_all_results['Lucro_Liquido'].idxmax()]
    best_pf_overall = df_all_results.loc[df_all_results['Profit_Factor'].idxmax()]
    
    print("\n=== MELHOR LUCRO (TODOS OS PERÍODOS) ===")
    print(f"Período: {best_profit_overall['Period']}")
    print(f"Lucro: R$ {best_profit_overall['Lucro_Liquido']:.2f}")
    print(f"Parâmetros: TP={best_profit_overall['Mult_TP']}, LucroMin={best_profit_overall['Lucro_Min']}, "
          f"ScoreIn={best_profit_overall['Score_In']}, ScoreOut={best_profit_overall['Score_Out']}, GM={best_profit_overall['Grid_Mult']}")
    
    print("\n=== MELHOR EFICIÊNCIA - PF (TODOS OS PERÍODOS) ===")
    print(f"Período: {best_pf_overall['Period']}")
    print(f"Profit Factor: {best_pf_overall['Profit_Factor']:.2f}")
    print(f"Parâmetros: TP={best_pf_overall['Mult_TP']}, LucroMin={best_pf_overall['Lucro_Min']}, "
          f"ScoreIn={best_pf_overall['Score_In']}, ScoreOut={best_pf_overall['Score_Out']}, GM={best_pf_overall['Grid_Mult']}")
    
    # 8. Execution time
    total_elapsed = sum(period_start_times.values())
    hours = int(total_elapsed // 3600)
    minutes = int((total_elapsed % 3600) // 60)
    seconds = total_elapsed % 60
    
    num_periods = len(TIME_PERIODS)
    print("\n" + "="*70)
    print(f"⏱️  TEMPO TOTAL DE EXECUÇÃO: {hours}h {minutes}m {seconds:.2f}s ({total_elapsed:.2f} segundos)")
    print(f"   Tempo médio por período: {total_elapsed/num_periods/60:.2f} minutos")
    print("="*70)
    
    # 9. Generate and save text report
    print("\n" + "="*70)
    print("GERANDO RELATÓRIO DE OTIMIZAÇÃO")
    print("="*70)
    write_optimization_report(df_all_results, period_start_times, base_path, start_time)
    
    print(f"\n✅ Otimização completa! Resultados salvos em: {os.path.join(base_path, 'resultados')}")


if __name__ == "__main__":
    run_optimization_all_periods()
