# Documentação da Lógica do Expert Advisor - MQL5

Este documento descreve detalhadamente a lógica de funcionamento do Expert Advisor desenvolvido em MQL5 para trading automatizado no IBOVESPA.

---

## Visão Geral do Sistema

O Expert Advisor opera em duas funções principais:
1. **OnTimer()**: Lê dados de arquivos CSV externos, calcula scores de compra/venda e determina sinais de entrada
2. **OnTick()**: Executa a lógica de trading, gerencia ordens em grid, fecha posições baseado em múltiplos critérios

O sistema utiliza uma estratégia de **Grid Trading** adaptativa baseada em múltiplos indicadores técnicos e quantitativos extraídos de arquivos CSV gerados externamente.

---

## Arquitetura do Sistema

### Fluxo de Dados

```
Arquivos CSV Externos (MetaTrader)
    ↓
OnTimer() - Leitura e Processamento
    ↓
Cálculo de Scores (score_c, score_v)
    ↓
Classificação de Mercado
    ↓
Sinais de Entrada (libera_compra, libera_venda)
    ↓
OnTick() - Execução de Trades
    ↓
Gerenciamento de Posições e Saídas
```

---

## Função OnTimer() - Processamento de Dados e Sinais

A função `OnTimer()` é executada periodicamente (definido por `espera_seg`) e é responsável por ler os dados dos arquivos CSV e calcular os sinais de entrada.

### 1. Controle de Leitura

```mql5
if(liberado && k<3)
{
    k++;
    Print("Espera! Passou ", k," segundo(s).");
}
if(k>2)
{
    fazleitura = true;
    liberado = false;
    Print(":: Libera rastreio dos arquivos...");
    k = 0;
}
```

**Lógica**: 
- Aguarda 3 segundos após ser liberado antes de fazer a leitura
- Previne leituras muito frequentes dos arquivos CSV
- Controla o fluxo de processamento

### 2. Leitura dos Arquivos CSV

O sistema lê três arquivos CSV principais:

#### a) DADOS_RADAR_IBOV
- **Propósito**: Dados de radar/scanner do IBOVESPA
- **Campos lidos**:
  - `Data_Radar`: Timestamp
  - `P_Radar_Ibov0, P_Radar_Ibov1, P_Radar_Ibov2`: Preços IBOVESPA (atual, 1 min atrás, 2 min atrás)
  - `P_ProbAltaCorrPond`: Probabilidade de alta com correlação ponderada
  - `P_Radar_Ind_C, P_Radar_Ind_V`: Indicadores de compra e venda

#### b) DADOS_DI_QUANT
- **Propósito**: Dados quantitativos diários
- **Campos lidos**:
  - `P_Ibov0, P_Ibov1, P_Ibov2`: Preços IBOVESPA
  - `Per7, Per14, Per21`: Indicadores percentuais (7, 14 e 21 minutos)

#### c) DADOS_VOLVOL
- **Propósito**: Dados de volatilidade (volatilidade da volatilidade)
- **Campos lidos**:
  - `P_Volvol_Ibov0, P_Volvol_Ibov1, P_Volvol_Ibov2`: Preços IBOVESPA
  - `Temp_Normal, Temp_Med, Temp_Filtro`: Indicadores de temperatura/volatilidade
  - `Ind_C, Ind_V`: Indicadores de compra e venda
  - `Med_Mais, Med_Menos`: Médias da temperatura das indicações

### 3. Cálculo de Scores

O sistema calcula dois scores principais:

```mql5
score_c = ScoreNormalizado_COMPRA(P_ProbAltaCorrPond, P_ProbAltaCorrPond, P_Radar_Ind_C, 
    P_Radar_Ind_V, Per7, Per14, Per21, Temp_Normal, Temp_Med, Temp_Filtro, 
    Ind_C, Ind_V, Med_Mais, Med_Menos);

score_v = ScoreNormalizado_VENDA(P_ProbAltaCorrPond, P_ProbAltaCorrPond, P_Radar_Ind_C, 
    P_Radar_Ind_V, Per7, Per14, Per21, Temp_Normal, Temp_Med, Temp_Filtro, 
    Ind_C, Ind_V, Med_Mais, Med_Menos);
```

