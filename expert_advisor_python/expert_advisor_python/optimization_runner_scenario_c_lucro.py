import itertools
import pandas as pd
import os
import sys
import time
import csv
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
from expert_advisor_python.data.loader import IndicatorLoader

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

def get_date_range_from_ohlc(tick_data_path):
    """
    Extract first and last date from OHLC.csv.
    
    Returns:
        Tuple of (first_date, last_date) as datetime objects
    """
    try:
        df = pd.read_csv(tick_data_path, sep='\t', low_memory=False)
        
        if '<DATE>' in df.columns:
            first_date_str = df['<DATE>'].iloc[0]
            last_date_str = df['<DATE>'].iloc[-1]
            
            if isinstance(first_date_str, str) and '.' in first_date_str:
                first_date = datetime.strptime(first_date_str, '%Y.%m.%d')
            else:
                first_date = None
                
            if isinstance(last_date_str, str) and '.' in last_date_str:
                last_date = datetime.strptime(last_date_str, '%Y.%m.%d')
            else:
                last_date = None
                
            return first_date, last_date
    except Exception as e:
        print(f"   ⚠️  Erro ao extrair range de datas: {e}")
    return None, None

def check_time_range_in_file(filepath, required_start_hour=10, required_start_min=10, 
                              required_end_hour=11, required_end_min=55):
    """
    Check if file has data covering the required time range.
    
    Returns:
        Tuple of (first_time, last_time, is_valid)
    """
    try:
        first_time = None
        last_time = None
        
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f, delimiter=';')
            
            if 'DataHora' not in reader.fieldnames:
                return None, None, False
            
            timestamps = []
            for row in reader:
                if 'DataHora' in row and row['DataHora']:
                    try:
                        dt = datetime.strptime(row['DataHora'], '%Y.%m.%d %H:%M:%S')
                        timestamps.append(dt)
                    except:
                        continue
            
            if not timestamps:
                return None, None, False
            
            first_time = min(timestamps)
            last_time = max(timestamps)
            
            # Check if data covers required range (10:10 - 11:55)
            first_time_minutes = first_time.hour * 60 + first_time.minute
            last_time_minutes = last_time.hour * 60 + last_time.minute
            
            required_start_minutes = required_start_hour * 60 + required_start_min  # 10:10 = 610
            required_end_minutes = required_end_hour * 60 + required_end_min  # 11:55 = 715
            
            has_start = first_time_minutes <= required_start_minutes
            has_end = last_time_minutes >= required_end_minutes
            
            is_valid = has_start and has_end
            
            return first_time, last_time, is_valid
    except Exception as e:
        return None, None, False
    
    return None, None, False

