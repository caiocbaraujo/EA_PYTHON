# Guia de Uso - Backtest Evaluator

Este guia explica como utilizar o `backtest_evaluator.py` para realizar análises detalhadas de backtest com parâmetros otimizados.

## 📋 Visão Geral

O **Backtest Evaluator** é uma ferramenta que permite:
- Executar backtest com parâmetros otimizados (carregados de CSV ou especificados manualmente)
- Gerar análises detalhadas de todos os trades executados
- Criar relatórios de P/L por dia, hora e tipo de posição
- Visualizar curva de equity, drawdown e distribuição de lucros
- Obter métricas completas de performance

### Parâmetros Suportados

O evaluator suporta todos os parâmetros do sistema de otimização:
- **mult_tp**: Multiplicador de Take Profit
- **lucro_min**: Lucro mínimo em R$
- **score_c_in / score_v_in**: Thresholds de score para entrada (compra/venda)
- **score_c_out / score_v_out**: Thresholds de score para saída (compra/venda) - **NOVO**
- **gm**: Grid Multiplier (X10_GRID, X12_GRID, X15_GRID, X20_GRID)
- **inicio_op / limite_op**: Horários de trading (formato HH:MM)

---

## 🚀 Uso Básico

### Opção 1: Usar Parâmetros de um CSV de Otimização

**Usar o melhor resultado por lucro:**
```bash
python -m expert_advisor_python.backtest_evaluator --csv resultados/otimizacao_cenario_c_resultados.csv --row best_profit
```

**Usar o melhor resultado por Profit Factor:**
```bash
python -m expert_advisor_python.backtest_evaluator --csv resultados/otimizacao_cenario_c_resultados.csv --row best_pf
```

**Usar uma linha específica do CSV (ex: linha 5):**
```bash
python -m expert_advisor_python.backtest_evaluator --csv resultados/otimizacao_cenario_c_resultados.csv --row 5
```

**Usar a última linha do CSV:**
```bash
python -m expert_advisor_python.backtest_evaluator --csv resultados/otimizacao_cenario_c_resultados.csv --row -1
```

### Opção 2: Especificar Parâmetros Manualmente

```bash
python -m expert_advisor_python.backtest_evaluator \
    --mult_tp 1.0 \
    --lucro_min 10.0 \
    --score_in 25.0 \
    --score_out 15.0 \
    --gm X15_GRID \
    --inicio_op 10:30 \
    --limite_op 15:00
```

### Opção 3: Especificar Diretório de Saída Customizado

```bash
python -m expert_advisor_python.backtest_evaluator \
    --csv resultados/otimizacao_cenario_c_resultados.csv \
    --row best_profit \
    --output resultados/minha_analise_personalizada
```

---

## 📊 Arquivos Gerados

Todos os arquivos são salvos em `resultados/backtest_evaluation/` (ou no diretório especificado com `--output`):

### Arquivos CSV

1. **`all_trades_detailed.csv`**
   - Todos os trades executados com detalhes completos
   - Colunas: entry_time, exit_time, entry_price, exit_price, type, profit, duration_minutes, entry_date, entry_hour, entry_day_of_week, cumulative_profit

2. **`pl_analysis_daily.csv`**
   - Análise de P/L por dia de trading
   - Colunas: date, daily_profit, daily_trades, avg_profit_per_trade, cumulative_profit

3. **`pl_analysis_hourly.csv`**
   - Análise de P/L por hora do dia
   - Colunas: hour, hourly_profit, hourly_trades, avg_profit_per_trade

4. **`pl_analysis_by_position_type.csv`**
   - Análise separada por tipo de posição (COMPRA/VENDA)
   - Colunas: position_type, total_profit, trade_count, avg_profit

### Gráficos PNG

5. **`equity_curve.png`**
   - Curva de equity ao longo do tempo
   - Gráfico de drawdown

6. **`profit_distribution.png`**
   - Histograma de distribuição de lucros/prejuízos
   - Box plot de lucros