**Scores**:
- **score_c**: Score normalizado para COMPRA (0-100)
- **score_v**: Score normalizado para VENDA (0-100)

Estes scores são calculados usando múltiplos indicadores combinados através de funções de normalização.

### 4. Análise de Tendência

```mql5
bool cresce_c = IsMonotonic(V_ScoreC,3,true);
bool cresce_v = IsMonotonic(V_ScoreV,3,true);
```

**Lógica**: Verifica se os scores estão crescendo monotonicamente nas últimas 3 leituras, indicando tendência de fortalecimento.

### 5. Classificação de Mercado

```mql5
MERCADO M_C = Classificar(score_c);
MERCADO M_V = Classificar(score_v);
```

**Classificação**: Categoriza a força do mercado (ex: FRACO, MODERADO, FORTE, MUITO_FORTE) baseado nos scores.

### 6. Cálculo do RankDia

```mql5
rankdia = RankDia()*100;
```

**RankDia**: Posição relativa do preço atual entre a mínima e máxima do dia (0-100).
- **100**: Preço na máxima do dia
- **0**: Preço na mínima do dia
- **50**: Preço no meio da faixa do dia

### 7. Lógica de Sinais de Entrada

#### Entrada de COMPRA

O sistema tem duas estratégias diferentes baseadas no RankDia:

**a) Região de TOPO (RankDia >= rank_topo, padrão 90)**:
```mql5
if(rankdia >= rank_topo)
{
    if(score_c >= score_c_in && score_v==0)
    {
        libera_compra = true;
        libera_venda = false;
    }
}
```
- **Condição mais restritiva**: Exige score de compra alto E score de venda = 0
- **Racional**: Em topos, só compra se não houver sinais de venda

**b) Região Normal (RankDia < rank_topo)**:
```mql5
else
{
    if(score_c >= score_c_in && score_c > score_v*1.5)
    {
        libera_compra = true;
        libera_venda = false;
    }
}
```
- **Condição mais flexível**: Score de compra deve ser >= threshold E 50% maior que score de venda
- **Racional**: Permite compras quando há dominância clara de sinais de alta

#### Entrada de VENDA

**a) Região de FUNDO (RankDia <= rank_fundo, padrão 10)**:
```mql5
if(rankdia <= rank_fundo)
{
    if(score_v >= score_v_in && score_c == 0)
    {
        libera_compra = false;
        libera_venda = true;
    }
}
```
- **Condição mais restritiva**: Exige score de venda alto E score de compra = 0
- **Racional**: Em fundos, só vende se não houver sinais de compra

**b) Região Normal (RankDia > rank_fundo)**:
```mql5
else
{
    if(score_v >= score_v_in && score_v > score_c*1.5)
    {
        libera_compra = false;
        libera_venda = true;
    }
}
```
- **Condição mais flexível**: Score de venda deve ser >= threshold E 50% maior que score de compra

#### Desativação de Sinais

```mql5
if(score_c < score_c_in && score_v < score_v_in)
{
    libera_compra = false;
    libera_venda = false;
    num_in_seq_v = 0;
    num_in_seq_c = 0;
}
```

**Lógica**: Se ambos os scores estão abaixo dos thresholds mínimos, desativa todos os sinais.

### 8. Salvamento de Dados

```mql5
SaveDataEA_Global("EA_GLOBAL_"+TimeToString(TimeCurrent(),TIME_DATE)+".csv",
    tick.time, pricesIbov, score_c, score_v, rankdia);
```

Salva os dados processados em arquivo CSV para análise posterior.

---

## Função OnTick() - Execução de Trading

A função `OnTick()` é executada a cada tick de preço e gerencia toda a lógica de execução de trades.

### 1. Inicialização e Verificações

```mql5
CandleTimeEA();
bool novoDia = IsNewDay();
bool novaBar = novaVela();
int totalOrdens = OrdersTotal();
SymbolInfoTick(_Symbol,tick);
```

**Variáveis importantes**:
- `novaBar`: Indica se uma nova barra/candle foi formada
- `totalOrdens`: Número total de ordens pendentes
- `tick`: Informações do último tick de preço

### 2. Controles de Meta Diária

