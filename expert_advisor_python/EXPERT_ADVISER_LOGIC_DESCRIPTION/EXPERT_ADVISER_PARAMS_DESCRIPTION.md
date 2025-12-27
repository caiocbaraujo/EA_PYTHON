# Descrição dos Parâmetros do Expert Advisor

Este documento descreve todos os parâmetros de entrada (inputs) configuráveis do Expert Advisor, organizados por grupos funcionais.

---

## Grupo: Financeiro

### `meta_diaria_real`
- **Tipo**: `double`
- **Valor Padrão**: `60`
- **Descrição**: Meta diária de ganho em reais (R$). Define o lucro alvo que o Expert Advisor deve atingir durante o dia de negociação. Quando este valor é alcançado, o EA pode parar de abrir novas posições ou fechar operações existentes, dependendo da configuração.
- **Uso**: Controle de ganhos diários para gerenciamento de risco e disciplina operacional.

### `loss_diario_real`
- **Tipo**: `double`
- **Valor Padrão**: `350`
- **Descrição**: Meta diária de perda máxima em reais (R$). Define o limite máximo de perda aceitável durante o dia de negociação. Quando este valor é atingido, o EA deve parar todas as operações e encerrar a sessão de negociação.
- **Uso**: Controle de perdas diárias para proteção do capital e gerenciamento de risco.

---

## Grupo: Gerenciamento de Ordens

### `tipo_in`
- **Tipo**: `TIPO_ENTRADA` (enum)
- **Valor Padrão**: `A_MERCADO`
- **Descrição**: Define o tipo de entrada das ordens. Pode ser:
  - `A_MERCADO`: Entrada a mercado (ordem executada imediatamente ao preço atual)
  - Outros tipos possíveis: ordem limite, ordem stop, etc.
- **Uso**: Controla como as ordens de entrada são executadas no mercado.

### `vies`
- **Tipo**: `ADD_VIES` (enum)
- **Valor Padrão**: `SEM_VIES`
- **Descrição**: Define se o EA adiciona viés (tendência) nos trades. O viés pode inclinar as operações para compra ou venda baseado em análise técnica ou fundamental.
- **Valores Possíveis**: `SEM_VIES` (sem viés), ou outros valores que adicionam viés direcional.
- **Uso**: Permite ajustar a estratégia para favorecer compras ou vendas baseado em condições de mercado.

### `perfil`
- **Tipo**: `PERFIL_OPERACIONAL` (enum)
- **Valor Padrão**: `CONSERVADOR`
- **Descrição**: Define o perfil operacional do Expert Advisor. O perfil determina o nível de agressividade nas operações:
  - `CONSERVADOR`: Operações mais cautelosas, com menor risco
  - Outros perfis possíveis: Moderado, Agressivo, etc.
- **Uso**: Ajusta a estratégia geral do EA para diferentes níveis de tolerância ao risco.

### `gm` (Grid Multiplier)
- **Tipo**: `GRID_MULT` (enum)
- **Valor Padrão**: `X15_GRID`
- **Descrição**: Multiplicador do grid para entradas. Define o espaçamento entre as ordens em uma estratégia de grid trading. Valores maiores criam grids mais espaçados.
- **Uso**: Controla a distância entre ordens em estratégias de grid trading.

### `mult_tp`
- **Tipo**: `double`
- **Valor Padrão**: `1`
- **Descrição**: Multiplicador do Take Profit em relação ao tamanho do grid. Valores maiores aumentam a distância do take profit em relação ao tamanho do grid. Por exemplo, se o grid tem 10 pontos e mult_tp = 2, o take profit será de 20 pontos.
- **Uso**: Ajusta o alvo de lucro em relação ao espaçamento do grid.

### `pts_stop`
- **Tipo**: `double`
- **Valor Padrão**: `250`
- **Descrição**: Stop Loss em pontos. Define a distância máxima em pontos que uma posição pode se mover contra o trade antes de ser fechada automaticamente para limitar perdas.
- **Uso**: Proteção contra perdas excessivas em cada operação.