def validate_dataset_integrity(metalogs_path, inicio_op="10:10", limite_op="11:55"):
    """
    Validate dataset integrity for optimization period.
    
    Returns:
        Dictionary with validation results
    """
    print("\n" + "="*70)
    print("📊 VALIDAÇÃO DE INTEGRIDADE DO DATASET")
    print("="*70)
    
    # Parse time range
    inicio_hour, inicio_min = map(int, inicio_op.split(':'))
    limite_hour, limite_min = map(int, limite_op.split(':'))
    
    # Suppress verbose output from IndicatorLoader
    import io
    import contextlib
    
    indicator_loader = IndicatorLoader(metalogs_path)
    
    # Suppress print statements during date loading
    with contextlib.redirect_stdout(io.StringIO()):
        available_dates = indicator_loader.get_common_available_dates()
        if len(available_dates) == 0:
            available_dates = indicator_loader.get_available_dates()
    
    dates_list = sorted(list(available_dates))
    
    print(f"\n📅 Datas com metadados disponíveis: {len(dates_list)}")
    if len(dates_list) > 0:
        print(f"   Primeira data: {dates_list[0].strftime('%Y-%m-%d')}")
        print(f"   Última data: {dates_list[-1].strftime('%Y-%m-%d')}")
    
    # Validate each date for required time range
    valid_dates = []
    invalid_dates = []
    
    file_prefixes = ['DADOS_RADAR_IBOV', 'DADOS_DI_QUANT', 'DADOS_VOLVOL', 'EA_GLOBAL']
    
    print(f"\n🔍 Validando horário operacional: {inicio_op} - {limite_op}")
    print("-" * 70)
    
    for date_obj in dates_list:
        date_str = date_obj.strftime("%Y.%m.%d")
        all_files_valid = True
        file_status = {}
        
        for prefix in file_prefixes:
            filename = f"{prefix}_{date_str}.csv"
            filepath = os.path.join(metalogs_path, filename)
            
            if os.path.exists(filepath):
                first_time, last_time, is_valid = check_time_range_in_file(
                    filepath, inicio_hour, inicio_min, limite_hour, limite_min
                )
                file_status[prefix] = {
                    'exists': True,
                    'valid': is_valid,
                    'first': first_time,
                    'last': last_time
                }
                if not is_valid:
                    all_files_valid = False
            else:
                file_status[prefix] = {'exists': False, 'valid': False}
                all_files_valid = False
        
        if all_files_valid:
            valid_dates.append(date_obj)
        else:
            invalid_dates.append((date_obj, file_status))
    
    print(f"\n✅ Datas válidas (todos os arquivos com horário completo): {len(valid_dates)}")
    print(f"⚠️  Datas inválidas (arquivos faltando ou horário incompleto): {len(invalid_dates)}")
    
    if len(valid_dates) > 0:
        print(f"\n   Primeira data válida: {valid_dates[0].strftime('%Y-%m-%d')}")
        print(f"   Última data válida: {valid_dates[-1].strftime('%Y-%m-%d')}")
    
    if len(invalid_dates) > 0:
        print(f"\n   Datas inválidas (mostrando primeiras 5 de {len(invalid_dates)}):")
        for date_obj, status in invalid_dates[:5]:
            missing = [k for k, v in status.items() if not v.get('exists', False)]
            incomplete = [k for k, v in status.items() if v.get('exists') and not v.get('valid', False)]
            issues = []
            if missing:
                issues.append(f"Faltando: {', '.join(missing)}")
            if incomplete:
                issues.append(f"Incompleto: {', '.join(incomplete)}")
            print(f"     {date_obj.strftime('%Y-%m-%d')}: {', '.join(issues) if issues else 'OK'}")
        if len(invalid_dates) > 5:
            print(f"     ... e mais {len(invalid_dates) - 5} data(s) inválida(s)")
    
    print("="*70)
    
    return {
        'total_dates': len(dates_list),
        'valid_dates': len(valid_dates),
        'invalid_dates': len(invalid_dates),
        'first_date': dates_list[0] if dates_list else None,
        'last_date': dates_list[-1] if dates_list else None,
        'first_valid_date': valid_dates[0] if valid_dates else None,
        'last_valid_date': valid_dates[-1] if valid_dates else None,
        'valid_dates_list': valid_dates
    }

