"""
Processamento de ticks em candles
"""

import pandas as pd
import numpy as np
from typing import Optional, List, Dict


class TickProcessor:
    """Processa ticks e converte em candles"""
    
    def __init__(self, tick_df: pd.DataFrame):
        self.tick_df = tick_df
        self.candles_df: Optional[pd.DataFrame] = None
        # Estado do ZigZag em tempo real (opcional, se formos iterar)
        self.zigzag_pivots = [] 
        self.waves = []
    
    def resample_to_candles(self, frequency: str = '1min') -> pd.DataFrame:
        """
        Agrupa ticks em candles de 1 minuto
        Calcula OHLCV (Open, High, Low, Close, Volume)
        
        Se os dados já estiverem em candles (M1), apenas retorna ou ajusta o formato.
        """
        if self.tick_df is None or len(self.tick_df) == 0:
            raise ValueError("DataFrame de ticks está vazio")
        
        # Verificar se já temos colunas OHLC (Open, High, Low, Close)
        # Se sim, assumimos que os dados já são candles
        required_ohlc = ['Open', 'High', 'Low', 'Close']
        has_ohlc = all(col in self.tick_df.columns for col in required_ohlc)
        
        if has_ohlc:
            # Dados já são candles, apenas garantir a coluna Volume
            self.candles_df = self.tick_df.copy()
            if 'Volume' not in self.candles_df.columns:
                self.candles_df['Volume'] = 1 # Volume padrão se não existir
            
            # Remover linhas com NaN
            self.candles_df = self.candles_df.dropna()
            return self.candles_df

        # Se não tiver OHLC, assume que é Ticks e precisa de resample
        # Garantir que temos coluna de preço
        # Fallback para nomes antigos se necessário
        price_col = 'Close' if 'Close' in self.tick_df.columns else '<LAST>'
        
        if price_col not in self.tick_df.columns:
             # Tentar mapear manualmente se necessário
             if '<LAST>' in self.tick_df.columns:
                 price_col = '<LAST>'
             else:
                raise ValueError(f"Coluna de preço ({price_col} ou <LAST>) não encontrada.")
        
        # Criar série de preços
        price_series = self.tick_df[price_col]
        
        vol_col = 'Volume' if 'Volume' in self.tick_df.columns else '<VOLUME>'
        volume_series = self.tick_df[vol_col] if vol_col in self.tick_df.columns else pd.Series(1, index=self.tick_df.index)
        
        # Resample para candles
        ohlc = price_series.resample(frequency).ohlc()
        volume = volume_series.resample(frequency).sum()
        
        # Combinar
        self.candles_df = pd.DataFrame({
            'Open': ohlc['open'],
            'High': ohlc['high'],
            'Low': ohlc['low'],
            'Close': ohlc['close'],
            'Volume': volume
        })
        
        # Remover linhas com NaN
        self.candles_df = self.candles_df.dropna()
        
        return self.candles_df
    
    def calculate_volatility(self, period: int = 20) -> pd.Series:
        """
        Calcula volatilidade média dos candles (amplitude média)
        """
        if self.candles_df is None:
            self.resample_to_candles()
        
        amplitude = self.candles_df['High'] - self.candles_df['Low']
        volatility = amplitude.rolling(window=period).mean()
        
        return volatility
    
    def calculate_zigzag(self, deviation_percent: float = 0.10):
        """
        Calcula pivôs ZigZag e anota no DataFrame.
        Esta função pré-calcula para todo o histórico.
        """
        if self.candles_df is None:
            self.resample_to_candles()
            
        prices = self.candles_df['Close'].values
        dates = self.candles_df.index
        
        pivots = [] # (index, price, type, date)
        
        trend = 0 # 1: up, -1: down
        last_pivot_price = prices[0]
        last_pivot_idx = 0
        
        pivots.append({'idx': 0, 'price': prices[0], 'type': 'start', 'date': dates[0]})
        
        # Listas para armazenar dados por candle
        wave_amplitudes = np.zeros(len(prices))
        wave_directions = np.zeros(len(prices))
        
        for i in range(1, len(prices)):
            current_price = prices[i]
            change = (current_price - last_pivot_price) / last_pivot_price * 100
            
            if trend == 0:
                if change >= deviation_percent:
                    trend = 1
                    last_pivot_idx = i
                    last_pivot_price = current_price
                elif change <= -deviation_percent:
                    trend = -1
                    last_pivot_idx = i
                    last_pivot_price = current_price
            
            elif trend == 1: # Alta
                if current_price > last_pivot_price:
                    last_pivot_idx = i
                    last_pivot_price = current_price
                elif change <= -deviation_percent:
                    # Reversão confirmada
                    pivots.append({'idx': last_pivot_idx, 'price': last_pivot_price, 'type': 'high', 'date': dates[last_pivot_idx]})
                    
                    # Calcular amplitude da onda que acabou de fechar
                    prev_pivot = pivots[-2]
                    amp = abs(last_pivot_price - prev_pivot['price'])
                    
                    # Preencher histórico (da data do pivô até agora)
                    # Nota: Em tempo real, só saberíamos isso AGORA. 
                    # Para simulação, vamos armazenar o valor da ÚLTIMA onda fechada
                    trend = -1
                    last_pivot_price = current_price
                    last_pivot_idx = i
                    
            elif trend == -1: # Baixa
                if current_price < last_pivot_price:
                    last_pivot_idx = i
                    last_pivot_price = current_price
                elif change >= deviation_percent:
                    # Reversão confirmada
                    pivots.append({'idx': last_pivot_idx, 'price': last_pivot_price, 'type': 'low', 'date': dates[last_pivot_idx]})
                    
                    trend = 1
                    last_pivot_price = current_price
                    last_pivot_idx = i

        self.zigzag_pivots = pivots
        
        # Converter pivôs em DataFrame de Ondas para consulta rápida
        waves = []
        for k in range(len(pivots)-1):
            waves.append({
                'end_date': pivots[k+1]['date'],
                'amplitude': abs(pivots[k+1]['price'] - pivots[k]['price']),
                'type': 'UP' if pivots[k+1]['price'] > pivots[k]['price'] else 'DOWN'
            })
        
        self.waves_df = pd.DataFrame(waves)
        if not self.waves_df.empty:
            self.waves_df.set_index('end_date', inplace=True)
            
        return pivots

    def get_last_closed_wave_amplitude(self, current_time) -> float:
        """
        Retorna a amplitude da última onda FECHADA antes de current_time.
        """
        if not hasattr(self, 'waves_df') or self.waves_df.empty:
            return 0.0
            
        # Filtrar ondas que terminaram antes ou no momento atual
        past_waves = self.waves_df[self.waves_df.index <= current_time]
        
        if past_waves.empty:
            return 0.0
            
        return past_waves.iloc[-1]['amplitude']

    def get_average_wave_amplitude(self, current_time, window: int = 3) -> float:
        """
        Retorna média das últimas N ondas fechadas.
        """
        if not hasattr(self, 'waves_df') or self.waves_df.empty:
            return 0.0
            
        past_waves = self.waves_df[self.waves_df.index <= current_time]
        
        if len(past_waves) < 1:
            return 0.0
            
        return past_waves.tail(window)['amplitude'].mean()

    def round_to_nearest_5(self, value: float) -> float:
        """
        Arredonda para o múltiplo de 5 mais próximo
        Equivalente a RoundToNearest5() do MQL5
        """
        if pd.isna(value) or np.isnan(value): return 0.0
        return round(value / 5.0) * 5.0
    
    def get_candles(self) -> pd.DataFrame:
        """Retorna DataFrame de candles"""
        if self.candles_df is None:
            self.resample_to_candles()
        return self.candles_df
