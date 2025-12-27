"""
Geração de sinais de entrada
Equivalente à função OnTimer() do MQL5
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional
from ..config.parameters import EAParameters
from ..data.indicator_calculator import calculate_score_compra, calculate_score_venda, IndicatorCalculator
from ..data.loader import IndicatorLoader


class SignalGenerator:
    """Gera sinais de entrada baseado em indicadores e scores"""
    
    def __init__(self, params: EAParameters, indicator_loader: Optional[IndicatorLoader] = None):
        self.params = params
        self.indicator_loader = indicator_loader
        self.score_history_c = []
        self.score_history_v = []
        self.ks = 0
        self.libera_compra = False
        self.libera_venda = False
        self.indicator_calculator: Optional[IndicatorCalculator] = None
    
    def set_indicator_calculator(self, calculator: IndicatorCalculator):
        """Define o calculador de indicadores"""
        self.indicator_calculator = calculator
    
    def process_timer_event(self, current_data: Dict, use_external_indicators: bool = True) -> Dict[str, bool]:
        """
        Processa evento do timer (equivalente OnTimer())
        Retorna sinais de entrada
        """
        timestamp = current_data['timestamp']
        price = current_data.get('price', current_data.get('close', current_data.get('Close')))
        
        # 1. Carregar/calcular indicadores
        indicators = self.get_current_indicators(timestamp, price, use_external_indicators)
        
        # 2. Usar scores do EA_GLOBAL se disponíveis, senão calcular
        if indicators.get('score_alta') is not None:
            score_c = indicators['score_alta']
        else:
            score_c = self.calculate_score_compra(indicators)
        
        if indicators.get('score_baixa') is not None:
            score_v = indicators['score_baixa']
        else:
            score_v = self.calculate_score_venda(indicators)
        
        # 3. Armazenar histórico
        self.score_history_c.append(score_c)
        self.score_history_v.append(score_v)
        self.ks += 1
        
        # 4. Usar RankDia do EA_GLOBAL se disponível, senão calcular
        if indicators.get('rankdia') is not None:
            rankdia = indicators['rankdia']
        elif self.indicator_calculator:
            rankdia = self.indicator_calculator.calculate_rankdia(price, timestamp)
        else:
            rankdia = 50.0  # Valor padrão se não houver calculador
        
        # 5. Determinar sinais
        signals = self.determine_entry_signals(score_c, score_v, rankdia)
        
        return signals
    
    def get_current_indicators(self, timestamp: pd.Timestamp, price: float, 
                             use_external: bool = True) -> Dict:
        """
        Obtém indicadores atuais (de CSVs externos ou calculados)
        PRIORIDADE: Usar scores do EA_GLOBAL.csv quando disponível
        """
        indicators = {
            'prob_alta': 0.5,
            'ind_c': 0,
            'ind_v': 0,
            'per7': 0,
            'per14': 0,
            'per21': 0,
            'temp_normal': 0,
            'temp_med': 0,
            'temp_filtro': 0,
            'med_mais': 0,
            'med_menos': 0,
            'score_alta': None,  # Score já calculado do EA_GLOBAL
            'score_baixa': None,  # Score já calculado do EA_GLOBAL
            'rankdia': None  # RankDia já calculado do EA_GLOBAL
        }
        
        # PRIORIDADE 1: Tentar carregar scores do EA_GLOBAL (já calculados)
        if use_external and self.indicator_loader:
            try:
                ea_global_data = self.indicator_loader.load_nearest_indicator('EA_GLOBAL', timestamp)
                if ea_global_data:
                    # Usar scores reais do EA_GLOBAL
                    indicators['score_alta'] = ea_global_data.get('Score_Alta', None)
                    indicators['score_baixa'] = ea_global_data.get('Score_Baixa', None)
                    indicators['rankdia'] = ea_global_data.get('RankDia', None)
                    # Também pegar outros dados se disponíveis
                    indicators['prob_alta'] = ea_global_data.get('ProbAltaCorrPond', 0.5)
            except Exception as e:
                pass  # Continuar tentando outros métodos
        
        # PRIORIDADE 2: Tentar carregar de outros CSVs
        if use_external and self.indicator_loader:
            try:
                radar_data = self.indicator_loader.load_nearest_indicator('RADAR', timestamp)
                di_data = self.indicator_loader.load_nearest_indicator('DI_QUANT', timestamp)
                volvol_data = self.indicator_loader.load_nearest_indicator('VOLVOL', timestamp)
                
                if radar_data:
                    indicators['prob_alta'] = radar_data.get('ProbAltaCorrPond', 0.5)
                    indicators['ind_c'] = radar_data.get('Ind_C', 0)
                    indicators['ind_v'] = radar_data.get('Ind_V', 0)
                
                if di_data:
                    indicators['per7'] = di_data.get('Per7', 0)
                    indicators['per14'] = di_data.get('Per14', 0)
                    indicators['per21'] = di_data.get('Per21', 0)
                
                if volvol_data:
                    indicators['temp_normal'] = volvol_data.get('Temp_Normal', 0)
                    indicators['temp_med'] = volvol_data.get('Temp_Med', 0)
                    indicators['temp_filtro'] = volvol_data.get('Temp_Filtro', 0)
                    indicators['ind_c'] = volvol_data.get('Ind_C', 0)
                    indicators['ind_v'] = volvol_data.get('Ind_V', 0)
                    indicators['med_mais'] = volvol_data.get('Med_Mais', 0)
                    indicators['med_menos'] = volvol_data.get('Med_Menos', 0)
            except Exception as e:
                pass  # Usar valores padrão
        
        return indicators
    
    def calculate_score_compra(self, indicators: Dict) -> float:
        """Calcula score de compra"""
        return calculate_score_compra(
            indicators['prob_alta'],
            indicators['ind_c'],
            indicators['ind_v'],
            indicators['per7'],
            indicators['per14'],
            indicators['per21'],
            indicators['temp_normal'],
            indicators['temp_med'],
            indicators['temp_filtro'],
            indicators['med_mais'],
            indicators['med_menos']
        )
    
    def calculate_score_venda(self, indicators: Dict) -> float:
        """Calcula score de venda"""
        return calculate_score_venda(
            indicators['prob_alta'],
            indicators['ind_c'],
            indicators['ind_v'],
            indicators['per7'],
            indicators['per14'],
            indicators['per21'],
            indicators['temp_normal'],
            indicators['temp_med'],
            indicators['temp_filtro'],
            indicators['med_mais'],
            indicators['med_menos']
        )
    
    def determine_entry_signals(self, score_c: float, score_v: float, rankdia: float) -> Dict[str, bool]:
        """
        Determina sinais de entrada baseado em RankDia e scores
        Implementa a lógica completa do OnTimer()
        """
        signals = {
            'libera_compra': False,
            'libera_venda': False,
            'reason': ''
        }
        
        # COMPRA - Região de TOPO
        if rankdia >= self.params.rank_topo:
            # Condição menos restritiva: score_v muito baixo ao invés de exatamente 0
            if score_c >= self.params.score_c_in and score_v < self.params.score_v_out:
                signals['libera_compra'] = True
                signals['libera_venda'] = False
                signals['reason'] = f"COMPRA (Topo): RankDia {rankdia:.1f} >= {self.params.rank_topo} e ScoreC {score_c:.1f} >= {self.params.score_c_in}"
            else:
                if score_c >= self.params.score_c_in:
                    signals['reason'] = f"NEUTRO (Topo): ScoreC OK ({score_c:.1f}) mas ScoreV ({score_v:.1f}) >= {self.params.score_v_out}"
        
        # COMPRA - Região Normal
        else:
            if score_c >= self.params.score_c_in and score_c > score_v * 1.5:
                signals['libera_compra'] = True
                signals['libera_venda'] = False
                signals['reason'] = f"COMPRA (Normal): ScoreC {score_c:.1f} >= {self.params.score_c_in} e > 1.5x ScoreV"
            else:
                 if score_c >= self.params.score_c_in:
                    signals['reason'] = f"NEUTRO (Normal): ScoreC OK ({score_c:.1f}) mas não > 1.5x ScoreV ({score_v:.1f})"
        
        # VENDA - Região de FUNDO
        if rankdia <= self.params.rank_fundo:
            # Condição menos restritiva: score_c muito baixo ao invés de exatamente 0
            if score_v >= self.params.score_v_in and score_c < self.params.score_c_out:
                signals['libera_compra'] = False
                signals['libera_venda'] = True
                signals['reason'] = f"VENDA (Fundo): RankDia {rankdia:.1f} <= {self.params.rank_fundo} e ScoreV {score_v:.1f} >= {self.params.score_v_in}"
            else:
                if score_v >= self.params.score_v_in:
                    signals['reason'] = f"NEUTRO (Fundo): ScoreV OK ({score_v:.1f}) mas ScoreC ({score_c:.1f}) >= {self.params.score_c_out}"
        
        # VENDA - Região Normal
        else:
            # Só avalia venda se não entrou em compra acima (prioridade do código original não é clara, assumindo exclusão mútua)
            if not signals['libera_compra']:
                if score_v >= self.params.score_v_in and score_v > score_c * 1.5:
                    signals['libera_compra'] = False
                    signals['libera_venda'] = True
                    signals['reason'] = f"VENDA (Normal): ScoreV {score_v:.1f} >= {self.params.score_v_in} e > 1.5x ScoreC"
                else:
                    if score_v >= self.params.score_v_in and signals['reason'] == '':
                         signals['reason'] = f"NEUTRO (Normal): ScoreV OK ({score_v:.1f}) mas não > 1.5x ScoreC ({score_c:.1f})"

        # Desativação se ambos scores baixos
        if score_c < self.params.score_c_in and score_v < self.params.score_v_in:
            signals['libera_compra'] = False
            signals['libera_venda'] = False
            signals['reason'] = f"NEUTRO (Scores Baixos): C={score_c:.1f}, V={score_v:.1f} < {self.params.score_c_in}"
        
        # Atualizar flags internas
        self.libera_compra = signals['libera_compra']
        self.libera_venda = signals['libera_venda']
        
        return signals
    
    def is_monotonic(self, array: list, window: int = 3, increasing: bool = True) -> bool:
        """
        Verifica se array é monotônico (crescente ou decrescente)
        Equivalente a IsMonotonic() do MQL5
        """
        if len(array) < window:
            return False
        
        recent = array[-window:]
        
        if increasing:
            return all(recent[i] <= recent[i+1] for i in range(len(recent)-1))
        else:
            return all(recent[i] >= recent[i+1] for i in range(len(recent)-1))
    
    def classify_market(self, score: float) -> str:
        """
        Classifica força do mercado baseado no score
        Equivalente a Classificar() do MQL5
        """
        if score >= 70:
            return "MUITO_FORTE"
        elif score >= 50:
            return "FORTE"
        elif score >= 30:
            return "MODERADO"
        else:
            return "FRACO"

