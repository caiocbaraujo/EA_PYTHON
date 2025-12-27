# Guia de Uso - Expert Advisor Python

Este guia fornece instruções para instalar os requisitos e executar os scripts de otimização, análise de distribuição de scores, predição com XGBoost, avaliação de backtest e comparação com MetaTrader 5.

## 📋 Índice

1. [Instalação de Requisitos](#instalação-de-requisitos)
2. [Otimizações - Cenário C](#otimizações---cenário-c)
3. [Análise de Distribuição de Scores](#análise-de-distribuição-de-scores)
4. [Predição de Preços com XGBoost](#predição-de-preços-com-xgboost)
5. [Avaliação de Backtest](#avaliação-de-backtest)
6. [Comparação Backtest vs MetaTrader 5](#comparação-backtest-vs-metatrader-5)

---

## 🔧 Instalação de Requisitos

### Pré-requisitos

- Python 3.8 ou superior
- pip (gerenciador de pacotes Python)

### Instalação

Execute o seguinte comando no terminal para instalar todas as dependências necessárias:

```bash
pip install pandas>=1.5.0 numpy>=1.23.0 scipy>=1.9.0 matplotlib>=3.5.0 seaborn>=0.12.0 xgboost>=1.7.0 scikit-learn>=1.1.0 joblib>=1.2.0
```

Ou, se você tiver um arquivo `requirements.txt` atualizado:

```bash
pip install -r requirements.txt
```

### Verificação da Instalação

Para verificar se todas as bibliotecas foram instaladas corretamente:

```bash
python -c "import pandas, numpy, scipy, matplotlib, seaborn, xgboost, sklearn, joblib; print('✓ Todas as dependências instaladas com sucesso!')"
```

---

## 🎯 Otimizações - Cenário C

O Cenário C refere-se ao período de operação das **10:30 às 15:00**. Existem três scripts de otimização disponíveis:

### 1. Otimização Cenário C - Eficiência

Maximiza o **Profit Factor (PF)** - foco em eficiência operacional.

**Comando:**
```bash
python -m expert_advisor_python.optimization_runner_scenario_c_efficiency
```

**Saída:**
- Arquivo CSV salvo em: `resultados/otimizacao_cenario_c_efficiency.csv`
- Top 10 configurações por eficiência (Profit Factor)
- Melhor configuração identificada
- Tempo de execução

**Parâmetros Otimizados:**
- `mult_tp`: Multiplicador de Take Profit
- `lucro_min`: Lucro mínimo em R$
- `score_in`: Score de entrada (score_c_in e score_v_in)
- `gm`: Grid Multiplier (X10_GRID, X12_GRID, X15_GRID)

---

### 2. Otimização Cenário C - Lucro

Maximiza o **Lucro Líquido** - foco em retorno absoluto.

**Comando:**
```bash
python -m expert_advisor_python.optimization_runner_scenario_c_lucro
```

**Saída:**
- Arquivo CSV salvo em: `resultados/otimizacao_cenario_c_lucro.csv`
- Top 10 configurações por lucro líquido
- Melhor configuração identificada
- Tempo de execução

**Parâmetros Otimizados:**
- `mult_tp`: Multiplicador de Take Profit
- `lucro_min`: Lucro mínimo em R$
- `score_in`: Score de entrada (score_c_in e score_v_in)
- `gm`: Grid Multiplier (X10_GRID, X12_GRID, X15_GRID)

---

### 3. Otimização Cenário C - Quick (Rápida)

Versão rápida para testes rápidos com menos combinações.

**Comando:**
```bash
python -m expert_advisor_python.optimization_runner_scenario_c_quick
```

**Saída:**
- Arquivo CSV salvo em: `resultados/otimizacao_cenario_c_resultados.csv`
- Resultados resumidos
- Tempo de execução reduzido

**Observação:** Este script usa menos combinações de parâmetros para execução mais rápida, ideal para testes iniciais.

---

### 📊 Estrutura dos Resultados

Todos os scripts de otimização geram arquivos CSV com as seguintes colunas:

- `Mult_TP`: Multiplicador de Take Profit
- `Lucro_Min`: Lucro mínimo em R$
- `Score_In`: Score de entrada
- `Grid_Mult`: Grid Multiplier utilizado
- `Lucro_Liquido`: Lucro líquido total em R$
- `Trades`: Número total de trades executados
- `Win_Rate`: Taxa de acerto (%)
- `Avg_Profit`: Lucro médio por trade em R$
- `Profit_Factor`: Fator de lucro (PF)

---

## 📈 Análise de Distribuição de Scores

Analisa a distribuição dos scores de entrada (`Score_Alta` e `Score_Baixa`) dos arquivos EA_GLOBAL e ajusta múltiplas distribuições estatísticas usando Máxima Verossimilhança.

**Comando:**
```bash
python -m expert_advisor_python.score_distribution_analyzer
```

**Saída:**

1. **Gráficos Gerados** (na pasta `results/`):
   - `score_distribution_fits.png`: Gráficos individuais de cada distribuição ajustada
   - `score_distribution_best_fit.png`: Gráfico destacando a melhor distribuição
   - `score_distribution_comparison.png`: Comparação de todas as distribuições sobrepostas

2. **Relatório de Texto**:
   - `score_distribution_report.txt`: Relatório detalhado com:
     - Estatísticas descritivas dos dados
     - Parâmetros de máxima verossimilhança para cada distribuição
     - AIC, BIC e Log-Likelihood
     - Identificação da melhor distribuição

**Distribuições Ajustadas:**
- Normal
- Log-Normal
- Gamma
- Beta
- Beta Prime
- Weibull
- Exponential
- Lomax
- **GMOL** (Generalized Marshall-Olkin Lomax)

**Métricas de Seleção:**
- **AIC** (Akaike Information Criterion): Menor valor indica melhor ajuste
- **BIC** (Bayesian Information Criterion): Menor valor indica melhor ajuste
- **Log-Likelihood**: Maior valor indica melhor ajuste

---

## 🤖 Predição de Preços com XGBoost

Treina modelos de Machine Learning (XGBoost) para predizer preços futuros e direção de movimento dos preços.

**Comando:**
```bash
python -m expert_advisor_python.xgboost_price_predictor
```

**Funcionalidades:**

1. **Carregamento de Dados:**
   - Carrega dados OHLC de `metalogs/OHLC.csv`
   - Carrega metadados de `metalogs/`:
     - `EA_GLOBAL_*.csv`
     - `DADOS_RADAR_IBOV_*.csv`
     - `DADOS_DI_QUANT_*.csv`
     - `DADOS_VOLVOL_*.csv`

2. **Feature Engineering:**
   - Indicadores técnicos (SMA, RSI, MACD, Bollinger Bands, ATR)
   - Features de lag (valores passados)
   - Limpeza de features com muitos valores faltantes

3. **Modelos Treinados:**
   - **Regressão**: Prediz retorno percentual futuro (5 candles à frente)
   - **Classificação**: Prediz direção do movimento (alta/baixa)

4. **Saída:**

   **Modelos Salvos** (na pasta `models/`):
   - `xgboost_regression_model.pkl`: Modelo de regressão
   - `xgboost_classification_model.pkl`: Modelo de classificação
   - `feature_scaler.pkl`: Scaler para normalização de features
   - `feature_columns.pkl`: Lista de colunas de features

   **Resultados** (na pasta `results/`):
   - `predictions.csv`: Predições no conjunto de teste
   - `model_evaluation_report.txt`: Relatório de avaliação dos modelos
   - `feature_importance_plots.png`: Gráficos de importância das features
   - `evaluation_plots.png`: Gráficos de avaliação (scatter plots, confusion matrix)

**Métricas de Avaliação:**

**Regressão:**
- MAE (Mean Absolute Error)
- RMSE (Root Mean Squared Error)
- MAPE (Mean Absolute Percentage Error)
- R² Score

**Classificação:**
- Accuracy
- Precision
- Recall
- F1-Score
- ROC-AUC
- Confusion Matrix

**Horizonte de Predição:**
- Por padrão, prediz **5 candles à frente**
- Pode ser ajustado modificando `PREDICTION_HORIZON` no código

---

## 📁 Estrutura de Diretórios Esperada

```
EA_GLOBAL/
├── expert_advisor_python/
│   ├── optimization_runner_scenario_c_efficiency.py
│   ├── optimization_runner_scenario_c_lucro.py
│   ├── optimization_runner_scenario_c_quick.py
│   ├── score_distribution_analyzer.py
│   ├── xgboost_price_predictor.py
│   ├── backtest_evaluator.py
│   ├── utils/
│   │   └── compare_backtest_mt5.py
│   └── requirements.txt
├── metalogs/
│   ├── OHLC.csv
│   ├── EA_GLOBAL_*.csv
│   ├── DADOS_RADAR_IBOV_*.csv
│   ├── DADOS_DI_QUANT_*.csv
│   └── DADOS_VOLVOL_*.csv
├── fernandes-data/ (opcional, para comparação MT5)
│   └── OrdensMercadoX12_Scorein35_scoreout15/
│       ├── EA_posicoes.csv
│       ├── EA_transacoes.csv
│       └── EA_ordens.csv
└── resultados/
    ├── backtest_evaluation/ (resultados do backtest evaluator)
    ├── comparison/ (resultados da comparação MT5)
    └── (outros arquivos CSV e relatórios serão salvos aqui)
```

---

## ⚠️ Observações Importantes

1. **Dados Necessários:**
   - Todos os scripts requerem que a pasta `metalogs/` exista e contenha os arquivos CSV necessários
   - O arquivo `OHLC.csv` é obrigatório para otimizações e XGBoost
   - Os arquivos de metadados (`EA_GLOBAL_*.csv`, etc.) são necessários para análises completas

2. **Tempo de Execução:**
   - **Otimizações**: Podem levar de minutos a horas dependendo do número de combinações
   - **Score Distribution Analyzer**: Geralmente leva alguns segundos a minutos
   - **XGBoost**: Pode levar alguns minutos dependendo do tamanho dos dados

3. **Recursos Computacionais:**
   - Otimizações são computacionalmente intensivas
   - XGBoost requer memória suficiente para carregar todos os dados
   - Recomenda-se executar em máquinas com pelo menos 8GB de RAM

4. **Ambiente Virtual (Recomendado):**
   É recomendado usar um ambiente virtual Python para isolar as dependências:

   ```bash
   # Criar ambiente virtual
   python -m venv venv
   
   # Ativar ambiente virtual
   # Windows:
   venv\Scripts\activate
   # Linux/Mac:
   source venv/bin/activate
   
   # Instalar dependências
   pip install -r requirements.txt
   ```

---

## 🆘 Solução de Problemas

### Erro: "ModuleNotFoundError"
**Solução:** Instale as dependências faltantes usando `pip install <nome_do_modulo>`

### Erro: "FileNotFoundError: Could not find metalogs folder"
**Solução:** Certifique-se de que a pasta `metalogs/` existe no diretório correto (mesmo nível que `expert_advisor_python/`)

### Erro: "No EA_GLOBAL_*.csv files found"
**Solução:** Verifique se os arquivos CSV de metadados estão na pasta `metalogs/`

### Otimização muito lenta
**Solução:** Use `optimization_runner_scenario_c_quick.py` para testes rápidos ou reduza os ranges de parâmetros no código

---

## 📞 Suporte

Para problemas ou dúvidas sobre a execução dos scripts, verifique:
1. Se todos os requisitos foram instalados corretamente
2. Se a estrutura de diretórios está correta
3. Se os arquivos de dados estão no formato esperado
4. Os logs de erro no console para identificar problemas específicos

---

---

## 🔍 Avaliação de Backtest

Executa um backtest completo com parâmetros especificados e gera relatórios detalhados de performance, incluindo análises por dia/hora, curva de equity, distribuição de lucros e métricas de risco.

**Comando:**
```bash
python -m expert_advisor_python.backtest_evaluator [opções]
```

### Opções Disponíveis

**Carregar parâmetros de CSV de otimização:**
```bash
python -m expert_advisor_python.backtest_evaluator --csv resultados/otimizacao.csv --row best_profit
```

**Usar parâmetros específicos:**
```bash
python -m expert_advisor_python.backtest_evaluator \
  --mult_tp 0.8 \
  --lucro_min 10.0 \
  --score_in 25.0 \
  --score_out 15.0 \
  --gm X12_GRID \
  --inicio_op 09:00 \
  --limite_op 17:30 \
  --output resultados/backtest_evaluation
```

### Parâmetros

- `--csv`: Caminho para arquivo CSV com resultados de otimização
- `--row`: Linha a usar no CSV (`best_profit`, `best_pf`, índice numérico, ou `-1` para última linha)
- `--mult_tp`: Multiplicador de Take Profit (float)
- `--lucro_min`: Lucro mínimo em R$ (float)
- `--score_in`: Score de entrada para compra e venda (float)
- `--score_out`: Score de saída para compra e venda (float)
- `--gm`: Grid Multiplier (`X10_GRID`, `X12_GRID`, `X15_GRID`, `X20_GRID`)
- `--inicio_op`: Hora de início operacional (formato `HH:MM`, padrão: `09:00`)
- `--limite_op`: Hora de fim operacional (formato `HH:MM`, padrão: `17:30`)
- `--output`: Diretório de saída (padrão: `resultados/backtest_evaluation`)

### Saída

O script gera os seguintes arquivos no diretório de saída:

1. **Relatório de Texto:**
   - `backtest_evaluation_report.txt`: Relatório completo com:
     - Parâmetros utilizados
     - Métricas de performance (trades, win rate, profit factor, Sharpe ratio, drawdown)
     - Análise diária (melhor/pior dia, lucro médio, runner-up statistics)
     - Análise horária (melhor/pior hora)

2. **Arquivos CSV:**
   - `all_trades_detailed.csv`: Todos os trades com detalhes completos
   - `pl_analysis_daily.csv`: Análise de P/L por dia
   - `pl_analysis_hourly.csv`: Análise de P/L por hora
   - `pl_analysis_by_position_type.csv`: Análise por tipo de posição (COMPRA/VENDA)

3. **Gráficos:**
   - `equity_curve.png`: Curva de equity e drawdown
   - `profit_distribution.png`: Distribuição de lucros (histograma e box plot)
   - `daily_pl_analysis.png`: Análise diária (barras de P/L, curva acumulada, runner-up)
   - `hourly_performance.png`: Performance por hora do dia

### Métricas Calculadas

- Total de trades e win rate
- Lucro total, bruto e perda bruta
- Profit Factor
- Média de lucro por trade, win e loss
- Maior win e maior loss
- Máximo de vitórias/derrotas consecutivas
- Duração média e mediana dos trades
- Maximum Drawdown (absoluto e percentual)
- Recovery Factor
- Sharpe Ratio
- Estatísticas de Runner Up (máximo lucro por dia)

### Exemplos de Uso

**Exemplo 1: Usar melhor configuração de otimização por lucro**
```bash
python -m expert_advisor_python.backtest_evaluator \
  --csv resultados/otimizacao_cenario_c_lucro.csv \
  --row best_profit \
  --output resultados/avaliacao_melhor_lucro
```

**Exemplo 2: Usar melhor configuração por profit factor**
```bash
python -m expert_advisor_python.backtest_evaluator \
  --csv resultados/otimizacao_cenario_c_efficiency.csv \
  --row best_pf \
  --output resultados/avaliacao_melhor_pf
```

**Exemplo 3: Testar configuração específica**
```bash
python -m expert_advisor_python.backtest_evaluator \
  --mult_tp 0.6 \
  --lucro_min 15.0 \
  --score_in 30.0 \
  --score_out 20.0 \
  --gm X15_GRID \
  --inicio_op 10:00 \
  --limite_op 16:00
```

---

## 🔄 Comparação Backtest vs MetaTrader 5

Compara os resultados do backtest engine com as ordens executadas no MetaTrader 5, identificando discrepâncias em timings, preços, volumes, P/L e lógica de agrupamento de trades.

**Comando:**
```bash
python -m expert_advisor_python.utils.compare_backtest_mt5 \
  --mt5-posicoes <caminho_EA_posicoes.csv> \
  --mt5-transacoes <caminho_EA_transacoes.csv> \
  --backtest-trades <caminho_all_trades_detailed.csv> \
  --output <diretorio_saida>
```

### Parâmetros Obrigatórios

- `--mt5-posicoes`: Caminho para `EA_posicoes.csv` exportado do MT5
- `--mt5-transacoes`: Caminho para `EA_transacoes.csv` exportado do MT5
- `--backtest-trades`: Caminho para `all_trades_detailed.csv` gerado pelo backtest evaluator
- `--output`: Diretório onde os relatórios serão salvos (padrão: `resultados/comparison`)

### Exemplo de Uso

```bash
python -m expert_advisor_python.utils.compare_backtest_mt5 \
  --mt5-posicoes fernandes-data/OrdensMercadoX12_Scorein35_scoreout15/EA_posicoes.csv \
  --mt5-transacoes fernandes-data/OrdensMercadoX12_Scorein35_scoreout15/EA_transacoes.csv \
  --backtest-trades resultados/fernandes/all_trades_detailed.csv \
  --output resultados/fernandes/comparison
```

### Saída

O script gera os seguintes arquivos:

1. **Relatório de Texto:**
   - `comparison_report.txt`: Relatório completo com:
     - Métricas agregadas (trades, P/L, win rate, profit factor)
     - Estatísticas de matching trade-a-trade
     - Análise de discrepâncias por tipo
     - Análise de agrupamento (como backtest agrupa posições do MT5)
     - Análise de grid orders
     - Análise de Stop Loss / Take Profit

2. **Arquivos CSV:**
   - `trade_matching.csv`: Matches encontrados entre backtest e MT5 com diferenças detalhadas
   - `discrepancies.csv`: Lista detalhada de todas as discrepâncias identificadas
   - `unmatched_backtest.csv`: Trades do backtest sem correspondente no MT5
   - `unmatched_mt5.csv`: Posições do MT5 sem correspondente no backtest

### Tipos de Discrepâncias Identificadas

1. **TRADE_FALTANTE**: Posições no MT5 sem correspondente no backtest
2. **TRADE_EXTRA**: Trades no backtest sem correspondente no MT5
3. **TIMING_DIFF**: Diferenças de timing (entry/exit times) > 2 minutos
4. **PRICE_DIFF**: Diferenças de preço (entry/exit prices) > 5 pontos
5. **VOLUME_DIFF**: Diferenças de volume
6. **PROFIT_DIFF**: Diferenças de P/L > 1%

### Análises Realizadas

**Comparação Agregada:**
- Total de trades/posições
- Lucro total e diferença percentual
- Win rate e profit factor
- Comparação de todas as métricas principais

**Comparação Temporal:**
- Agrupamento por dia
- Comparação de lucro diário
- Comparação de número de trades por dia

**Matching Trade-a-Trade:**
- Algoritmo de matching com critérios de proximidade:
  - Proximidade temporal (entry_time ± 5 minutos)
  - Proximidade de preço de entrada (± 10 pontos)
  - Tipo (buy/sell)
  - Volume similar
- Para cada match, compara entry/exit times, prices, volume e profit

**Análise de Transações Individuais:**
- Total de transações do MT5
- Entradas vs saídas
- Análise por tipo (buy/sell)

**Análise de Casos Específicos:**
- Top 5 maiores discrepâncias de P/L
- Análise de grid orders (posições com volume > 1)
- Análise de execuções de Stop Loss / Take Profit
- Análise de agrupamento (razão de posições MT5 vs trades backtest)

### Interpretação dos Resultados

- **Razão de agrupamento**: Se > 1.0, indica que o backtest agrupa múltiplas posições do MT5 em uma única posição
- **Matches baixos**: Pode indicar diferenças na lógica de agrupamento ou timing
- **Discrepâncias de P/L**: Podem indicar diferenças no cálculo de preço médio ou na execução de ordens
- **Trades faltantes/extras**: Podem indicar diferenças na lógica de entrada/saída

### Quando Usar

Use este script para:
- Validar se o backtest engine está replicando corretamente a lógica do MT5
- Identificar discrepâncias sistemáticas
- Entender como o backtest agrupa posições vs MT5
- Depurar problemas de sincronização ou cálculo

---

**Última atualização:** Dezembro 2025
