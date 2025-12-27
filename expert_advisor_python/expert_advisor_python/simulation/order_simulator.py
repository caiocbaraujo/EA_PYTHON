"""
Simulação de Execução de Ordens
"""

from typing import Dict, Optional
from datetime import datetime
from ..strategy.grid_manager import GridManager
from ..strategy.position_manager import Position, PositionManager


class OrderSimulator:
    """Simula execução de ordens baseado em ticks/candles"""
    
    def __init__(self, position_manager: PositionManager):
        self.position_manager = position_manager
    
    def check_order_execution(self, order: Dict, current_tick: Dict) -> bool:
        """
        Verifica se uma ordem foi executada baseado no tick/candle atual
        """
        if order['status'] != 'PENDING':
            return False
        
        current_price = current_tick.get('LAST', current_tick.get('last', current_tick.get('Close', current_tick.get('close'))))
        high = current_tick.get('High', current_tick.get('high'))
        low = current_tick.get('Low', current_tick.get('low'))
        
        order_price = order['price']
        
        if order['type'] == 'BUY_LIMIT':
            # Ordem de compra executa se preço desceu até o nível (ou tocou)
            # Verificar se o preço mínimo do período tocou o nível da ordem
            return low <= order_price
        elif order['type'] == 'SELL_LIMIT':
            # Ordem de venda executa se preço subiu até o nível (ou tocou)
            # Verificar se o preço máximo do período tocou o nível da ordem
            return high >= order_price
        
        return False
    
    def execute_order(self, order: Dict, execution_price: float, timestamp: datetime,
                     grid_manager: GridManager) -> Optional[Position]:
        """
        Executa uma ordem e cria/adiciona à posição
        """
        order['status'] = 'EXECUTED'
        order['execution_time'] = timestamp
        order['execution_price'] = execution_price
        
        # Verificar se já existe posição do mesmo tipo
        open_positions = self.position_manager.get_open_positions()
        existing_position = None
        
        for pos in open_positions:
            if pos.position_type == ('LONG' if order['type'] == 'BUY_LIMIT' else 'SHORT'):
                if pos.grid_type == grid_manager.grid_type:
                    existing_position = pos
                    break
        
        if existing_position:
            # Adicionar contrato à posição existente
            self.position_manager.add_contract_to_position(
                existing_position,
                execution_price,
                order['volume']
            )
            return existing_position
        else:
            # Criar nova posição
            position_type = 'LONG' if order['type'] == 'BUY_LIMIT' else 'SHORT'
            position = self.position_manager.create_position(
                execution_price,
                position_type,
                order['volume'],
                order['tp'],
                order['sl'],
                timestamp,
                grid_manager.grid_type
            )
            return position
    
    def check_take_profit(self, position: Position, current_price: float) -> bool:
        """
        Verifica se Take Profit foi atingido
        """
        if position.position_type == 'LONG':
            return current_price >= position.tp
        else:  # SHORT
            return current_price <= position.tp
    
    def check_stop_loss(self, position: Position, current_price: float) -> bool:
        """
        Verifica se Stop Loss foi atingido
        """
        if position.position_type == 'LONG':
            return current_price <= position.sl
        else:  # SHORT
            return current_price >= position.sl

