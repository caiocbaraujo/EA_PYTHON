# Documentação da Nova Lógica: Filtro de Volatilidade (Explosão)
# Referência: Implementação Complementar ao EA_GLOBAL

---

## 1. O Problema: Por que implementar?

Sistemas de **Grid Trading** (preço médio) como o utilizado neste EA sofrem seu maior risco durante movimentos de **expansão violenta de volatilidade**.

- **Situação Normal**: O preço oscila dentro de uma amplitude média (ex: 150-200 pontos). O grid captura esses movimentos e lucra no retorno.
- **Situação de Risco**: Uma notícia ou fluxo agressivo faz o mercado andar 500, 800 pontos em poucos minutos numa única direção.
- **Consequência**: O robô abre todas as ordens do grid muito rapidamente, fica posicionado contra uma tendência muito forte e atinge o Stop Loss ou o limite de Drawdown.

**O Filtro de Volatilidade** serve para impedir que o robô entre em *novas* operações quando o mercado está se movendo de forma anormalmente rápida (explosiva), evitando "tentar segurar a faca caindo".

---

## 2. A Lógica do Filtro

A ideia é comparar a amplitude da vela (candle) atual com a média histórica recente.

### Fórmula:
Se `Amplitude_Atual > (Média_Amplitude * Multiplicador)`, ENTÃO **Bloqueia Entrada**.

Onde:
1.  **Média_Amplitude (`cv.med_amp`)**: Já calculada no robô (média dos últimos 20 candles).
2.  **Amplitude_Atual**: Diferença entre High e Low do candle atual (ou dos últimos segundos).
3.  **Multiplicador (`vol_mult_filtro`)**: Um parâmetro otimizável (ex: 2.0). Se a vela atual for 2x maior que a média, considera-se uma explosão.

---

## 3. Implementação em MQL5

Abaixo está o guia passo-a-passo para adicionar esta lógica ao código existente do EA.

### Passo A: Adicionar o Input
No arquivo principal, junto com os outros parâmetros de entrada (Inputs).

```mql5
// --- Adicionar no Grupo de Filtros ---
input group "----------Filtro Volatilidade (Novo) ----------"
input bool   usar_filtro_vol   = true;  // Ativar Filtro de Explosão?
input double vol_mult_filtro   = 2.0;   // Multiplicador da Média (Ex: 2.0x a média)
```

### Passo B: Criar a Função de Verificação
Adicione esta função no final do código ou junto com as outras funções auxiliares. Ela retorna `true` se a volatilidade estiver aceitável, e `false` se estiver perigosa.

```mql5
// Retorna TRUE se a volatilidade estiver NORMAL (segura para operar)
// Retorna FALSE se houver um pico de volatilidade (explosão)
bool FiltroVolatilidadeAprovado(double media_amplitude)
{
   if(!usar_filtro_vol) return true;
   
   // Obtém High e Low da vela atual (índice 0)
   double high[], low[];
   ArraySetAsSeries(high, true);
   ArraySetAsSeries(low, true);
   
   if(CopyHigh(_Symbol, PERIOD_CURRENT, 0, 1, high) < 0) return true;
   if(CopyLow(_Symbol, PERIOD_CURRENT, 0, 1, low) < 0) return true;
   
   double amplitude_atual = high[0] - low[0];
   
   // Verifica se a amplitude atual é maior que X vezes a média
   if(amplitude_atual > (media_amplitude * vol_mult_filtro))
   {
      string msg = StringFormat(":: FILTRO VOLATILIDADE: Bloqueado! Atual: %.0f pts > Limite: %.0f pts (%.1fx Média)", 
                                amplitude_atual, 
                                (media_amplitude * vol_mult_filtro),
                                vol_mult_filtro);
      // Imprime apenas uma vez por vela para não poluir o log, ou use um contador
      // Print(msg); 
      return false; // Bloqueia operação
   }
   
   return true; // Libera operação
}
```

### Passo C: Integrar na `OnTick()`

Localize a seção onde o robô verifica `if(libera_compra || libera_venda)` e decide entrar no trade. Adicione a verificação do filtro.

**Código Atual (Simplificado):**
```mql5
if(libera_compra || libera_venda)
{
   CandleVolatility cv = calculaVolatilidadeCandles(per,PERIOD_CURRENT);
   // ... calculo do amp_in ...
   
   if(libera_compra && pode_c && ...)
   {
       // Entra comprando
   }
}
```

**Código Novo com Integração:**
```mql5
if(libera_compra || libera_venda)
{
    CandleVolatility cv = calculaVolatilidadeCandles(per,PERIOD_CURRENT);
    
    // --- NOVO: Verificação do Filtro de Volatilidade ---
    bool volatilidade_segura = FiltroVolatilidadeAprovado(cv.med_amp);
    
    if(!volatilidade_segura)
    {
        // Se a volatilidade estiver explosiva, forçamos o cancelamento dos sinais
        // Isso impede que o robô monte o grid agora
        return; // Sai da função ou apenas não entra nos ifs abaixo
    }
    // ---------------------------------------------------

    // ... Continua o código normal de cálculo do grid (amp_in, etc) ...
    // ...
    
    if(libera_compra && pode_c && totalOrdens==0 ...)
    {
        // Lógica de entrada existente
    }
}
```

---

## 4. Benefícios Esperados na Otimização

Ao rodar o `optimization_runner_volfilters.py`, esperamos observar:

1.  **Menor Drawdown**: O robô evitará entrar exatamente nas barras gigantes que costumam estourar o grid.
2.  **Melhor Profit Factor**: Eliminando os loss grandes causados por movimentos direcionais rápidos.
3.  **Menos Trades**: Haverá uma redução no número total de trades, pois ele filtrará os momentos de caos.

Recomenda-se começar testando com `vol_mult_filtro = 2.0` ou `2.5`. Valores muito baixos (ex: 1.2) podem impedir o robô de operar em movimentos saudáveis.
