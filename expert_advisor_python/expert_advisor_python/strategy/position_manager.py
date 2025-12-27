"""
Gerenciamento de Posições
"""

from typing import List, Dict, Optional, Literal
from datetime import datetime
from ..config.parameters import EAParameters


class Position:
    """Representa uma posição aberta"""
    
    def __init__(self, entry_price: float, position_type: Literal['LONG', 'SHORT'],
                 volume: float, tp: float, sl: float, entry_time: datetime, grid_type: str):
        self.entry_time = entry_time
        self.position_type = position_type
        self.contracts: List[float] = [entry_price]  # Preços de entrada de cada contrato
        self.volumes: List[float] = [volume]  # Volumes de cada contrato
        self.tp = tp
        self.sl = sl
        self.grid_type = grid_type
    
    def add_contract(self, entry_price: float, volume: float):
        """Adiciona novo contrato à posição (grid)"""
        self.contracts.append(entry_price)
        self.volumes.append(volume)
    
    def get_average_price(self) -> float:
        """Calcula preço médio ponderado"""
        if len(self.contracts) == 0:
            return 0.0
        
        total_value = sum(price * vol for price, vol in zip(self.contracts, self.volumes))
        total_volume = sum(self.volumes)
        
        if total_volume == 0:
            return sum(self.contracts) / len(self.contracts)
        
        return total_value / total_volume
    
    def get_total_volume(self) -> float:
        """Retorna volume total"""
        return sum(self.volumes)
    
    def get_contracts_count(self) -> int:
        """Retorna número de contratos"""
        return len(self.contracts)


class PositionManager:
    """Gerencia posições abertas"""
    
    def __init__(self, params: EAParameters):
        self.params = params
        self.positions: List[Position] = []
        self.closed_positions: List[Dict] = []
        self.point_value = params.point_value
    
    def create_position(self, entry_price: float, position_type: Literal['LONG', 'SHORT'],
                       volume: float, tp: float, sl: float, entry_time: datetime,
                       grid_type: str) -> Position:
        """Cria uma nova posição"""
        position = Position(entry_price, position_type, volume, tp, sl, entry_time, grid_type)
        self.positions.append(position)
        return position
    
    def add_contract_to_position(self, position: Position, entry_price: float, volume: float):
        """Adiciona contrato a uma posição existente"""
        position.add_contract(entry_price, volume)
    
    def calculate_profit(self, position: Position, current_price: float) -> float:
        """
        Calcula lucro/prejuízo da posição em reais
        Considera múltiplos contratos (grid)
        """
        avg_price = position.get_average_price()
        
        if position.position_type == 'LONG':
            profit_per_point = current_price - avg_price
        else:  # SHORT
            profit_per_point = avg_price - current_price
        
        total_volume = position.get_total_volume()
        total_profit_points = profit_per_point * total_volume
        
        # Converter pontos para reais
        profit_reais = total_profit_points * self.point_value
        
        return profit_reais
    
    def close_position(self, position: Position, exit_price: float, exit_time: datetime,
                      reason: str) -> Dict:
        """Fecha uma posição e registra o trade"""
        profit = self.calculate_profit(position, exit_price)
        
        trade_record = {
            'entry_time': position.entry_time,
            'exit_time': exit_time,
            'entry_price': position.get_average_price(),
            'exit_price': exit_price,
            'type': position.position_type,
            'volume': position.get_total_volume(),
            'contracts': position.get_contracts_count(),
            'profit': profit,
            'reason': reason,
            'grid_type': position.grid_type
        }
        
        self.closed_positions.append(trade_record)
        self.positions.remove(position)
        
        return trade_record
    
    def get_open_positions(self) -> List[Position]:
        """Retorna lista de posições abertas"""
        return self.positions
    
    def has_position(self) -> bool:
        """Verifica se há posição aberta"""
        return len(self.positions) > 0
    
    def get_daily_profit(self, current_date: datetime.date) -> float:
        """Calcula lucro acumulado do dia"""
        daily_trades = [t for t in self.closed_positions 
                       if t['exit_time'].date() == current_date]
        return sum(t['profit'] for t in daily_trades)