#### Stop Gain Diário
```mql5
if(novaBar && lucroDiarioAtingido() && !PositionSelect(_Symbol))
{
    Print("Fim... de operações com o EA Stop Gain!");
    CancelAllPendingOrders();
    pode_c = false;
    pode_v = false;
    libera_compra = false;
    libera_venda = false;
    status = "PARABÉNS META ATINGIDA R$ "+saldo_acum_dia;
}
```

**Lógica**: 
- Verifica se a meta diária (`meta_diaria_real`) foi atingida
- Só ativa se não houver posição aberta
- Cancela todas as ordens pendentes
- Desativa todos os sinais de entrada

#### Stop Loss Diário
```mql5
if(novaBar && lossDiarioAtingido() && !PositionSelect(_Symbol))
{
    Print("Fim... de operações com o EA Stop Loss!");
    CancelAllPendingOrders();
    pode_c = false;
    pode_v = false;
    libera_compra = false;
    libera_venda = false;
    status = "LOSS DIÁRIO ATINGIDO R$ "+saldo_acum_dia;
}
```

**Lógica**: Similar ao stop gain, mas verifica se o loss diário (`loss_diario_real`) foi atingido.

### 3. Verificação de Horário Operacional

```mql5
if(novaBar && !horaPodeOperar(inicio_op,limite_op))
{
    status = "ATENÇÃO:: Fora do Horário Operacional!!";
    Print("ATENÇÃO:: Fora do Horário Operacional!!");
}
```

**Lógica**: Verifica se está dentro do horário permitido para operações.

### 4. Processamento em Nova Barra

Quando uma nova barra é formada:

```mql5
if(novaBar)
{
    saldo_acum_dia = GetLucroDoDia();
    ColetaPontosContratosGainLossDiario(...);
    liberado = true;
    CandleVolatility cv = calculaVolatilidadeCandles(per,PERIOD_CURRENT);
    amp_atual = RoundToNearest5(cv.med_amp);
    
    // Controle de espera para remontar grid
    if(totalOrdens == 5 && !PositionSelect(_Symbol))
    {
        cont_wait++;
        cont_pos = 0;
    }
    
    if(PositionSelect(_Symbol))
    {
        cont_wait = 0;
        cont_pos++;
    }
}
```

**Ações**:
- Atualiza saldo acumulado do dia
- Calcula volatilidade atual dos candles
- Controla contadores de espera e posição

### 5. Cálculo do Grid e Take Profit

Quando há sinal de entrada (`libera_compra` ou `libera_venda`):

```mql5
CandleVolatility cv = calculaVolatilidadeCandles(per,PERIOD_CURRENT);

if(gm == X10_GRID)
    amp_in = RoundToNearest5(cv.med_amp*1.0);
else if(gm == X12_GRID)
    amp_in = RoundToNearest5(cv.med_amp*1.2);
else if(gm == X15_GRID)
    amp_in = RoundToNearest5(cv.med_amp*1.5);
else
    amp_in = RoundToNearest5(cv.med_amp*2);

pts_TP = RoundToNearest5(amp_in*mult_tp);
```

**Lógica**:
- Calcula amplitude do grid (`amp_in`) baseado na volatilidade média dos candles
- Multiplica pela configuração do grid (X10, X12, X15, X20)
- Calcula Take Profit multiplicando `amp_in` por `mult_tp`

### 6. Criação de Grid de COMPRA

```mql5
if(libera_compra && pode_c && totalOrdens==0 && !lucroDiarioAtingido() && 
    horaPodeOperar(inicio_op,limite_op) && !PositionSelect(_Symbol))
{
    SymbolInfoTick(_Symbol,tick);
    if(tipo_in == LIMITE)
        entrada = tick.ask-pts_in_limite;
    else
        entrada = tick.ask;
    
    tipo = "COMPRA";
    linhasGradienteLiniar(entrada, ve, vt, vs, pts_stop, pts_TP, amp_in, tipo);
}
```

**Condições para entrada**:
- `libera_compra`: Sinal de compra ativo
- `pode_c`: Permissão para compra
- `totalOrdens==0`: Sem ordens pendentes
- `!lucroDiarioAtingido()`: Meta diária não atingida
- `horaPodeOperar()`: Dentro do horário operacional
- `!PositionSelect(_Symbol)`: Sem posição aberta