7. **`daily_pl_analysis.png`**
   - Gráfico de barras de P/L diário
   - Curva de lucro acumulado

8. **`hourly_performance.png`**
   - Lucro por hora do dia
   - Número de trades por hora

### Relatório Textual

9. **`backtest_evaluation_report.txt`**
   - Relatório completo em texto com todas as métricas
   - Parâmetros utilizados (incluindo score_out)
   - Resumo de performance diária e horária

---

## 📈 Métricas Calculadas

O relatório inclui as seguintes métricas:

### Métricas Básicas
- Total de Trades
- Trades Vencedores vs Perdedores
- Taxa de Acerto (Win Rate)
- Lucro Total

### Métricas de Lucro
- Lucro Bruto vs Prejuízo Bruto
- Profit Factor
- Lucro Médio por Trade
- Lucro Médio de Trades Vencedores
- Prejuízo Médio de Trades Perdedores
- Maior Lucro e Maior Prejuízo

### Métricas de Risco
- Drawdown Máximo (absoluto e percentual)
- Recovery Factor
- Sharpe Ratio

### Métricas de Duração
- Duração Média de Trades (minutos)
- Duração Mediana de Trades

### Sequências
- Máximo de Vitórias Consecutivas
- Máximo de Perdas Consecutivas

---

## 🔧 Parâmetros da Linha de Comando

| Parâmetro | Descrição | Exemplo |
|-----------|-----------|---------|
| `--csv` | Caminho para arquivo CSV com resultados de otimização | `resultados/otimizacao_cenario_c_resultados.csv` |
| `--row` | Linha a usar: `best_profit`, `best_pf`, número (0,1,2...), ou `-1` para última | `best_profit` |
| `--mult_tp` | Multiplicador de Take Profit | `1.0` |
| `--lucro_min` | Lucro mínimo em R$ | `10.0` |
| `--score_in` | Score de entrada (usado para compra e venda) | `25.0` |
| `--score_out` | Score de saída (usado para compra e venda, padrão: 15.0) | `15.0` |
| `--gm` | Grid Multiplier (`X10_GRID`, `X12_GRID`, `X15_GRID`, `X20_GRID`) | `X15_GRID` |
| `--inicio_op` | Horário de início (formato HH:MM) | `10:30` |
| `--limite_op` | Horário limite (formato HH:MM) | `15:00` |
| `--output` | Diretório de saída (opcional) | `resultados/minha_analise` |

---

## 💡 Exemplos Práticos

### Exemplo 1: Análise Completa do Melhor Resultado

```bash
# 1. Execute uma otimização (se ainda não tiver)
python -m expert_advisor_python.optimization_runner_scenario_c

# 2. Avalie o melhor resultado por lucro
python -m expert_advisor_python.backtest_evaluator \
    --csv resultados/otimizacao_cenario_c_resultados.csv \
    --row best_profit
```

### Exemplo 2: Comparar Diferentes Períodos

```bash
# Avaliar período da manhã (10:00 - 12:00)
python -m expert_advisor_python.backtest_evaluator \
    --mult_tp 1.0 \
    --lucro_min 10.0 \
    --score_in 25.0 \
    --score_out 15.0 \
    --gm X15_GRID \
    --inicio_op 10:00 \
    --limite_op 12:00 \
    --output resultados/analise_manha

# Avaliar período da tarde (12:00 - 16:00)
python -m expert_advisor_python.backtest_evaluator \
    --mult_tp 1.0 \
    --lucro_min 10.0 \
    --score_in 25.0 \
    --score_out 15.0 \
    --gm X15_GRID \
    --inicio_op 12:00 \
    --limite_op 16:00 \
    --output resultados/analise_tarde
```

### Exemplo 3: Testar Parâmetros Específicos

```bash
python -m expert_advisor_python.backtest_evaluator \
    --mult_tp 1.2 \
    --lucro_min 15.0 \
    --score_in 30.0 \
    --score_out 18.0 \
    --gm X12_GRID \
    --inicio_op 09:00 \
    --limite_op 17:30
```

---

