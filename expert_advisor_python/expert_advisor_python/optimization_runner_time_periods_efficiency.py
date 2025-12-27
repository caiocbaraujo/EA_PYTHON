"""
Optimization Runner for Different Time Periods - EFFICIENCY FOCUS
Tests efficiency-focused optimization logic across 2 different trading time periods:
1. Spot Opening (10:10 - 11:00)
2. Opening and Afternoon (10:10 - 14:00)

Strategy: Maximize Profit Factor (quality over quantity)
Uses ranges optimized for efficiency from optimization_runner_scenario_c_efficiency.py
"""

import itertools
import pandas as pd
import os
import sys
import time
from datetime import datetime, timedelta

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

def get_last_date_suffix(tick_data_path):
    """
    Extract the last date from OHLC.csv and format it as DD_MM_YYYY.
    
    Args:
        tick_data_path: Path to OHLC.csv file
    
    Returns:
        String in format DD_MM_YYYY
    """
    try:
        df = pd.read_csv(tick_data_path, sep='\t', low_memory=False)
        
        # Check if DATE column exists
        if '<DATE>' in df.columns:
            last_date_str = df['<DATE>'].iloc[-1]
            # Format: YYYY.MM.DD -> DD_MM_YYYY
            if isinstance(last_date_str, str) and '.' in last_date_str:
                parts = last_date_str.split('.')
                if len(parts) == 3:
                    year, month, day = parts
                    return f"{day}_{month}_{year}"
        elif 'DATE' in df.columns:
            last_date_str = df['DATE'].iloc[-1]
            if isinstance(last_date_str, str) and '.' in last_date_str:
                parts = last_date_str.split('.')
                if len(parts) == 3:
                    year, month, day = parts
                    return f"{day}_{month}_{year}"
        
        # Fallback: use current date
        return datetime.now().strftime('%d_%m_%Y')
    except Exception as e:
        print(f"   ⚠️  Aviso: Não foi possível extrair data do dataset: {e}")
        # Fallback: use current date
        return datetime.now().strftime('%d_%m_%Y')

# Define the 2 time periods to test
TIME_PERIODS = {
    'spot_opening': {
        'name': 'Spot Opening',
        'inicio_op': '10:10',
        'limite_op': '11:00',
        'description': 'Spot opening period (10:10 - 11:00)'
    },
    'opening_and_afternoon': {
        'name': 'Opening and Afternoon',
        'inicio_op': '10:10',
        'limite_op': '14:00',
        'description': 'Opening and afternoon period (10:10 - 14:00)'
    }
}