### `pts_in_limite`
- **Tipo**: `double`
- **Valor Padrão**: `30`
- **Descrição**: Recuo em pontos para ordens limite de entrada. Quando usando ordens limite, este valor define quantos pontos abaixo (para compra) ou acima (para venda) do preço atual a ordem limite será colocada.
- **Uso**: Controla o preço de entrada em ordens limite, permitindo entrada em preços melhores que o mercado atual.

---

## Grupo: Limites

### `lucro_min`
- **Tipo**: `double`
- **Valor Padrão**: `10`
- **Descrição**: Lucro mínimo em reais (R$) necessário para fechar um trade ou grid. Operações só serão fechadas quando atingirem este lucro mínimo, evitando fechamentos prematuros por pequenos movimentos favoráveis.
- **Uso**: Garante que trades só sejam fechados quando atingirem um lucro significativo.

### `num_cts_min`
- **Tipo**: `int`
- **Valor Padrão**: `3`
- **Descrição**: Número mínimo de contratos necessário para fechar um trade, grid ou stop. Define quantas posições devem estar abertas antes que o sistema permita o fechamento automático.
- **Uso**: Controla quando o sistema pode fechar operações baseado no número de contratos abertos.

### `tam_max_grid`
- **Tipo**: `double`
- **Valor Padrão**: `350`
- **Descrição**: Tamanho máximo do grid em pontos. Define a distância máxima total que um grid pode se expandir. Quando o grid atinge este tamanho, novas ordens não são adicionadas.
- **Uso**: Limita a expansão do grid para controlar o risco e o capital alocado.

---

## Grupo: Filtro RankDia Topo/Fundo

### `rank_topo`
- **Tipo**: `double`
- **Valor Padrão**: `90`
- **Descrição**: Valor do RankDia que define a região de topo do dia. Quando o RankDia está acima ou igual a este valor, considera-se que o preço está próximo da máxima do dia (região de topo). Usado para filtrar entradas de venda em topos.
- **Uso**: Identifica quando o mercado está em região de topo para evitar compras ou favorecer vendas.

### `rank_fundo`
- **Tipo**: `double`
- **Valor Padrão**: `10`
- **Descrição**: Valor do RankDia que define a região de fundo do dia. Quando o RankDia está abaixo ou igual a este valor, considera-se que o preço está próximo da mínima do dia (região de fundo). Usado para filtrar entradas de compra em fundos.
- **Uso**: Identifica quando o mercado está em região de fundo para evitar vendas ou favorecer compras.

---

## Grupo: Filtros para IN

### `score_c_in`
- **Tipo**: `double`
- **Valor Padrão**: `35`
- **Descrição**: Score mínimo dos indicadores de compra (Score_Alta) necessário para permitir uma entrada de compra. Valores mais altos tornam os critérios de entrada mais restritivos, exigindo sinais mais fortes.
- **Uso**: Filtra entradas de compra baseado na força dos sinais de alta.

### `score_v_in`
- **Tipo**: `double`
- **Valor Padrão**: `35`
- **Descrição**: Score mínimo dos indicadores de venda (Score_Baixa) necessário para permitir uma entrada de venda. Valores mais altos tornam os critérios de entrada mais restritivos, exigindo sinais mais fortes.
- **Uso**: Filtra entradas de venda baseado na força dos sinais de baixa.

---

## Grupo: Filtros para OUT

### `score_c_out`
- **Tipo**: `double`
- **Valor Padrão**: `15`
- **Descrição**: Score mínimo dos indicadores de compra necessário para manter uma posição aberta ou evitar fechamento. Quando o score cai abaixo deste valor, pode indicar que é hora de sair de uma posição de compra.
- **Uso**: Define quando sair de posições de compra baseado na fraqueza dos sinais.