**Tipo de entrada**:
- **LIMITE**: Entrada em `tick.ask - pts_in_limite` (recuo de 30 pontos padrão)
- **A_MERCADO**: Entrada imediata em `tick.ask`

**Função `linhasGradienteLiniar()`**: Cria o grid de ordens com espaçamento `amp_in` entre elas.

### 7. Criação de Grid de VENDA

```mql5
if(libera_venda && pode_v && totalOrdens==0 && !lucroDiarioAtingido() && 
   horaPodeOperar(inicio_op,limite_op) && !PositionSelect(_Symbol))
{
    SymbolInfoTick(_Symbol,tick);
    if(tipo_in == LIMITE)
        entrada = tick.bid+pts_in_limite;
    else
        entrada = tick.bid;
    
    tipo = "VENDA";
    linhasGradienteLiniar(entrada, ve, vt, vs, pts_stop, pts_TP, amp_in, tipo);
}
```

**Lógica similar à compra**, mas:
- Usa `tick.bid` como preço base
- Para LIMITE, adiciona `pts_in_limite` ao bid (recuo para cima)

### 8. Remontagem de Grid Após Espera

Se o grid não foi executado após tempo de espera:

```mql5
if(libera_compra && totalOrdens==5 && !PositionSelect(_Symbol) && 
   cont_wait>=espera_ordens_limites)
{
    tipo="COMPRA";
    pode_c = true;
    pode_v = false;
    CancelAllPendingOrders();
    apagaObjetosLinhas();
    cont_wait = 0;
    // Recria grid com novo preço
    linhasGradienteLiniar(...);
}
```

**Lógica**:
- Após `espera_ordens_limites` minutos (padrão 7) sem execução
- Cancela ordens antigas
- Recria grid com preço atualizado

### 9. Mudança de Direção do Grid

Se o sinal muda de direção enquanto há grid pendente:

```mql5
if(libera_compra && totalOrdens==5 && tipo=="VENDA" && !PositionSelect(_Symbol))
{
    tipo="COMPRA";
    pode_c = true;
    pode_v = false;
    CancelAllPendingOrders();
    apagaObjetosLinhas();
    // Cria novo grid na direção oposta
    linhasGradienteLiniar(...);
}
```

**Lógica**: Cancela grid antigo e cria novo na direção do novo sinal.

### 10. Envio de Ordens do Grid

```mql5
if(tipo == "COMPRA")
{
    double lotes = num_lotes;
    MandaOrdensGridCompra(ve, vs, vt, lotes);
}

if(tipo == "VENDA")
{
    double lotes = num_lotes;
    MandaOrdensGridVenda(ve, vs, vt, lotes);
}
```

**Função**: Envia as ordens pendentes do grid para o mercado.

### 11. Cancelamento de Ordens por Distância

Para ordens a mercado que ficaram muito distantes:

```mql5
// COMPRA
if(totalOrdens==5 && tipo=="COMPRA" && !PositionSelect(_Symbol) && 
   (tick.last-TP) >= (amp_in+5) && tipo_in==A_MERCADO)
{
    CancelAllPendingOrders();
    pode_c = true;
    apagaObjetosLinhas();
    tipo="";
}

// VENDA
if(totalOrdens==5 && tipo=="VENDA" && !PositionSelect(_Symbol) && 
   (tick.last-TP) <= (-amp_in-5) && tipo_in==A_MERCADO)
{
    CancelAllPendingOrders();
    pode_v = true;
    apagaObjetosLinhas();
    tipo="";
}
```

**Lógica**: Se o preço se afastou mais que `amp_in+5` pontos do TP, cancela ordens.

---

## Lógica de Saída (OUT) - Posições com Lucro

O sistema possui múltiplas condições de saída para garantir lucros e proteger capital.

### Saídas de COMPRA com Lucro

#### 1. Reversão de Sinal com Lucro
```mql5
if(score_v >= score_v_in && lucro > lucro_min && score_c < score_c_in)
{
    CancelAllPendingOrders();
    CloseAllPositions();
    apagaObjetosLinhas();
    pode_c = true;
    tipo="";
}
```
**Condição**: Score de venda alto + lucro mínimo + score de compra baixo

