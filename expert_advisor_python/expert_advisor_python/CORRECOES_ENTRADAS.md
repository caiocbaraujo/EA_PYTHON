# Correções para Aumentar Número de Entradas

## Problemas Identificados

### 1. **Não estava usando scores reais do EA_GLOBAL.csv**
   - **Problema**: O sistema tentava calcular scores usando funções aproximadas
   - **Impacto**: Scores calculados eram muito baixos (geralmente < 35)
   - **Solução**: Modificado para usar `Score_Alta` e `Score_Baixa` do `EA_GLOBAL.csv` quando disponível

### 2. **Condições muito restritivas**
   - **Problema**: 
     - Para COMPRA em topo: exigia `score_v == 0` (exatamente zero)
     - Para VENDA em fundo: exigia `score_c == 0` (exatamente zero)
   - **Impacto**: Praticamente impossível atender essas condições
   - **Solução**: Alterado para:
     - COMPRA em topo: `score_v < score_v_out` (geralmente < 15)
     - VENDA em fundo: `score_c < score_c_out` (geralmente < 15)

### 3. **Indicadores externos não carregados**
   - **Problema**: Se CSVs não fossem encontrados, valores padrão eram zeros
   - **Impacto**: Scores calculados ficavam muito baixos
   - **Solução**: Priorizar uso do `EA_GLOBAL.csv` que já tem scores calculados

## Correções Implementadas

### Arquivo: `strategy/signal_generator.py`

1. **Método `get_current_indicators()`**:
   - Agora prioriza carregar scores do `EA_GLOBAL.csv`
   - Usa `Score_Alta`, `Score_Baixa` e `RankDia` diretamente quando disponíveis

2. **Método `process_timer_event()`**:
   - Verifica se há scores do `EA_GLOBAL` antes de calcular
   - Usa scores reais quando disponíveis

3. **Método `determine_entry_signals()`**:
   - Alterado `score_v == 0` para `score_v < score_v_out` (topo)
   - Alterado `score_c == 0` para `score_c < score_c_out` (fundo)

## Como Verificar

Execute o script de diagnóstico:

```bash
python expert_advisor_python/diagnostico_entradas.py
```

Este script mostra:
- Quantos sinais potenciais existem nos dados
- Se os CSVs estão sendo encontrados
- Distribuição de scores e RankDia
- Exemplos de registros com scores altos

## Próximos Passos

1. **Executar diagnóstico**: Ver quantos sinais existem nos dados reais
2. **Re-executar backtest**: Deve gerar mais entradas agora
3. **Ajustar parâmetros se necessário**:
   - Se ainda houver poucas entradas, considerar reduzir `score_c_in` e `score_v_in`
   - Ou ajustar `rank_topo` e `rank_fundo` para valores menos extremos

## Parâmetros Atuais

- `score_c_in`: 35.0 (mínimo para entrada de compra)
- `score_v_in`: 35.0 (mínimo para entrada de venda)
- `score_c_out`: 15.0 (máximo para considerar "zerado")
- `score_v_out`: 15.0 (máximo para considerar "zerado")
- `rank_topo`: 90.0 (região de topo)
- `rank_fundo`: 10.0 (região de fundo)

## Comparação com MT5

Se ainda houver diferenças significativas com o MT5:

1. Verificar se os CSVs estão sendo carregados corretamente
2. Comparar os scores calculados vs scores do MT5
3. Verificar se há outras condições no código MQL5 que não foram implementadas
4. Considerar adicionar logging detalhado para comparar passo a passo

