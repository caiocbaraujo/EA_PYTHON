"""
Exemplo de uso do Expert Advisor em Python
"""

import os
import sys

# Adicionar o diretório pai ao path para importar módulos
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.parameters import EAParameters
from simulation.backtest_engine import BacktestEngine
from simulation.performance_analyzer import PerformanceAnalyzer


def exemplo_basico():
    """Exemplo básico de execução"""
    
    # Configurar caminhos
    base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    metalogs_path = os.path.join(base_path, "metalogs")
    
    # Priorizar OHLC.csv em metalogs, depois tempdata.csv como fallback
    tick_data_path = os.path.join(metalogs_path, "OHLC.csv")
    if not os.path.exists(tick_data_path):
        tick_data_path = os.path.join(base_path, "tempdata.csv")
    
    if not os.path.exists(tick_data_path):
        print(f"Arquivo não encontrado: {tick_data_path}")
        print("Por favor, certifique-se de que o arquivo existe.")
        return
    
    # Criar parâmetros padrão
    params = EAParameters()
    
    # Ajustar parâmetros se necessário
    params.meta_diaria_real = 60.0
    params.loss_diario_real = 350.0
    params.score_c_in = 35.0
    params.score_v_in = 35.0
    
    # Usar metalogs_path se existir, senão base_path
    indicator_path = metalogs_path if os.path.exists(metalogs_path) else base_path
    
    # Criar engine
    engine = BacktestEngine(
        tick_data_path=tick_data_path,
        params=params,
        indicator_base_path=indicator_path
    )
    
    # Executar backtest
    print("Executando backtest...")
    results = engine.run()
    
    # Analisar resultados
    analyzer = PerformanceAnalyzer(results)
    report = analyzer.generate_report()
    print(report)
    
    return results


def exemplo_customizado():
    """Exemplo com parâmetros customizados"""
    
    base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    metalogs_path = os.path.join(base_path, "metalogs")
    
    # Priorizar OHLC.csv em metalogs, depois tempdata.csv como fallback
    tick_data_path = os.path.join(metalogs_path, "OHLC.csv")
    if not os.path.exists(tick_data_path):
        tick_data_path = os.path.join(base_path, "tempdata.csv")
    
    # Criar parâmetros customizados
    params = EAParameters()
    
    # Ajustes de risco
    params.meta_diaria_real = 100.0
    params.loss_diario_real = 500.0
    
    # Ajustes de entrada
    params.score_c_in = 40.0
    params.score_v_in = 40.0
    params.rank_topo = 85.0
    params.rank_fundo = 15.0
    
    # Ajustes de grid
    params.gm = 'X15_GRID'
    params.mult_tp = 1.2
    
    # Usar metalogs_path se existir, senão base_path
    indicator_path = metalogs_path if os.path.exists(metalogs_path) else base_path
    
    # Criar e executar
    engine = BacktestEngine(tick_data_path, params, indicator_path)
    results = engine.run()
    
    # Mostrar resultados
    analyzer = PerformanceAnalyzer(results)
    print(analyzer.generate_report())
    
    return results


if __name__ == "__main__":
    print("="*60)
    print("EXEMPLO DE USO - EXPERT ADVISOR PYTHON")
    print("="*60)
    print()
    
    # Executar exemplo básico
    try:
        results = exemplo_basico()
        print("\n✓ Exemplo executado com sucesso!")
    except Exception as e:
        print(f"\n✗ Erro durante execução: {e}")
        import traceback
        traceback.print_exc()