### `score_v_out`
- **Tipo**: `double`
- **Valor Padrão**: `15`
- **Descrição**: Score mínimo dos indicadores de venda necessário para manter uma posição aberta ou evitar fechamento. Quando o score cai abaixo deste valor, pode indicar que é hora de sair de uma posição de venda.
- **Uso**: Define quando sair de posições de venda baseado na fraqueza dos sinais.

---

## Grupo: Lotes

### `num_lotes`
- **Tipo**: `double`
- **Valor Padrão**: `1`
- **Descrição**: Número de lotes padrão para operações normais. Define o tamanho padrão das posições abertas pelo Expert Advisor.
- **Uso**: Controla o tamanho das posições em operações regulares.

### `num_lotes_forte`
- **Tipo**: `double`
- **Valor Padrão**: `2`
- **Descrição**: Número de lotes para movimentos fortes. Quando o EA identifica sinais muito fortes ou condições favoráveis, usa este número maior de lotes para aumentar o tamanho da posição.
- **Uso**: Permite aumentar o tamanho das posições em oportunidades de alta qualidade.

---

## Grupo: Takes Simultâneos

### `max_num_takes`
- **Tipo**: `int`
- **Valor Padrão**: `3`
- **Descrição**: Número máximo de take profits que podem ser executados em sequência. Limita quantas vezes o sistema pode realizar take profits consecutivos antes de requerer uma nova análise ou espera.
- **Uso**: Controla a frequência de realizações de lucro para evitar sobre-trading.

### `espera_min`
- **Tipo**: `int`
- **Valor Padrão**: `5`
- **Descrição**: Tempo de espera em minutos para próximas entradas. **Nota**: Este parâmetro não está sendo usado atualmente no código (marcado como "Ñ usado").
- **Uso**: Reservado para futuras implementações de controle de frequência de entradas.

### `espera_ordens_limites`
- **Tipo**: `int`
- **Valor Padrão**: `7`
- **Descrição**: Tempo máximo de espera em minutos para remontar ordens limite. Se uma ordem limite não for executada dentro deste tempo, o sistema pode cancelá-la e criar uma nova ordem limite.
- **Uso**: Evita que ordens limite fiquem pendentes indefinidamente sem execução.

---

## Grupo: Horário Operacional

### `inicio_op`
- **Tipo**: `string`
- **Valor Padrão**: `"10:30"`
- **Descrição**: Horário de início das operações com o robô. O Expert Advisor só começará a operar após este horário. Formato: "HH:MM" (24 horas).
- **Uso**: Define quando o EA pode começar a negociar durante o dia.

### `limite_op`
- **Tipo**: `string`
- **Valor Padrão**: `"18:05"`
- **Descrição**: Horário limite para operações. Após este horário, o EA não abrirá novas posições, mas pode continuar gerenciando posições já abertas até o limite de fechamento.
- **Uso**: Define quando parar de abrir novas operações durante o dia.

### `limite_fecha_op`
- **Tipo**: `string`
- **Valor Padrão**: `"18:10"`
- **Descrição**: Horário limite para fechar operações abertas. Após este horário, todas as posições abertas devem ser fechadas, independentemente do lucro ou perda.
- **Uso**: Garante que todas as operações sejam encerradas antes do fechamento do mercado.

---

## Resumo de Relacionamentos

### Filtros de Entrada
- **RankDia**: Usa `rank_topo` e `rank_fundo` para identificar regiões extremas do dia
- **Scores**: Usa `score_c_in` e `score_v_in` para validar força dos sinais antes de entrar

### Filtros de Saída
- **Scores**: Usa `score_c_out` e `score_v_out` para identificar quando sair de posições
- **Lucro Mínimo**: Usa `lucro_min` para garantir fechamento apenas com lucro significativo

### Controles de Risco
- **Financeiro**: `meta_diaria_real` e `loss_diario_real` controlam ganhos e perdas diárias
- **Operacional**: `pts_stop` limita perdas por operação, `tam_max_grid` limita expansão do grid
- **Temporal**: Horários operacionais limitam quando o EA pode operar

---

*Última Atualização: Baseado nos parâmetros do Expert Advisor*

