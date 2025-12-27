"""
Script Principal de Execução do Expert Advisor em Python

Para executar:
1. Do diretório pai: python -m expert_advisor_python.main
2. Do diretório pai: python run_backtest.py
3. Do diretório expert_advisor_python: python run.py
"""

import sys
import os
import importlib.util

# Configurar path
_script_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_script_dir)

# Adicionar ao path
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)
if _script_dir not in sys.path:
    sys.path.insert(0, _script_dir)

# Criar estrutura de pacote para imports relativos funcionarem
import types

# Criar pacote expert_advisor_python
pkg = None
if 'expert_advisor_python' not in sys.modules:
    pkg = types.ModuleType('expert_advisor_python')
    pkg.__path__ = [_script_dir]
    pkg.__file__ = os.path.join(_script_dir, '__init__.py')
    sys.modules['expert_advisor_python'] = pkg
else:
    pkg = sys.modules['expert_advisor_python']

# Criar submódulos
if pkg is not None:
    for submodule_name in ['config', 'data', 'strategy', 'simulation']:
        full_name = f'expert_advisor_python.{submodule_name}'
        if full_name not in sys.modules:
            submodule = types.ModuleType(full_name)
            submodule.__path__ = [os.path.join(_script_dir, submodule_name)]
            submodule.__file__ = os.path.join(_script_dir, submodule_name, '__init__.py')
            sys.modules[full_name] = submodule
            setattr(pkg, submodule_name, submodule)

# Importar módulos
try:
    from expert_advisor_python.config.parameters import EAParameters
    from expert_advisor_python.simulation.backtest_engine import BacktestEngine
    from expert_advisor_python.simulation.performance_analyzer import PerformanceAnalyzer, ComparisonAnalyzer
except ImportError as e:
    # Se falhar, provavelmente está sendo executado diretamente
    print("="*70)
    print("ERRO: Não é possível executar main.py diretamente!")
    print("="*70)
    print("\nPor favor, execute de uma das seguintes formas:\n")
    print("1. Do diretório pai (EA_GLOBAL):")
    print("   python -m expert_advisor_python.main")
    print("\n2. Do diretório pai usando o script wrapper:")
    print("   python run_backtest.py")
    print("\n3. Do diretório expert_advisor_python:")
    print("   python run.py")
    print("\n" + "="*70)
    print(f"Erro detalhado: {e}")
    sys.exit(1)


def main():
    """Função principal"""
    
    print("="*60)
    print("EXPERT ADVISOR - SIMULAÇÃO EM PYTHON")
    print("="*60)
    print()
    
    # Configurar caminhos
    # Quando executado diretamente, __file__ está em expert_advisor_python/main.py
    # Quando executado como módulo, também está em expert_advisor_python/main.py
    # Então precisamos subir 2 níveis para chegar ao diretório raiz
    script_path = os.path.abspath(__file__)
    base_path = os.path.dirname(os.path.dirname(script_path))
    
    metalogs_path = os.path.join(base_path, "metalogs")
    print(f"Diretório base: {base_path}")
    print(f"Procurando metadados em: {metalogs_path}")
    
    # Verificar se há CSVs no diretório metalogs
    import glob
    csv_files = glob.glob(os.path.join(metalogs_path, "*.csv"))
    print(f"Arquivos CSV encontrados em metalogs: {len(csv_files)}")
    if len(csv_files) > 0:
        print("   Exemplos:")
        for f in csv_files[:5]:
            print(f"   - {os.path.basename(f)}")
    
    tick_data_path = os.path.join(metalogs_path, "OHLC.csv")
    
    if not os.path.exists(tick_data_path):
        print(f"ERRO: Arquivo de dados não encontrado: {tick_data_path}")
        return
    
    # Criar parâmetros
    params = EAParameters()
    
    # Criar engine de backtest
    engine = BacktestEngine(
        tick_data_path=tick_data_path,
        params=params,
        indicator_base_path=metalogs_path
    )
    
    # Executar backtest
    print("\nIniciando backtest...\n")
    results = engine.run()
    
    # Analisar resultados
    analyzer = PerformanceAnalyzer(results)
    metrics = analyzer.calculate_metrics()
    report = analyzer.generate_report()
    
    print(report)
    
    # Salvar resultados
    output_file = os.path.join(base_path, "backtest_results.csv")
    if results.get('trades'):
        import pandas as pd
        trades_df = pd.DataFrame(results['trades'])
        trades_df.to_csv(output_file, index=False)
        print(f"\nResultados salvos em: {output_file}")
    
    # Comparação com MT5 (se houver dados)
    # comparison = ComparisonAnalyzer(results, mt5_results=None)
    # comparison_report = comparison.generate_comparison_report()
    # print(comparison_report)
    
    return results


if __name__ == "__main__":
    try:
        results = main()
        print("\nBacktest concluído com sucesso!")
    except Exception as e:
        print(f"\nERRO durante execução: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