def run_optimization_scenario_c_lucro():
    """
    Otimização FOCADA EM MAXIMIZAR LUCRO LÍQUIDO para o Cenário C.
    
    Estratégia: Explorar configurações que favorecem volume de operações
    e captura de movimentos menores, priorizando retorno absoluto sobre eficiência.
    """
    print("="*70)
    print("OTIMIZAÇÃO CENÁRIO C - FOCO: MAXIMIZAR LUCRO LÍQUIDO")
    print("="*70)
    
    # 1. Ranges de Otimização OTIMIZADOS PARA LUCRO
    # Focando em valores que favorecem maior volume e captura de movimentos
    
    # mult_tp: Valores menores favorecem mais trades (mais TPs atingidos)
    mult_tps = [0.4, 0.8]
    
    # lucro_min: Valores intermediários permitem fechar mais trades com lucro
    lucros_min = [5.0, 10.0]
    
    # scores_in: Valores mais baixos capturam mais oportunidades
    scores_in = [20.0, 25.0, 30.0]
    
    # scores_out: Valores baixos permitem saídas mais rápidas quando sinais enfraquecem
    scores_out = [20.0, 25.0, 30.0, 35.0, 40.0]
    
    # grid_multipliers: Grids mais apertados favorecem entrada rápida
    grid_multipliers = ['X10_GRID', 'X12_GRID', 'X15_GRID']
    
    combinations = list(itertools.product(mult_tps, lucros_min, scores_in, scores_out, grid_multipliers))
    total_combs = len(combinations)
    
    print(f"Total de Combinações: {total_combs}")
    print(f"Estratégia: Maximizar Lucro Líquido (volume + frequência)")
    print(f"Iniciado em: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("-" * 70)
    
    # 2. Configuração
    base_path = parent_dir
    metalogs_path = os.path.join(base_path, "metalogs")
    tick_data_path = os.path.join(metalogs_path, "OHLC.csv")
    
    # Verify dataset exists
    if not os.path.exists(tick_data_path):
        raise FileNotFoundError(f"Arquivo OHLC.csv não encontrado em: {tick_data_path}")
    
    # Get date range from OHLC.csv
    first_date, last_date = get_date_range_from_ohlc(tick_data_path)
    
    # Validate dataset integrity for optimization period
    inicio_op = "10:10"
    limite_op = "14:00"
    validation_result = validate_dataset_integrity(metalogs_path, inicio_op, limite_op)
    
    # Print date range and optimization ranges
    print("\n" + "="*70)
    print("📈 RANGES DE OTIMIZAÇÃO")
    print("="*70)
    
    if first_date and last_date:
        print(f"📅 Período do Dataset (OHLC.csv):")
        print(f"   Primeira data: {first_date.strftime('%Y-%m-%d')}")
        print(f"   Última data: {last_date.strftime('%Y-%m-%d')}")
        print(f"   Total de dias: {(last_date - first_date).days + 1}")
    
    if validation_result['valid_dates'] > 0:
        print(f"\n✅ Período Válido para Otimização:")
        print(f"   Primeira data válida: {validation_result['first_valid_date'].strftime('%Y-%m-%d')}")
        print(f"   Última data válida: {validation_result['last_valid_date'].strftime('%Y-%m-%d')}")
        print(f"   Total de dias válidos: {validation_result['valid_dates']}")
    else:
        print(f"\n⚠️  AVISO: Nenhuma data válida encontrada para o horário {inicio_op} - {limite_op}")
        print(f"   Continuando com todas as datas disponíveis...")
    
    print(f"\n🔧 Parâmetros de Otimização:")
    print(f"   Mult_TP: {mult_tps}")
    print(f"   Lucro_Min: {lucros_min} R$")
    print(f"   Score_In: {scores_in}")
    print(f"   Score_Out: {scores_out}")
    print(f"   Grid_Mult: {grid_multipliers}")
    print(f"   Horário Operacional: {inicio_op} - {limite_op}")
    print(f"   Horário Fechamento Forçado: {limite_op}")
    print("="*70 + "\n")
    
    results = []
    
    start_time = time.time()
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
        # CONFIGURAÇÃO DE HORÁRIO CENÁRIO C
        params.inicio_op = "10:10" 
        params.limite_op = "14:00"
        params.limite_fecha_op = "14:01"  # Fechar todas as posições após limite_op
        
        # Parâmetros MT5
        params.mult_tp = mult_tp_val
        params.lucro_min = lucro_min_val
        params.score_c_in = score_in
        params.score_v_in = score_in
        params.score_c_out = score_out
        params.score_v_out = score_out
        params.gm = gm
        
        # Loss diário fixo em -500 (R$ 500) - nunca exceder este limite
        params.loss_diario_real = 500.0
        
        # Desabilitar parâmetros extras do Python para fidelidade ao MT5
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
            iteration_elapsed = time.time() - iteration_start
            iteration_times.append(iteration_elapsed)
            
            print(f"   ✓ Lucro: R${metrics['Lucro_Liquido']:.2f} | PF: {metrics['Profit_Factor']:.2f} | Trades: {metrics['Trades']} | {iteration_elapsed:.1f}s")
            
        except Exception as e:
            # Restore stdout in case of error
            sys.stdout = old_stdout
            iteration_elapsed = time.time() - iteration_start
            iteration_times.append(iteration_elapsed)
            print(f"   ✗ ERRO: {e} ({iteration_elapsed:.1f}s)")
    
    # 4. Salvar
    if not results: 
        print("\n⚠️  NENHUM RESULTADO PARA SALVAR!")
        return
        
    df_results = pd.DataFrame(results)
    
    # Get date suffix from dataset
    date_suffix = get_last_date_suffix(tick_data_path)
    base_filename = f"scenario_c_lucro_{date_suffix}"
    output_file = os.path.join(base_path, "resultados", f"{base_filename}.csv")
    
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
            
            # Create description file
            desc_file = os.path.join(base_path, "resultados", f"{base_filename}.txt")
            desc_lines = [
                "=" * 80,
                "DESCRIÇÃO DA OTIMIZAÇÃO - SCENARIO C LUCRO",
                "=" * 80,
                f"Data/Hora de Execução: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                f"Última Data no Dataset: {date_suffix.replace('_', '/')}",
                "",
                "Estratégia: Maximizar Lucro Líquido (volume + frequência)",
                "",
                "Parâmetros Testados:",
                f"  • Mult_TP: {', '.join(map(str, mult_tps))}",
                f"  • Lucro_Min: {', '.join(map(str, lucros_min))} R$",
                f"  • Score_In: {', '.join(map(str, scores_in))}",
                f"  • Score_Out: {', '.join(map(str, scores_out))}",
                f"  • Grid_Mult: {', '.join(grid_multipliers)}",
                "",
                f"Total de Combinações: {total_combs}",
                f"Horário de Operação: 10:10 - 14:55",
                "",
                "=" * 80
            ]
            
            with open(desc_file, 'w', encoding='utf-8') as f:
                f.write('\n'.join(desc_lines))
            print(f"   📄 Descrição salva em: {desc_file}")
        else:
            print(f"\n❌ ERRO: Arquivo não foi criado em {output_file}")
    except Exception as e:
        print(f"\n❌ ERRO ao salvar arquivo: {e}")
        print(f"   Tentativa de salvar em: {output_file}")
    
    # Análise: Top 10 por Lucro
    df_sorted = df_results.sort_values('Lucro_Liquido', ascending=False)
    top_10 = df_sorted.head(10)
    
    print("\n" + "="*70)
    print("TOP 10 CONFIGURAÇÕES POR LUCRO LÍQUIDO")
    print("="*70)
    print(top_10[['Mult_TP', 'Lucro_Min', 'Score_In', 'Score_Out', 'Grid_Mult', 
                  'Lucro_Liquido', 'Profit_Factor', 'Trades']].to_string(index=False))
    
    # Melhor configuração
    best = df_results.loc[df_results['Lucro_Liquido'].idxmax()]
    
    print("\n" + "="*70)
    print("🏆 MELHOR CONFIGURAÇÃO PARA MAXIMIZAR LUCRO")
    print("="*70)
    print(f"Mult_TP: {best['Mult_TP']}")
    print(f"Lucro_Min: {best['Lucro_Min']} R$")
    print(f"Score_In: {best['Score_In']}")
    print(f"Score_Out: {best['Score_Out']}")
    print(f"Grid_Mult: {best['Grid_Mult']}")
    print(f"\n📊 RESULTADOS:")
    print(f"   Lucro Líquido: R$ {best['Lucro_Liquido']:.2f}")
    print(f"   Profit Factor: {best['Profit_Factor']:.2f}")
    print(f"   Trades: {best['Trades']}")
    print(f"   Win Rate: {best['Win_Rate']:.2f}%")
    print(f"   Lucro Médio/Trade: R$ {best['Avg_Profit']:.2f}")
    
    # Tempo de execução
    elapsed_time = time.time() - start_time
    hours = int(elapsed_time // 3600)
    minutes = int((elapsed_time % 3600) // 60)
    seconds = elapsed_time % 60
    
    # Estatísticas de tempo
    if iteration_times:
        avg_iter_time = sum(iteration_times) / len(iteration_times)
        min_iter_time = min(iteration_times)
        max_iter_time = max(iteration_times)
    
    print("\n" + "="*70)
    print(f"⏱️  TEMPO DE EXECUÇÃO TOTAL: {hours}h {minutes}m {seconds:.2f}s ({elapsed_time:.2f} segundos)")
    if iteration_times:
        print(f"   Tempo médio por iteração: {avg_iter_time:.2f}s")
        print(f"   Tempo mínimo: {min_iter_time:.2f}s | Tempo máximo: {max_iter_time:.2f}s")
    print("="*70)

if __name__ == "__main__":
    run_optimization_scenario_c_lucro()
