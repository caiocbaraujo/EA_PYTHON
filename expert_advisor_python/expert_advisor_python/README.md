# Expert Advisor Python

Implementação completa do Expert Advisor em Python para simulação e análise.

## Estrutura do Projeto

```
expert_advisor_python/
├── config/
│   └── parameters.py          # Parâmetros configuráveis do EA
├── data/
│   ├── loader.py              # Carregamento de dados CSV
│   ├── tick_processor.py      # Processamento de ticks em candles
│   └── indicator_calculator.py # Cálculo de indicadores
├── strategy/
│   ├── signal_generator.py    # Geração de sinais (equivalente OnTimer)
│   ├── grid_manager.py        # Gerenciamento de grid trading
│   ├── position_manager.py    # Gerenciamento de posições
│   └── exit_conditions.py     # Condições de saída
├── simulation/
│   ├── backtest_engine.py      # Motor de backtesting
│   ├── order_simulator.py     # Simulação de ordens
│   └── performance_analyzer.py # Análise de performance
└── main.py                    # Script principal
```

## Requisitos

```bash
pip install pandas numpy
```

## Uso

### Execução Básica

```python
from expert_advisor_python.main import main
results = main()
```

### Execução Customizada

```python
from config.parameters import EAParameters
from simulation.backtest_engine import BacktestEngine

# Configurar parâmetros
params = EAParameters()
params.meta_diaria_real = 100.0
params.score_c_in = 40.0

# Criar engine
engine = BacktestEngine("dados.csv", params)

# Executar backtest
results = engine.run(start_date="2025-11-25", end_date="2025-11-28")
```

## Resultados

O backtest retorna um dicionário com:
- `total_trades`: Número total de trades
- `total_profit`: Lucro total em reais
- `win_rate`: Taxa de acerto (%)
- `avg_profit`: Lucro médio por trade
- `trades`: Lista detalhada de todos os trades
- `logs`: Logs de eventos (sinais, execuções, etc.)

## Comparação com MT5

Para comparar com resultados do MT5, use o `ComparisonAnalyzer`:

```python
from simulation.performance_analyzer import ComparisonAnalyzer

comparison = ComparisonAnalyzer(python_results, mt5_results)
report = comparison.generate_comparison_report()
print(report)
```

## Notas Importantes

1. **Cálculo de Scores**: As funções de cálculo de scores são aproximações. Para maior precisão, use os CSVs históricos quando disponíveis.

2. **Dados de Indicadores**: O sistema tenta carregar indicadores dos CSVs externos. Se não disponíveis, usa valores padrão.

3. **Performance**: Para grandes volumes de dados, considere processar apenas candles (não todos os ticks).

4. **Validação**: Compare sempre os resultados com execuções reais do MT5 para validar a implementação.

