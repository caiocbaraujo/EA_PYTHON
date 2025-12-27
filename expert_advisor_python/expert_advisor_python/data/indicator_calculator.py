"""
Cálculo de indicadores técnicos
"""

import pandas as pd
import numpy as np
from typing import Optional, Dict


class IndicatorCalculator:
    """Calcula indicadores técnicos necessários para o EA"""
    
    def __init__(self, candles_df: pd.DataFrame):
        self.candles_df = candles_df
        self.daily_min = {}
        self.daily_max = {}
    
    def calculate_rankdia(self, price: float, timestamp: pd.Timestamp) -> float:
        """
        Calcula RankDia: posição relativa entre mínima e máxima do dia
        Retorna: 0-100 (0 = mínima, 100 = máxima)
        """
        date_key = timestamp.date()
        
        # Atualizar mínima e máxima do dia se necessário
        if date_key not in self.daily_min:
            day_data = self.candles_df[self.candles_df.index.date == date_key]
            if len(day_data) > 0:
                self.daily_min[date_key] = day_data['Low'].min()
                self.daily_max[date_key] = day_data['High'].max()
            else:
                # Se não há dados ainda, usar preço atual
                self.daily_min[date_key] = price
                self.daily_max[date_key] = price
        
        # Atualizar se necessário
        if price < self.daily_min[date_key]:
            self.daily_min[date_key] = price
        if price > self.daily_max[date_key]:
            self.daily_max[date_key] = price
        
        min_day = self.daily_min[date_key]
        max_day = self.daily_max[date_key]
        
        if max_day == min_day:
            return 50.0
        
        rankdia = ((price - min_day) / (max_day - min_day)) * 100
        return rankdia
    
    def calculate_candle_volatility(self, period: int = 20) -> pd.Series:
        """
        Calcula volatilidade média dos candles
        Retorna amplitude média (High - Low)
        """
        amplitude = self.candles_df['High'] - self.candles_df['Low']
        volatility = amplitude.rolling(window=period).mean()
        return volatility
    
    def get_daily_extremes(self, timestamp: pd.Timestamp) -> Dict[str, float]:
        """
        Retorna mínima e máxima do dia para um timestamp
        """
        date_key = timestamp.date()
        
        if date_key not in self.daily_min:
            day_data = self.candles_df[self.candles_df.index.date == date_key]
            if len(day_data) > 0:
                self.daily_min[date_key] = day_data['Low'].min()
                self.daily_max[date_key] = day_data['High'].max()
            else:
                current_price = self.candles_df.loc[timestamp, 'Close'] if timestamp in self.candles_df.index else self.candles_df['Close'].iloc[-1]
                self.daily_min[date_key] = current_price
                self.daily_max[date_key] = current_price
        
        return {
            'min': self.daily_min[date_key],
            'max': self.daily_max[date_key]
        }


def calculate_score_compra(prob_alta: float, ind_c: float, ind_v: float,
                           per7: float, per14: float, per21: float,
                           temp_normal: float, temp_med: float, temp_filtro: float,
                           med_mais: float, med_menos: float) -> float:
    """
    Calcula score normalizado de compra (0-100)
    NOTA: Esta é uma implementação aproximada. A função original não está visível.
    Será necessário ajustar os pesos baseado em análise dos dados históricos.
    """
    # Pesos aproximados (devem ser ajustados baseado em análise)
    score = 0.0
    
    # Probabilidade de alta (peso alto)
    score += prob_alta * 30.0
    
    # Indicadores de compra/venda
    score += (ind_c / (ind_c + ind_v + 1)) * 20.0 if (ind_c + ind_v) > 0 else 0
    
    # Indicadores percentuais (momentum)
    score += (per7 + per14 + per21) / 3.0 * 20.0
    
    # Temperatura/volatilidade (normalizada)
    if temp_normal > 0:
        score += (temp_normal / 100.0) * 15.0
    
    # Médias de temperatura
    if med_mais > 0 and med_menos > 0:
        temp_avg = (med_mais + med_menos) / 2.0
        score += (temp_avg / 100.0) * 15.0
    
    # Normalizar para 0-100
    score = max(0, min(100, score))
    
    return score


def calculate_score_venda(prob_alta: float, ind_c: float, ind_v: float,
                          per7: float, per14: float, per21: float,
                          temp_normal: float, temp_med: float, temp_filtro: float,
                          med_mais: float, med_menos: float) -> float:
    """
    Calcula score normalizado de venda (0-100)
    NOTA: Similar à função de compra, mas invertida
    """
    # Para venda, usamos lógica inversa
    score = 0.0
    
    # Probabilidade de baixa (inversa da alta)
    score += (1.0 - prob_alta) * 30.0
    
    # Indicadores de venda
    score += (ind_v / (ind_c + ind_v + 1)) * 20.0 if (ind_c + ind_v) > 0 else 0
    
    # Indicadores percentuais negativos (momentum de baixa)
    per_avg = (per7 + per14 + per21) / 3.0
    if per_avg < 0:
        score += abs(per_avg) * 20.0
    
    # Temperatura/volatilidade
    if temp_normal > 0:
        score += (temp_normal / 100.0) * 15.0
    
    # Médias de temperatura
    if med_mais > 0 and med_menos > 0:
        temp_avg = (med_mais + med_menos) / 2.0
        score += (temp_avg / 100.0) * 15.0
    
    # Normalizar para 0-100
    score = max(0, min(100, score))
    
    return score

