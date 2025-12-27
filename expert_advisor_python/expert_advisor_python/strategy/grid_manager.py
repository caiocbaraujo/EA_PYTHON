"""
Gerenciamento de Grid Trading
"""

import numpy as np
from typing import List, Dict, Optional, Literal
from ..config.parameters import EAParameters


class GridManager:
    """Gerencia criação e manutenção de grids de ordens"""
    
    def __init__(self, params: EAParameters):
        self.params = params
        self.grid_orders: List[Dict] = []
        self.grid_type: Optional[Literal['COMPRA', 'VENDA']] = None
        self.amp_in: Optional[float] = None
        self.pts_tp: Optional[float] = None
        self.entry_price: Optional[float] = None
        self.ve: List[float] = []  # Preços das ordens do grid
        self.vt: List[float] = []  # Take profits
        self.vs: List[float] = []  # Stop losses
    
    def calculate_grid_amplitude(self, volatility: float) -> float:
        """
        Calcula amplitude do grid baseado na volatilidade e multiplicador
        """
        # Proteção contra NaN ou valores inválidos
        if volatility is None or (isinstance(volatility, float) and np.isnan(volatility)) or volatility <= 0:
            volatility = 50.0 # Valor padrão seguro
            
        if self.params.gm == 'X10_GRID':
            amp = volatility * 1.0
        elif self.params.gm == 'X12_GRID':
            amp = volatility * 1.2
        elif self.params.gm == 'X15_GRID':
            amp = volatility * 1.5
        elif self.params.gm == 'X20_GRID':
            amp = volatility * 2.0
        else:
            amp = volatility * 1.5  # Padrão
        
        # Arredondar para múltiplo de 5
        return self.round_to_nearest_5(amp)
    
    def create_grid(self, entry_price: float, direction: Literal['COMPRA', 'VENDA'], 
                   volatility: float, tp_custom: Optional[int] = None) -> List[Dict]:
        """
        Cria grid de ordens baseado na volatilidade
        Equivalente a linhasGradienteLiniar() do MQL5
        """
        self.entry_price = entry_price
        self.grid_type = direction
        
        # Calcular amplitude do grid
        self.amp_in = self.calculate_grid_amplitude(volatility)
        
        # Definir TP (padrão ou customizado)
        if tp_custom is not None:
             self.pts_tp = float(tp_custom)
        else:
             self.pts_tp = self.round_to_nearest_5(self.amp_in * self.params.mult_tp)
        
        # Criar 5 ordens em grid
        self.grid_orders = []
        self.ve = []
        self.vt = []
        self.vs = []
        
        for i in range(5):
            if direction == "COMPRA":
                price = entry_price - (i * self.amp_in)
                tp = price + self.pts_tp
                sl = price - self.params.pts_stop
                order_type = 'BUY_LIMIT'
            else:  # VENDA
                price = entry_price + (i * self.amp_in)
                tp = price - self.pts_tp
                sl = price + self.params.pts_stop
                order_type = 'SELL_LIMIT'
            
            order = {
                'type': order_type,
                'price': price,
                'volume': self.params.num_lotes,
                'tp': tp,
                'sl': sl,
                'status': 'PENDING',
                'index': i
            }
            
            self.grid_orders.append(order)
            self.ve.append(price)
            self.vt.append(tp)
            self.vs.append(sl)
        
        return self.grid_orders
    
    def round_to_nearest_5(self, value: float) -> float:
        """Arredonda para múltiplo de 5"""
        return round(value / 5.0) * 5.0
    
    def cancel_all_orders(self):
        """Cancela todas as ordens pendentes"""
        for order in self.grid_orders:
            if order['status'] == 'PENDING':
                order['status'] = 'CANCELLED'
    
    def get_pending_orders_count(self) -> int:
        """Retorna número de ordens pendentes"""
        return sum(1 for order in self.grid_orders if order['status'] == 'PENDING')
    
    def reset(self):
        """Reseta o grid"""
        self.grid_orders = []
        self.grid_type = None
        self.amp_in = None
        self.pts_tp = None
        self.entry_price = None
        self.ve = []
        self.vt = []
        self.vs = []

