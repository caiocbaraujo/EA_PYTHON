"""
Condições de Saída (OUT)
Implementa todas as condições de fechamento de posições
"""

from typing import Tuple, Optional, Dict
from datetime import datetime
from ..config.parameters import EAParameters
from .position_manager import Position, PositionManager


class ExitConditions:
    """Gerencia todas as condições de saída do EA"""
    
    def __init__(self, params: EAParameters, position_manager: PositionManager):
        self.params = params
        self.position_manager = position_manager
    
    def check_exit_conditions(self, position: Position, current_data: Dict, 
                             scores: Dict) -> Tuple[bool, Optional[str]]:
        """
        Verifica todas as condições de saída
        Retorna (deve_fechar, motivo)
        """
        profit = self.position_manager.calculate_profit(position, current_data['price'])
        volume = position.get_contracts_count()
        avg_price = position.get_average_price()
        
        if position.position_type == 'LONG':
            return self.check_exit_compra(profit, volume, scores, current_data, position, avg_price)
        else:
            return self.check_exit_venda(profit, volume, scores, current_data, position, avg_price)
    
    def check_exit_compra(self, profit: float, volume: int, scores: Dict,
                          current_data: Dict, position: Position, avg_price: float) -> Tuple[bool, Optional[str]]:
        """
        Implementa todas as condições de saída para COMPRA
        """
        score_c = scores.get('score_c', 0)
        score_v = scores.get('score_v', 0)
        price = current_data['price']
        dist_open = price - avg_price
        amp_in = current_data.get('amp_in', 0)
        
        # Condição 1: Reversão de sinal com lucro
        if score_v >= self.params.score_v_in and profit > self.params.lucro_min and score_c < self.params.score_c_in:
            return True, "Reversão de sinal com lucro"
        
        # Condição 2: Fraqueza de compra com força de venda
        if score_c < self.params.score_c_in and score_v >= self.params.score_v_out and volume >= 3 and profit >= self.params.lucro_min:
            return True, "Fraqueza de compra com força de venda"
        
        # Condição 3: Dominância de venda (30% superior)
        if score_v > score_c * 1.3 and profit >= self.params.lucro_min:
            return True, "Dominância de venda"
        
        # Condição 4: Score de compra zerado
        if score_c == 0 and profit >= self.params.lucro_min and score_v > 0:
            return True, "Score de compra zerado"
        
        # Condição 5: Distância excessiva da entrada
        if amp_in > 0 and dist_open >= 1.5 * amp_in and profit >= self.params.lucro_min:
            return True, "Distância excessiva da entrada"
        
        # Condição 6: Lucro ampliado com fraqueza
        if score_c < self.params.score_c_in and profit >= 1.2 * self.params.lucro_min and score_v > 0 and score_c <= self.params.score_c_out:
            return True, "Lucro ampliado com fraqueza"
        
        # Condição 7: Breakeven com reversão
        if score_v >= self.params.score_v_in and score_c < self.params.score_c_out and volume >= self.params.num_cts_min and profit > 0:
            return True, "Breakeven com reversão"
        
        # Condição 8: Preço médio não melhora (simplificado)
        ve_1 = current_data.get('ve_1', avg_price)  # Preço médio esperado
        if (ve_1 - avg_price) >= 0 and price > avg_price and profit > self.params.lucro_min and volume == 1:
            return True, "Preço médio não melhora"
        
        # Condição 9: Equilíbrio de scores
        if abs(score_v - score_c) <= 0.5 and profit >= self.params.lucro_min * 0.8 and volume > 2:
            return True, "Equilíbrio de scores"
        
        # Condição 10: Lucro para melhorar preço médio
        if profit >= 2.1 * self.params.lucro_min and volume >= 3:
            return True, "Lucro para melhorar preço médio"
        
        # Condição 11: Breakeven com muitos contratos
        if profit > 0 and volume >= 5 and score_c <= self.params.score_c_in:
            return True, "Breakeven com muitos contratos"
        
        # STOP LOSS - Condição 1: Dominância extrema de venda (70% superior)
        if score_v >= score_c * 1.7 and volume >= self.params.num_cts_min:
            return True, "Stop Loss - Dominância extrema de venda"
        
        # STOP LOSS - Condição 2: Venda forte com compra zerada
        if score_v >= self.params.score_v_out and score_c == 0:
            return True, "Stop Loss - Venda forte com compra zerada"
        
        # STOP LOSS - Condição 3: Compra muito fraca com venda presente
        if score_c <= self.params.score_c_out and score_v > score_c:
            return True, "Stop Loss - Compra muito fraca"
        
        return False, None
    
    def check_exit_venda(self, profit: float, volume: int, scores: Dict,
                        current_data: Dict, position: Position, avg_price: float) -> Tuple[bool, Optional[str]]:
        """
        Implementa todas as condições de saída para VENDA (simétricas à compra)
        """
        score_c = scores.get('score_c', 0)
        score_v = scores.get('score_v', 0)
        price = current_data['price']
        dist_open = avg_price - price  # Invertido para venda
        amp_in = current_data.get('amp_in', 0)
        
        # Condição 1: Reversão de sinal com lucro
        if score_c >= self.params.score_c_in and profit > self.params.lucro_min and score_v < self.params.score_v_in:
            return True, "Reversão de sinal com lucro"
        
        # Condição 2: Fraqueza de venda com força de compra
        if score_v < self.params.score_v_in and score_c >= self.params.score_c_out and volume >= self.params.num_cts_min and profit >= self.params.lucro_min:
            return True, "Fraqueza de venda com força de compra"
        
        # Condição 3: Dominância de compra (30% superior)
        if score_c > score_v * 1.3 and profit >= self.params.lucro_min:
            return True, "Dominância de compra"
        
        # Condição 4: Score de venda zerado
        if score_v == 0 and profit >= self.params.lucro_min and score_c > 0:
            return True, "Score de venda zerado"
        
        # Condição 5: Distância excessiva da entrada
        if amp_in > 0 and abs(dist_open) >= 1.5 * amp_in and profit >= self.params.lucro_min:
            return True, "Distância excessiva da entrada"
        
        # Condição 6: Lucro ampliado com fraqueza
        if score_v < self.params.score_v_in and profit >= 1.2 * self.params.lucro_min and score_c > 0 and score_v <= self.params.score_v_out:
            return True, "Lucro ampliado com fraqueza"
        
        # Condição 7: Breakeven com reversão
        if score_c >= self.params.score_c_in and score_v < self.params.score_v_out and volume >= self.params.num_cts_min and profit > 0:
            return True, "Breakeven com reversão"
        
        # Condição 8: Preço médio não melhora
        ve_1 = current_data.get('ve_1', avg_price)
        if (avg_price - ve_1) >= 0 and price < avg_price and profit > self.params.lucro_min and volume == 1:
            return True, "Preço médio não melhora"
        
        # Condição 9: Equilíbrio de scores
        if abs(score_v - score_c) <= 0.5 and profit >= self.params.lucro_min * 0.8 and volume > 2:
            return True, "Equilíbrio de scores"
        
        # Condição 10: Lucro para melhorar preço médio
        if profit >= 2.1 * self.params.lucro_min and volume >= 3:
            return True, "Lucro para melhorar preço médio"
        
        # Condição 11: Breakeven com muitos contratos
        if profit > 0 and volume >= 5 and score_v <= self.params.score_v_in:
            return True, "Breakeven com muitos contratos"
        
        # STOP LOSS - Condição 1: Dominância extrema de compra (70% superior)
        if score_c >= score_v * 1.7 and volume >= self.params.num_cts_min:
            return True, "Stop Loss - Dominância extrema de compra"
        
        # STOP LOSS - Condição 2: Compra forte com venda zerada
        if score_c >= self.params.score_c_out and score_v == 0:
            return True, "Stop Loss - Compra forte com venda zerada"
        
        # STOP LOSS - Condição 3: Venda muito fraca com compra presente
        if score_v <= self.params.score_v_out and score_c > score_v:
            return True, "Stop Loss - Venda muito fraca"
        
        return False, None