## 📝 Fluxo de Trabalho Recomendado

1. **Execute uma otimização** para encontrar os melhores parâmetros:
   ```bash
   python -m expert_advisor_python.optimization_runner_scenario_c
   ```

2. **Analise os resultados** do CSV gerado para identificar os melhores parâmetros

3. **Execute o Backtest Evaluator** com os melhores parâmetros:
   ```bash
   python -m expert_advisor_python.backtest_evaluator \
       --csv resultados/otimizacao_cenario_c_resultados.csv \
       --row best_profit
   ```

4. **Revise os arquivos gerados**:
   - Leia o relatório textual (`backtest_evaluation_report.txt`)
   - Analise os gráficos PNG
   - Examine os CSVs detalhados para insights específicos

5. **Compare diferentes configurações** executando múltiplas análises com diferentes parâmetros

---

## ⚠️ Observações Importantes

1. **Dados Necessários**: O script requer que o arquivo `metalogs/OHLC.csv` e os metadados estejam disponíveis

2. **Tempo de Execução**: O backtest pode levar alguns minutos dependendo do tamanho dos dados

3. **Sobrescrita**: Se executar múltiplas vezes sem especificar `--output`, os arquivos anteriores serão sobrescritos

4. **Formato de Horário**: Use formato `HH:MM` (ex: `10:30`, `15:00`)

5. **Parâmetro score_out**: 
   - Se não especificado, usa o valor padrão de `15.0`
   - Ao carregar de CSV, o valor é obtido da coluna `Score_Out` (se disponível)
   - Para CSVs antigos sem a coluna `Score_Out`, o valor padrão `15.0` é usado automaticamente
   - Valores menores permitem saídas mais rápidas quando sinais enfraquecem

---

## 🆘 Solução de Problemas

### Erro: "OHLC.csv not found"
**Solução**: Certifique-se de que o arquivo `metalogs/OHLC.csv` existe no diretório correto

### Erro: "Invalid row_index"
**Solução**: Use `best_profit`, `best_pf`, um número inteiro, ou `-1` para a última linha

### Erro: "No trades to save"
**Solução**: O backtest não gerou trades. Verifique os parâmetros e os dados disponíveis

### Gráficos não aparecem
**Solução**: Os gráficos são salvos como arquivos PNG. Abra-os manualmente no diretório de saída

---

## 📞 Próximos Passos

Após executar o Backtest Evaluator, você pode:

1. **Analisar os trades individuais** no arquivo `all_trades_detailed.csv`
2. **Identificar padrões** nos gráficos de performance horária
3. **Comparar diferentes configurações** executando múltiplas análises
4. **Usar os parâmetros otimizados** no robô MT5

---

---

## 🔄 Mudanças Recentes

### Adição do Parâmetro score_out

O parâmetro `score_out` (score_c_out / score_v_out) foi adicionado para controlar os thresholds de saída baseados em score. Este parâmetro:

- **Função**: Define quando considerar que o sinal que originou a entrada está fraco o suficiente para considerar saída
- **Valor Padrão**: 15.0 (se não especificado)
- **Compatibilidade**: CSVs antigos sem a coluna `Score_Out` ainda funcionam (usa padrão 15.0)
- **Uso**: Valores menores permitem saídas mais rápidas quando sinais enfraquecem

**Exemplo de uso:**
```bash
# Usar score_out mais conservador (saídas mais rápidas)
python -m expert_advisor_python.backtest_evaluator \
    --score_in 25.0 \
    --score_out 10.0  # Saída quando score cair abaixo de 10

# Usar score_out mais agressivo (mantém posições por mais tempo)
python -m expert_advisor_python.backtest_evaluator \
    --score_in 25.0 \
    --score_out 20.0  # Saída quando score cair abaixo de 20
```

**Carregando de CSV:**
O evaluator automaticamente detecta e carrega o valor de `Score_Out` dos CSVs de otimização. Se a coluna não existir (CSVs antigos), usa o valor padrão de 15.0.

---

**Última atualização:** Dezembro 2025
