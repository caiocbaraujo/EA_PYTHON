from dataclasses import dataclass

@dataclass
class EAParameters:
    """
    Classe para armazenar os parâmetros do Expert Advisor.
    Valores padrão baseados no MQL5 e otimizações recentes.
    """
    
    # --- Parâmetros de Contrato ---
    point_value: float = 0.20       # Valor por ponto (WIN)
    
    # --- Parâmetros de Risco e Capital ---
    lote_inicial: int = 1
    num_lotes: int = 1              # Lote base para ordens
    lote_maximo: int = 100
    meta_diaria_real: float = 1000.0  # Meta diária em Reais
    loss_diario_real: float = 500.0   # Stop loss diário em Reais (positivo)
    lucro_min: float = 5.0          # Lucro mínimo para algumas saídas (em reais)
    num_cts_min: int = 3            # Volume mínimo para gatilhos de stop
    
    # --- Parâmetros de Horário ---
    inicio_op: str = "09:00"
    limite_op: str = "17:30"        # Limite para abrir novas posições
    limite_fecha_op: str = "17:50"  # Limite para fechar tudo (compulsório)
    
    # --- Parâmetros da Estratégia (Sinais) ---
    score_c_in: float = 25.0        # Gatilho entrada Compra
    score_v_in: float = 25.0        # Gatilho entrada Venda
    score_c_out: float = 25.0       # Gatilho saída Compra
    score_v_out: float = 25.0       # Gatilho saída Venda
    
    # Regiões de Operação (RankDia)
    rank_topo: float = 80.0
    rank_fundo: float = 20.0
    
    # --- Parâmetros de Entrada ---
    tipo_in: str = 'LIMITE'         # 'LIMITE' ou 'MERCADO'
    pts_in_limite: int = 0          # Pontos para ordem limit (se 0, entra no preço)
    
    # --- Parâmetros do Grid ---
    gm: str = 'X15_GRID'            # Tipo de multiplicador de Grid (X10, X12, X15, X20)
    grid_distancia_min: int = 150   # Distância mínima em pontos
    mult_tp: float = 1.0            # Multiplicador para TP do Grid
    pts_stop: int = 500             # Stop Loss por ordem (pontos)
    
    grid_multiplicador: float = 1.5 # Fator de martingale (opcional/não usado diretamente no código atual)
    volatilidade_periodo: int = 20  # Período para média móvel de amplitude
    
    # --- Controle de Execução ---
    espera_seg: int = 3             # Delay entre verificações (OnTimer)
    slippage_max: int = 50          # Slippage máximo aceitável em pontos
    
    # --- OTIMIZAÇÃO (Novos Parâmetros) ---
    usar_tp_dinamico: bool = True   # Ativa alvo baseado em Ondas
    tp_dinamico_fator: float = 0.6  # Alvo = 60% da média das últimas 3 ondas (Otimizado)
    
    usar_filtro_volatilidade: bool = True
    filtro_volatilidade_mult: float = 2.0 # Bloqueia se vela atual > 2x média (Otimizado)
    
    def __post_init__(self):
        # Validações básicas
        if self.lote_inicial < 1: self.lote_inicial = 1
        if self.tp_dinamico_fator <= 0: self.tp_dinamico_fator = 0.3