def run_optimization_for_period(period_key, period_config, combinations, base_path, metalogs_path, tick_data_path):
    """
    Run optimization for a specific time period (EFFICIENCY FOCUS).
    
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
    print(f"OTIMIZAÇÃO EFICIÊNCIA - {period_config['name'].upper()}")
    print(f"Período: {period_config['description']} | Horário: {period_config['inicio_op']} - {period_config['limite_op']}")
    print("="*70)
    
    results = []
    total_combs = len(combinations)
    iteration_times = []  # Track times for each iteration to estimate remaining time
    
    for i, (mult_tp_val, lucro_min_val, score_in, score_out, gm) in enumerate(combinations):
        iteration_start = time.time()
        progress_pct = ((i + 1) / total_combs) * 100
        
        # Calculate estimated remaining time
        if i > 0:  # After first iteration, we can estimate
            avg_time_per_iter = sum(iteration_times) / len(iteration_times)
            remaining_iterations = total_combs - (i + 1)
            estimated_remaining = avg_time_per_iter * remaining_iterations
            
            hours_rem = int(estimated_remaining // 3600)
            minutes_rem = int((estimated_remaining % 3600) // 60)
            seconds_rem = estimated_remaining % 60
            
            # Estimated completion time
            estimated_completion = time.time() + estimated_remaining
            completion_time_str = datetime.fromtimestamp(estimated_completion).strftime('%H:%M:%S')
            
            print(f"[{i+1}/{total_combs}] ({progress_pct:.1f}%) TP={mult_tp_val} | ScoreIn={score_in} | ScoreOut={score_out} | GM={gm} | ⏱️ {hours_rem}h{minutes_rem}m{seconds_rem:.0f}s restantes → {completion_time_str}")
        else:
            print(f"[{i+1}/{total_combs}] ({progress_pct:.1f}%) TP={mult_tp_val} | ScoreIn={score_in} | ScoreOut={score_out} | GM={gm} | ⏱️ Calculando...")
        
        params = EAParameters()
        
        # Configure time period
        params.inicio_op = period_config['inicio_op']
        params.limite_op = period_config['limite_op']
        # Set limite_fecha_op to 1 minute after limite_op to ensure all positions are closed
        limite_fecha_time = datetime.strptime(period_config['limite_op'], "%H:%M")
        limite_fecha_time = limite_fecha_time + timedelta(minutes=1)
        params.limite_fecha_op = limite_fecha_time.strftime("%H:%M")
        
        # Optimization parameters (EFFICIENCY FOCUS)
        params.mult_tp = mult_tp_val
        params.lucro_min = lucro_min_val
        params.score_c_in = score_in
        params.score_v_in = score_in
        params.score_c_out = score_out
        params.score_v_out = score_out
        params.gm = gm
        
        # Loss diário fixo em -500 (R$ 500) - nunca exceder este limite
        params.loss_diario_real = 500.0
        
        # Disable extra Python parameters for MT5 fidelity
        params.usar_tp_dinamico = False
        params.usar_filtro_volatilidade = False
        
        # Suppress verbose output from backtest engine
        from io import StringIO
        old_stdout = sys.stdout
        
        try:
            sys.stdout = StringIO()
            
            engine = BacktestEngine(tick_data_path, params, indicator_base_path=metalogs_path)
            res = engine.run()
            
            # Restore stdout
            sys.stdout = old_stdout
            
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
            iteration_elapsed = time.time() - iteration_start
            iteration_times.append(iteration_elapsed)
            
            print(f"   ✓ PF: {metrics['Profit_Factor']:.2f} | Lucro: R${metrics['Lucro_Liquido']:.2f} | Trades: {metrics['Trades']} | {iteration_elapsed:.1f}s")
            
        except Exception as e:
            # Restore stdout in case of error
            sys.stdout = old_stdout
            iteration_elapsed = time.time() - iteration_start
            iteration_times.append(iteration_elapsed)
            print(f"   ✗ ERRO: {e} ({iteration_elapsed:.1f}s)")
            import traceback
            traceback.print_exc()
    
    return results


def write_optimization_report_efficiency(df_all_results, period_start_times, base_path, start_time, date_suffix):
    """
    Write a text report summarizing the best optimizations for each period
    with focus on EFFICIENCY (Profit Factor).
    
    Args:
        df_all_results: DataFrame with all optimization results
        period_start_times: Dictionary with execution times per period
        base_path: Base path for saving the report
        start_time: Start time of the optimization (datetime)
        date_suffix: Date suffix in format DD_MM_YYYY
    """
    report_lines = []
    
    # Header
    report_lines.append("=" * 80)
    report_lines.append("RELATÓRIO DE OTIMIZAÇÃO MULTI-PERÍODO - FOCO: EFICIÊNCIA")
    report_lines.append("=" * 80)
    report_lines.append(f"Data/Hora de Execução: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append(f"Estratégia: Maximizar Profit Factor (qualidade + seleção)")
    report_lines.append(f"Total de Períodos Analisados: {len(TIME_PERIODS)}")
    report_lines.append(f"Total de Combinações Testadas: {len(df_all_results)}")
    report_lines.append("")
    
    # Best results per period (EFFICIENCY FOCUS - PF first)
    report_lines.append("=" * 80)
    report_lines.append("MELHORES RESULTADOS POR PERÍODO - EFICIÊNCIA")
    report_lines.append("=" * 80)
    report_lines.append("")
    
    for period_key, period_config in TIME_PERIODS.items():
        period_df = df_all_results[df_all_results['Period_Key'] == period_key]
        
        if len(period_df) == 0:
            report_lines.append(f"⚠️  {period_config['name']}: Nenhum resultado disponível")
            report_lines.append("")
            continue
        
        # Best by Profit Factor (primary for efficiency)
        best_pf = period_df.loc[period_df['Profit_Factor'].idxmax()]
        # Best by Profit (secondary)
        best_profit = period_df.loc[period_df['Lucro_Liquido'].idxmax()]
        
        report_lines.append("-" * 80)
        report_lines.append(f"PERÍODO: {period_config['name']}")
        report_lines.append(f"Horário: {period_config['inicio_op']} - {period_config['limite_op']}")
        report_lines.append(f"Descrição: {period_config['description']}")
        report_lines.append("")
        
        report_lines.append("  🏆 MELHOR EFICIÊNCIA (PROFIT FACTOR):")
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
        
        report_lines.append("  💰 MELHOR LUCRO LÍQUIDO:")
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
        
        exec_time = period_start_times.get(period_key, 0)
        report_lines.append(f"  ⏱️  Tempo de Execução: {exec_time/60:.2f} minutos")
        report_lines.append("")
    
    # Overall best results (EFFICIENCY FOCUS)
    report_lines.append("=" * 80)
    report_lines.append("MELHORES RESULTADOS GERAIS - EFICIÊNCIA")
    report_lines.append("=" * 80)
    report_lines.append("")
    
    best_pf_overall = df_all_results.loc[df_all_results['Profit_Factor'].idxmax()]
    best_profit_overall = df_all_results.loc[df_all_results['Lucro_Liquido'].idxmax()]
    
    report_lines.append("🏆 MELHOR EFICIÊNCIA - PF (TODOS OS PERÍODOS):")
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
    
    report_lines.append("💰 MELHOR LUCRO LÍQUIDO (GERAL):")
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
    
    # Summary analysis - Ranking by PF (efficiency focus)
    report_lines.append("=" * 80)
    report_lines.append("ANÁLISE COMPARATIVA - EFICIÊNCIA")
    report_lines.append("=" * 80)
    report_lines.append("")
    
    best_pf_period = best_pf_overall['Period']
    best_profit_period = best_profit_overall['Period']
    
    report_lines.append("📈 RESUMO:")
    report_lines.append(f"   • Período com melhor eficiência (PF): {best_pf_period}")
    report_lines.append(f"   • Período com maior lucro: {best_profit_period}")
    report_lines.append("")
    
    # Rank periods by Profit Factor (efficiency focus)
    period_pfs = {}
    for period_key, period_config in TIME_PERIODS.items():
        period_df = df_all_results[df_all_results['Period_Key'] == period_key]
        if len(period_df) > 0:
            max_pf = period_df['Profit_Factor'].max()
            period_pfs[period_config['name']] = max_pf
    
    if period_pfs:
        sorted_periods = sorted(period_pfs.items(), key=lambda x: x[1], reverse=True)
        report_lines.append("🏅 RANKING DE PERÍODOS POR EFICIÊNCIA (Profit Factor):")
        for rank, (period_name, pf) in enumerate(sorted_periods, 1):
            medal = "🥇" if rank == 1 else "🥈" if rank == 2 else "🥉" if rank == 3 else f"{rank}."
            report_lines.append(f"   {medal} {period_name}: PF={pf:.2f}")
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
    report_file = os.path.join(base_path, "resultados", f"time_periods_efficiency_{date_suffix}.txt")
    os.makedirs(os.path.dirname(report_file), exist_ok=True)
    
    try:
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(report_lines))
        
        if os.path.exists(report_file):
            file_size = os.path.getsize(report_file)
            print(f"\n✅ RELATÓRIO DE EFICIÊNCIA SALVO COM SUCESSO!")
            print(f"   📄 Arquivo: {report_file}")
            print(f"   📊 Tamanho: {file_size:,} bytes")
        else:
            print(f"\n❌ ERRO: Relatório não foi criado em {report_file}")
    except Exception as e:
        print(f"\n❌ ERRO ao salvar relatório: {e}")
        import traceback
        traceback.print_exc()


def run_optimization_all_periods_efficiency():
    """
    Main function to run EFFICIENCY optimization across all 4 time periods.
    Uses ranges optimized for Profit Factor maximization.
    """
    start_time = datetime.now()
    print("="*70)
    print("OTIMIZAÇÃO MULTI-PERÍODO - FOCO: EFICIÊNCIA (Profit Factor)")
    print("="*70)
    print(f"Iniciado em: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 1. Optimization ranges OPTIMIZED FOR EFFICIENCY
    # Focando em valores que favorecem qualidade e seleção rigorosa
    
    # mult_tp: Valores intermediários para balancear TP e qualidade
    mult_tps = [0.6, 0.8, 1.0]
    
    # lucro_min: Valores menores permitem fechar trades de alta qualidade rapidamente
    lucros_min = [5.0]
    
    # scores_in: Valores mais altos garantem sinais muito fortes
    scores_in = [40.0, 45]
    
    # scores_out: Valores baixos permitem saídas rápidas quando sinais enfraquecem (proteção de lucros)
    scores_out = [20, 25.0]
    
    # grid_multipliers: Grids intermediários balanceiam captura e proteção
    grid_multipliers = ['X12_GRID']
    
    combinations = list(itertools.product(mult_tps, lucros_min, scores_in, scores_out, grid_multipliers))
    total_combs = len(combinations)
    
    num_periods = len(TIME_PERIODS)
    total_executions = total_combs * num_periods
    print(f"\nEstratégia: Maximizar Profit Factor (qualidade + seleção)")
    print(f"Combinações por período: {total_combs}")
    print(f"Total de execuções ({num_periods} períodos): {total_executions}")
    print("-" * 70)
    
    # 2. Configuration
    base_path = parent_dir
    metalogs_path = os.path.join(base_path, "metalogs")
    tick_data_path = os.path.join(metalogs_path, "OHLC.csv")
    
    if not os.path.exists(tick_data_path):
        raise FileNotFoundError(f"Arquivo OHLC.csv não encontrado em: {tick_data_path}")
    
    # Print optimization ranges after dataset verification
    print("\n" + "="*70)
    print("RANGES DE OTIMIZAÇÃO")
    print("="*70)
    print(f"Mult_TP: {mult_tps}")
    print(f"Lucro_Min: {lucros_min} R$")
    print(f"Score_In: {scores_in}")
    print(f"Score_Out: {scores_out}")
    print(f"Grid_Mult: {grid_multipliers}")
    print(f"\nPeríodos de Tempo:")
    for period_key, period_config in TIME_PERIODS.items():
        # Calculate limite_fecha_op (1 minute after limite_op)
        limite_fecha_time = datetime.strptime(period_config['limite_op'], "%H:%M")
        limite_fecha_time = limite_fecha_time + timedelta(minutes=1)
        limite_fecha_str = limite_fecha_time.strftime("%H:%M")
        print(f"  • {period_config['name']}: {period_config['inicio_op']} - {period_config['limite_op']} (fecha: {limite_fecha_str})")
    print("="*70 + "\n")
    
    all_results = []
    period_start_times = {}
    period_execution_times = []  # Track period execution times for overall estimate
    
    # 3. Run optimization for each period
    for period_idx, (period_key, period_config) in enumerate(TIME_PERIODS.items(), 1):
        period_start = time.time()
        period_progress = (period_idx / num_periods) * 100
        
        # Calculate estimated remaining time for overall optimization
        if period_idx > 1:
            avg_period_time = sum(period_execution_times) / len(period_execution_times)
            remaining_periods = num_periods - period_idx
            estimated_remaining = avg_period_time * remaining_periods
            
            hours_rem = int(estimated_remaining // 3600)
            minutes_rem = int((estimated_remaining % 3600) // 60)
            seconds_rem = estimated_remaining % 60
            
            estimated_completion = time.time() + estimated_remaining
            completion_time_str = datetime.fromtimestamp(estimated_completion).strftime('%H:%M:%S')
            
            print(f"\n{'='*70}")
            print(f"PERÍODO {period_idx}/{num_periods} ({period_progress:.1f}%): {period_config['name']}")
            print(f"⏱️  Tempo restante estimado: {hours_rem}h{minutes_rem}m{seconds_rem:.0f}s | Conclusão prevista: {completion_time_str}")
            print(f"{'='*70}")
        else:
            print(f"\n{'='*70}")
            print(f"PERÍODO {period_idx}/{num_periods} ({period_progress:.1f}%): {period_config['name']}")
            print(f"⏱️  Calculando estimativa de tempo...")
            print(f"{'='*70}")
        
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
        period_execution_times.append(period_elapsed)
        
        print(f"\n✓ {period_config['name']} (EFICIÊNCIA) concluído em {period_elapsed/60:.2f} minutos")
    
    # 4. Save combined results
    if not all_results:
        print("\n⚠️  NENHUM RESULTADO PARA SALVAR!")
        return
    
    df_all_results = pd.DataFrame(all_results)
    
    # Get date suffix from dataset
    date_suffix = get_last_date_suffix(tick_data_path)
    base_filename_all = f"time_periods_efficiency_{date_suffix}"
    output_file_all = os.path.join(base_path, "resultados", f"{base_filename_all}.csv")
    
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
    print("SALVANDO RESULTADOS POR PERÍODO (EFICIÊNCIA)")
    print("="*70)
    
    for period_key, period_config in TIME_PERIODS.items():
        period_df = df_all_results[df_all_results['Period_Key'] == period_key].copy()
        
        if len(period_df) == 0:
            print(f"\n⚠️  Nenhum resultado para {period_config['name']}")
            continue
        
        # Create filename from period key with date suffix
        filename = f"time_periods_efficiency_{period_key}_{date_suffix}.csv"
        output_file = os.path.join(base_path, "resultados", filename)
        
        try:
            period_df.to_csv(output_file, index=False)
            print(f"✓ {period_config['name']}: {len(period_df)} registros -> {filename}")
        except Exception as e:
            print(f"❌ Erro ao salvar {period_config['name']}: {e}")
    
    # 6. Summary statistics by period (FOCUS ON PROFIT FACTOR)
    print("\n" + "="*70)
    print("RESUMO POR PERÍODO - FOCO: EFICIÊNCIA (Profit Factor)")
    print("="*70)
    
    for period_key, period_config in TIME_PERIODS.items():
        period_df = df_all_results[df_all_results['Period_Key'] == period_key]
        
        if len(period_df) == 0:
            continue
        
        # Best by Profit Factor (primary metric for efficiency)
        best_pf = period_df.loc[period_df['Profit_Factor'].idxmax()]
        # Best by Profit (secondary)
        best_profit = period_df.loc[period_df['Lucro_Liquido'].idxmax()]
        
        print(f"\n--- {period_config['name']} ({period_config['inicio_op']} - {period_config['limite_op']}) ---")
        print(f"  Total de combinações testadas: {len(period_df)}")
        print(f"  🏆 MELHOR EFICIÊNCIA (PF): {best_pf['Profit_Factor']:.2f}")
        print(f"    Parâmetros: TP={best_pf['Mult_TP']}, LucroMin={best_pf['Lucro_Min']}, "
              f"ScoreIn={best_pf['Score_In']}, ScoreOut={best_pf['Score_Out']}, GM={best_pf['Grid_Mult']}")
        print(f"    Lucro: R$ {best_pf['Lucro_Liquido']:.2f} | Trades: {best_pf['Trades']} | Win Rate: {best_pf['Win_Rate']:.2f}%")
        print(f"  💰 MELHOR LUCRO: R$ {best_profit['Lucro_Liquido']:.2f} (PF: {best_profit['Profit_Factor']:.2f})")
        print(f"    Parâmetros: TP={best_profit['Mult_TP']}, LucroMin={best_profit['Lucro_Min']}, "
              f"ScoreIn={best_profit['Score_In']}, ScoreOut={best_profit['Score_Out']}, GM={best_profit['Grid_Mult']}")
        print(f"  Tempo de execução: {period_start_times.get(period_key, 0)/60:.2f} minutos")
    
    # 7. Overall best results (EFFICIENCY FOCUS)
    print("\n" + "="*70)
    print("MELHORES RESULTADOS GERAIS - EFICIÊNCIA")
    print("="*70)
    
    best_pf_overall = df_all_results.loc[df_all_results['Profit_Factor'].idxmax()]
    best_profit_overall = df_all_results.loc[df_all_results['Lucro_Liquido'].idxmax()]
    
    print("\n=== 🏆 MELHOR EFICIÊNCIA - PF (TODOS OS PERÍODOS) ===")
    print(f"Período: {best_pf_overall['Period']}")
    print(f"Profit Factor: {best_pf_overall['Profit_Factor']:.2f}")
    print(f"Lucro: R$ {best_pf_overall['Lucro_Liquido']:.2f}")
    print(f"Trades: {best_pf_overall['Trades']} | Win Rate: {best_pf_overall['Win_Rate']:.2f}%")
    print(f"Parâmetros: TP={best_pf_overall['Mult_TP']}, LucroMin={best_pf_overall['Lucro_Min']}, "
          f"ScoreIn={best_pf_overall['Score_In']}, ScoreOut={best_pf_overall['Score_Out']}, GM={best_pf_overall['Grid_Mult']}")
    
    print("\n=== 💰 MELHOR LUCRO (TODOS OS PERÍODOS) ===")
    print(f"Período: {best_profit_overall['Period']}")
    print(f"Lucro: R$ {best_profit_overall['Lucro_Liquido']:.2f}")
    print(f"Profit Factor: {best_profit_overall['Profit_Factor']:.2f}")
    print(f"Trades: {best_profit_overall['Trades']} | Win Rate: {best_profit_overall['Win_Rate']:.2f}%")
    print(f"Parâmetros: TP={best_profit_overall['Mult_TP']}, LucroMin={best_profit_overall['Lucro_Min']}, "
          f"ScoreIn={best_profit_overall['Score_In']}, ScoreOut={best_profit_overall['Score_Out']}, GM={best_profit_overall['Grid_Mult']}")
    
    # 8. Ranking by Period (Best PF per period)
    print("\n" + "="*70)
    print("RANKING DE PERÍODOS POR EFICIÊNCIA (Profit Factor)")
    print("="*70)
    
    period_rankings = []
    for period_key, period_config in TIME_PERIODS.items():
        period_df = df_all_results[df_all_results['Period_Key'] == period_key]
        if len(period_df) > 0:
            best_pf_period = period_df.loc[period_df['Profit_Factor'].idxmax()]
            period_rankings.append({
                'Period': period_config['name'],
                'Best_PF': best_pf_period['Profit_Factor'],
                'Lucro': best_pf_period['Lucro_Liquido'],
                'Trades': best_pf_period['Trades']
            })
    
    # Sort by Profit Factor
    period_rankings.sort(key=lambda x: x['Best_PF'], reverse=True)
    
    for rank, period_info in enumerate(period_rankings, 1):
        print(f"{rank}. {period_info['Period']}: PF={period_info['Best_PF']:.2f} | "
              f"Lucro=R$ {period_info['Lucro']:.2f} | Trades={period_info['Trades']}")
    
    # 9. Execution time
    total_elapsed = sum(period_start_times.values())
    hours = int(total_elapsed // 3600)
    minutes = int((total_elapsed % 3600) // 60)
    seconds = total_elapsed % 60
    
    num_periods = len(TIME_PERIODS)
    print("\n" + "="*70)
    print(f"⏱️  TEMPO TOTAL DE EXECUÇÃO: {hours}h {minutes}m {seconds:.2f}s ({total_elapsed:.2f} segundos)")
    print(f"   Tempo médio por período: {total_elapsed/num_periods/60:.2f} minutos")
    print("="*70)
    
    # Generate and save text report
    print("\n" + "="*70)
    print("GERANDO RELATÓRIO DE OTIMIZAÇÃO - EFICIÊNCIA")
    print("="*70)
    write_optimization_report_efficiency(df_all_results, period_start_times, base_path, start_time, date_suffix)
    
    # Create description file
    desc_file = os.path.join(base_path, "resultados", f"{base_filename_all}.txt")
    desc_lines = [
        "=" * 80,
        "DESCRIÇÃO DA OTIMIZAÇÃO - TIME PERIODS EFFICIENCY",
        "=" * 80,
        f"Data/Hora de Execução: {start_time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"Última Data no Dataset: {date_suffix.replace('_', '/')}",
        "",
        "Estratégia: Maximizar Profit Factor (qualidade + seleção)",
        "",
        "Períodos Testados:",
    ]
    for period_key, period_config in TIME_PERIODS.items():
        desc_lines.append(f"  • {period_config['name']}: {period_config['inicio_op']} - {period_config['limite_op']}")
    
    desc_lines.extend([
        "",
        "Parâmetros Testados:",
        f"  • Mult_TP: {', '.join(map(str, mult_tps))}",
        f"  • Lucro_Min: {', '.join(map(str, lucros_min))} R$",
        f"  • Score_In: {', '.join(map(str, scores_in))}",
        f"  • Score_Out: {', '.join(map(str, scores_out))}",
        f"  • Grid_Mult: {', '.join(grid_multipliers)}",
        "",
        f"Combinações por período: {total_combs}",
        f"Total de execuções ({num_periods} períodos): {total_executions}",
        "",
        "=" * 80
    ])
    
    try:
        with open(desc_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(desc_lines))
        print(f"   📄 Descrição salva em: {desc_file}")
    except Exception as e:
        print(f"   ⚠️  Aviso: Não foi possível salvar descrição: {e}")
    
    print(f"\n✅ Otimização de EFICIÊNCIA completa! Resultados salvos em: {os.path.join(base_path, 'resultados')}")


if __name__ == "__main__":
    run_optimization_all_periods_efficiency()
