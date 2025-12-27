# Filtro de Metadados - Documentação

## Implementação

O sistema agora filtra automaticamente os dados de backtest para usar apenas os dias que têm metadados completos disponíveis.

## Funcionalidades Adicionadas

### 1. Detecção Automática de Datas Disponíveis

O `IndicatorLoader` agora possui dois métodos:

- `get_available_dates()`: Retorna todas as datas que têm pelo menos um tipo de metadado
- `get_common_available_dates()`: Retorna apenas datas que têm **TODOS** os metadados:
  - DADOS_RADAR_IBOV_*.csv
  - DADOS_DI_QUANT_*.csv
  - DADOS_VOLVOL_*.csv
  - EA_GLOBAL_*.csv

### 2. Filtragem Automática de Dados

Durante a inicialização (`initialize()`), o sistema:

1. **Detecta datas com metadados**: Verifica quais datas têm todos os CSVs necessários
2. **Filtra dados de tick**: Remove ticks de datas sem metadados
3. **Valida coerência**: Garante que há interseção entre datas de ticks e metadados
4. **Informa o usuário**: Mostra detalhes sobre o período do backtest

### 3. Validação Durante Execução

Durante o backtest (`run()`), o sistema:

- Verifica se há metadados disponíveis para cada candle antes de processar sinais
- Processa sinais apenas quando metadados estão disponíveis
- Continua processando execuções de ordens e saídas mesmo sem metadados (para fechar posições abertas)

## Saída Informativa

O sistema agora mostra:

```
======================================================================
INICIALIZANDO BACKTEST
======================================================================

1. Verificando metadados disponíveis...
   Datas com metadados disponíveis: 1
   - 2025-11-27

2. Carregando dados de ticks...
   Total de ticks carregados: 4,273,012

3. Filtrando dados para datas com metadados...
   Datas disponíveis nos dados de tick: X
   Datas válidas (tick + metadados): 1
   - 2025-11-27
   Ticks após filtro: X

4. Processando ticks em candles...
   Candles criados: X candles de 1 minuto

5. Período do backtest:
   Início: 2025-11-27 HH:MM:SS
   Fim: 2025-11-27 HH:MM:SS
   Duração: 0 dia(s) e X hora(s)

======================================================================
INICIANDO BACKTEST COM X CANDLES
======================================================================
```

## Benefícios

1. **Precisão**: Garante que apenas dados com metadados completos sejam usados
2. **Transparência**: Usuário sabe exatamente qual período está sendo testado
3. **Robustez**: Evita erros por falta de metadados
4. **Eficiência**: Não processa dados desnecessários

## Exemplo de Uso

```python
from expert_advisor_python.config.parameters import EAParameters
from expert_advisor_python.simulation.backtest_engine import BacktestEngine

params = EAParameters()
engine = BacktestEngine("dados.csv", params, indicator_base_path=".")

# O sistema automaticamente filtra para datas com metadados
results = engine.run()
```

## Tratamento de Erros

- Se nenhum metadado for encontrado: Erro informativo
- Se não houver interseção entre ticks e metadados: Erro informativo listando datas disponíveis
- Se após filtros não houver candles: Erro informativo

