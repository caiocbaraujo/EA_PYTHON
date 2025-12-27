//+------------------------------------------------------------------+
input group "--------- Financeiro ------------"
 
input double meta_diaria_real = 60; // Gain R$  - Meta Diária
input double loss_diario_real = 350; // Loss R$  - Meta Diária

input group "--------- Gerenciamento de Ordens ------------"
input TIPO_ENTRADA tipo_in      = A_MERCADO; // Tipo IN
input ADD_VIES vies             = SEM_VIES;  // Adiciona Viés nos Trades
input PERFIL_OPERACIONAL perfil = CONSERVADOR; // Perfil do EA
input GRID_MULT gm              = X15_GRID;   // Multiplicador Grid IN 
input double mult_tp            = 1;       // Múltiplicador TakeProfit (Grid Size)
input double pts_stop           = 250;     // StopLoss
input double pts_in_limite      = 30;      // Pts Recuo da IN Ordem limite 

input group "--------- Limites ------------"
input double lucro_min          = 10;  // Lucro Min em R$ para Fechar Trade/Grid
input int   num_cts_min         = 3;   // Nº Cts Fechar Trade/Grid/Stop 
input double tam_max_grid       = 350; // Máx Tamanho Grid  


input group "--------- Filtro RankDia Topo/Fundo ------------"
input double rank_topo     = 90; // Rank Dia p/ Região Topo
input double rank_fundo    = 10; // Rank Dia p/ Região Fundo

input group "----------Filtros para IN ----------"

input double score_c_in     = 35;  // Score C Indicadores IN
input double score_v_in     = 35;  // Score V Indicadores IN


input group "----------Filtros para OUT ----------"
input double score_c_out  = 15;  // Score C Indicadores OUT
input double score_v_out  = 15;  // Score V Indicadores OUT

input group "--------- Lotes ------------"
input double   num_lotes       = 1;         // Nº de Lotes Padrao
input double   num_lotes_forte = 2;       // Nº Lotes Fortes Movimentos

input group "--------- Takes Simultâneos ------------"
input int max_num_takes          = 3; // Máx Takes profits em sequências
input int espera_min             = 5; // (Ñ usado) Espera min para próximas entradas
input int espera_ordens_limites  = 7; // Espera Máx Remontar Ordens Limites

input group "---------- Horário Operacional ----------"
input string inicio_op              = "10:30";      // Início das operações com o robô
input string limite_op              = "17:30";      // Limite: operacional
input string limite_fecha_op        = "17:50";      // Limite: fechar operação Aberta