#### 2. Fraqueza de Compra com Força de Venda
```mql5
if(score_c < score_c_in && score_v >= score_v_out && volume >= 3 && lucro>=lucro_min)
{
    CancelAllPendingOrders();
    CloseAllPositions();
    apagaObjetosLinhas();
    pode_c = true;
    tipo="";
}
```
**Condição**: Compra fraca + venda forte + volume mínimo + lucro mínimo

#### 3. Dominância de Venda (30% superior)
```mql5
if(score_v > score_c*1.3 && lucro>=lucro_min)
{
    fechaCompraApagaGrid();
}
```
**Condição**: Score de venda 30% maior que compra + lucro mínimo

#### 4. Score de Compra Zerado
```mql5
if(score_c == 0 && lucro>=lucro_min && score_v>0)
{
    fechaCompraApagaGrid();
}
```
**Condição**: Sem sinais de compra + lucro mínimo + sinais de venda presentes

#### 5. Distância Excessiva da Entrada
```mql5
if(dist_open >= 1.5*amp_in && lucro >= lucro_min)
{
    fechaCompraApagaGrid();
}
```
**Condição**: Preço se afastou 1.5x a amplitude do grid + lucro mínimo

#### 6. Lucro Ampliado com Fraqueza
```mql5
if(score_c < score_c_in && lucro >= 1.2*lucro_min && score_v >0 && score_c <= score_c_out)
{
    fechaCompraApagaGrid();
}
```
**Condição**: Lucro 20% acima do mínimo + compra fraca + venda presente

#### 7. Breakeven com Reversão
```mql5
if(score_v >= score_v_in && score_c < score_c_out && volume >= num_cts_min && lucro > 0)
{
    fechaCompraApagaGrid();
}
```
**Condição**: Venda forte + compra muito fraca + volume mínimo + qualquer lucro

#### 8. Preço Médio Não Melhora
```mql5
if((ve[1]-price) >= 0 && tick.last > price && lucro > lucro_min && volume == 1)
{
    fechaCompraApagaGrid();
}
```
**Condição**: Preço médio não melhora + lucro mínimo + apenas 1 contrato

#### 9. Equilíbrio de Scores
```mql5
if(MathAbs(score_v - score_c)<= 0.5 && lucro >= lucro_min*0.8 && volume > 2)
{
    fechaCompraApagaGrid();
}
```
**Condição**: Scores equilibrados + lucro 80% do mínimo + mais de 2 contratos

#### 10. Lucro para Melhorar Preço Médio
```mql5
if(lucro >= 2.1*lucro_min && volume >= 3)
{
    fechaCompraApagaGrid();
}
```
**Condição**: Lucro 2.1x o mínimo + volume mínimo de 3 contratos

#### 11. Breakeven com Muitos Contratos
```mql5
if(lucro > 0 && volume >= 5 && score_c <= score_c_in)
{
    fechaCompraApagaGrid();
}
```
**Condição**: Qualquer lucro + 5 ou mais contratos + compra fraca

### Saídas de VENDA com Lucro

As condições são simétricas às de compra, mas invertidas:

1. Reversão de sinal (score_c alto + score_v baixo)
2. Fraqueza de venda com força de compra
3. Dominância de compra (30% superior)
4. Score de venda zerado
5. Distância excessiva da entrada
6. Lucro ampliado com fraqueza
7. Breakeven com reversão
8. Preço médio não melhora
9. Equilíbrio de scores
10. Lucro para melhorar preço médio
11. Breakeven com muitos contratos

---

## Lógica de Saída (OUT) - Posições com Loss

O sistema também possui condições para fechar posições em loss quando os sinais se invertem fortemente.

### Stop Loss de COMPRA

#### 1. Dominância Extrema de Venda (70% superior)
```mql5
if(score_v >= score_c*1.7 && volume >= num_cts_min)
{
    fechaCompraApagaGrid();
}
```
**Condição**: Score de venda 70% maior que compra + volume mínimo

#### 2. Venda Forte com Compra Zerada
```mql5
if(score_v >= score_v_out && score_c == 0)
{
    fechaCompraApagaGrid();
}
```
**Condição**: Venda acima do threshold de saída + compra zerada

#### 3. Compra Muito Fraca com Venda Presente
```mql5
if(score_c <= score_c_out && score_v > score_c)
{
    fechaCompraApagaGrid();
}
```
**Condição**: Compra abaixo do threshold de saída + venda maior que compra

### Stop Loss de VENDA

Condições simétricas:
1. Dominância extrema de compra (70% superior)
2. Compra forte com venda zerada
3. Venda muito fraca com compra presente

---

## Controle de Tempo Operacional

### Fechamento Forçado no Limite

```mql5
if(PositionSelect(_Symbol) && (TimeToString(TimeCurrent(),TIME_MINUTES) >= limite_fecha_op) 
    && PositionGetTicket(0)>0)
{
    Print(":::: LIMITE DE TEMPO OPERACIONAL ATINGIDO "+limite_fecha_op);
    CloseAllPositions();
    CancelAllPendingOrders();
    apagaObjetosLinhas();
    tipo = "-";
}
```

**Lógica**: 
- Ao atingir `limite_fecha_op` (padrão 18:10)
- Fecha todas as posições independentemente de lucro/perda
- Cancela todas as ordens pendentes
- Garante fechamento antes do encerramento do mercado

---

## Variáveis de Estado Importantes

### Flags de Controle
- `libera_compra`: Permite criação de grid de compra
- `libera_venda`: Permite criação de grid de venda
- `pode_c`: Permissão específica para compra
- `pode_v`: Permissão específica para venda
- `tipo`: Direção atual do grid ("COMPRA", "VENDA" ou "")

### Contadores
- `cont_wait`: Contador de espera para remontar grid
- `cont_pos`: Contador de barras com posição aberta
- `ks`: Contador de leituras de scores

### Scores e Indicadores
- `score_c`: Score normalizado de compra (0-100)
- `score_v`: Score normalizado de venda (0-100)
- `rankdia`: Posição relativa entre mínima e máxima do dia (0-100)

### Parâmetros de Grid
- `amp_in`: Amplitude do grid calculada
- `pts_TP`: Take Profit em pontos
- `ve, vt, vs`: Arrays com preços do grid

---

## Estratégia Geral

### Filosofia de Operação

1. **Entrada Conservadora**: 
   - Exige scores altos e condições específicas
   - Usa RankDia para evitar entradas em extremos sem confirmação

2. **Grid Adaptativo**:
   - Tamanho do grid baseado em volatilidade atual
   - Espaçamento ajustado pelo multiplicador de grid

3. **Saída Múltipla**:
   - Múltiplas condições de saída para proteger lucros
   - Stop loss baseado em reversão de sinais
   - Fechamento em breakeven quando necessário

4. **Gerenciamento de Risco**:
   - Stop loss diário e gain diário
   - Limite de tamanho do grid
   - Controle de horário operacional
   - Fechamento forçado no final do dia

### Pontos Fortes

- **Adaptativo**: Ajusta-se à volatilidade do mercado
- **Múltiplos Filtros**: Usa diversos indicadores para validar entradas
- **Proteção de Capital**: Múltiplas camadas de proteção
- **Disciplina**: Respeita limites diários e horários

### Considerações

- Depende de arquivos CSV externos atualizados
- Requer configuração adequada dos parâmetros
- Grid trading pode aumentar exposição em mercados voláteis
- Necessita monitoramento dos scores e RankDia

---

## Fluxograma Simplificado

```
INÍCIO
  ↓
OnTimer() - A cada X segundos
  ├─ Ler arquivos CSV
  ├─ Calcular scores (score_c, score_v)
  ├─ Calcular RankDia
  └─ Determinar sinais (libera_compra/venda)
  ↓
OnTick() - A cada tick
  ├─ Verificar meta diária (gain/loss)
  ├─ Verificar horário operacional
  ├─ Se nova barra: atualizar volatilidade
  ├─ Se sinal ativo E condições OK:
  │   └─ Criar grid de ordens
  ├─ Enviar ordens do grid
  ├─ Se posição aberta:
  │   ├─ Verificar condições de saída (lucro)
  │   └─ Verificar condições de stop loss
  └─ Verificar limite de tempo
  ↓
FIM (ou loop)
```

---

*Última Atualização: Baseado na análise do código MQL5*

