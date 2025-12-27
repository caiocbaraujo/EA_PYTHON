import pandas as pd
import numpy as np
import os
import sys
from datetime import datetime
import glob

# Adicionar diretório pai ao path
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(current_dir))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from expert_advisor_python.data.loader import TickDataLoader, IndicatorLoader

class VolatilityElliottAnalyzer:
    def __init__(self, base_path):
        self.base_path = base_path
        self.df_merged = None
        self.waves = []

    def load_data(self):
        """Carrega e consolida dados de Candles e Scores"""
        # Verificar se existe pasta metalogs
        metalogs_path = os.path.join(self.base_path, "metalogs")
        if os.path.exists(metalogs_path):
            data_path = metalogs_path
        else:
            data_path = self.base_path
        
        print(f"Carregando dados de: {data_path}")
        
        # 1. Carregar Candles (OHLC.csv em metalogs ou dados2.csv/dados.csv na raiz)
        main_data_path = os.path.join(metalogs_path, "OHLC.csv")
        if not os.path.exists(main_data_path):
            main_data_path = os.path.join(self.base_path, "dados2.csv")
        if not os.path.exists(main_data_path):
            main_data_path = os.path.join(self.base_path, "dados.csv")
            
        loader = TickDataLoader(main_data_path)
        self.df_merged = loader.load_csv()
        
        # Garantir index datetime
        if not isinstance(self.df_merged.index, pd.DatetimeIndex):
            self.df_merged.index = pd.to_datetime(self.df_merged.index)
            
        # Calcular Amplitude da Vela (Micro Volatilidade)
        self.df_merged['Candle_Amp'] = self.df_merged['High'] - self.df_merged['Low']
        self.df_merged['Candle_Body'] = abs(self.df_merged['Close'] - self.df_merged['Open'])
        
        # 2. Carregar Indicadores (Scores)
        # Identificar datas disponíveis nos dados principais
        dates = sorted(list(set(self.df_merged.index.date)))
        
        all_indicators = []
        
        for d in dates:
            date_str = d.strftime('%Y.%m.%d')
            ea_file = os.path.join(data_path, f"EA_GLOBAL_{date_str}.csv")
            
            if os.path.exists(ea_file):
                print(f"  Carregando indicadores de {date_str}...")
                try:
                    df_ea = pd.read_csv(ea_file, sep=';')
                    
                    # Identificar formato de data
                    if 'DataHora' in df_ea.columns:
                         df_ea['datetime'] = pd.to_datetime(df_ea['DataHora'], format='%Y.%m.%d %H:%M:%S')
                    elif '<DATE>' in df_ea.columns and '<TIME>' in df_ea.columns:
                        df_ea['datetime'] = pd.to_datetime(
                            df_ea['<DATE>'].astype(str) + ' ' + df_ea['<TIME>'].astype(str),
                            format='%Y.%m.%d %H:%M:%S'
                        )
                    
                    if 'datetime' in df_ea.columns:
                        df_ea.set_index('datetime', inplace=True)
                        
                        # ALINHAMENTO: Arredondar para minuto para bater com candles
                        df_ea.index = df_ea.index.floor('1min')
                        # Remover duplicatas do mesmo minuto (fica com o último valor)
                        df_ea = df_ea[~df_ea.index.duplicated(keep='last')]
                        
                        # Selecionar colunas de interesse
                        cols = ['Score_Alta', 'Score_Baixa', 'RankDia']
                        cols = [c for c in cols if c in df_ea.columns]
                        
                        all_indicators.append(df_ea[cols])
                except Exception as e:
                    print(f"  Erro ao ler {ea_file}: {e}")
        
        if all_indicators:
            df_indicators = pd.concat(all_indicators)
            # Merge com dados de preço (left join para manter candles mesmo sem score)
            self.df_merged = self.df_merged.join(df_indicators, how='left')
            
            # Preencher ffill para scores (assumindo que score persiste até mudar)
            self.df_merged[['Score_Alta', 'Score_Baixa', 'RankDia']] = self.df_merged[['Score_Alta', 'Score_Baixa', 'RankDia']].fillna(method='ffill')
            self.df_merged = self.df_merged.dropna() # Remover NaN inicial
            
        print(f"Dados consolidados: {len(self.df_merged)} linhas.")

    def identify_zigzag_waves(self, deviation_percent=0.15):
        """
        Identifica ondas (Swing Highs/Lows) usando lógica ZigZag simplificada.
        deviation_percent: Variação mínima % para considerar uma nova perna.
        """
        print("Identificando Ondas de Mercado (Proxy Elliott)...")
        
        df = self.df_merged.copy()
        prices = df['Close'].values
        dates = df.index
        
        pivots = [] # (index, price, type: 'high'/'low')
        
        # Estado inicial
        trend = 0 # 1: up, -1: down
        last_pivot_price = prices[0]
        last_pivot_idx = 0
        
        pivots.append((0, prices[0], 'start'))
        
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
            
            elif trend == 1: # Tendência de Alta
                if current_price > last_pivot_price:
                    # Novo High na mesma perna
                    last_pivot_idx = i
                    last_pivot_price = current_price
                elif change <= -deviation_percent:
                    # Reversão para Baixa (Pivô de Alta confirmado)
                    pivots.append((last_pivot_idx, last_pivot_price, 'high'))
                    trend = -1
                    last_pivot_price = current_price
                    last_pivot_idx = i
                    
            elif trend == -1: # Tendência de Baixa
                if current_price < last_pivot_price:
                    # Novo Low na mesma perna
                    last_pivot_idx = i
                    last_pivot_price = current_price
                elif change >= deviation_percent:
                    # Reversão para Alta (Pivô de Baixa confirmado)
                    pivots.append((last_pivot_idx, last_pivot_price, 'low'))
                    trend = 1
                    last_pivot_price = current_price
                    last_pivot_idx = i
        
        # Adicionar último ponto
        pivots.append((len(prices)-1, prices[-1], 'end'))
        
        # Processar Ondas
        self.waves = []
        
        for k in range(len(pivots)-1):
            start_idx = pivots[k][0]
            end_idx = pivots[k+1][0]
            
            wave_slice = df.iloc[start_idx:end_idx+1]
            
            wave_type = 'UP' if pivots[k+1][1] > pivots[k][1] else 'DOWN'
            amplitude = abs(pivots[k+1][1] - pivots[k][1])
            duration_minutes = len(wave_slice)
            
            # Volatilidade Média das Velas DENTRO da onda
            avg_candle_amp = wave_slice['Candle_Amp'].mean()
            
            # Scores no INÍCIO da onda (gatilho potencial)
            start_score_c = df.iloc[start_idx]['Score_Alta'] if 'Score_Alta' in df.columns else 0
            start_score_v = df.iloc[start_idx]['Score_Baixa'] if 'Score_Baixa' in df.columns else 0
            
            wave_data = {
                'Type': wave_type,
                'Start_Time': df.index[start_idx],
                'End_Time': df.index[end_idx],
                'Amplitude_Points': amplitude,
                'Duration_Min': duration_minutes,
                'Velocity': amplitude / duration_minutes if duration_minutes > 0 else 0,
                'Avg_Candle_Vol': avg_candle_amp,
                'Start_Score_C': start_score_c,
                'Start_Score_V': start_score_v
            }
            self.waves.append(wave_data)
            
        print(f"Ondas identificadas: {len(self.waves)}")

    def generate_stats(self):
        """Gera estatísticas para o relatório"""
        if not self.waves:
            return pd.DataFrame()
        
        df_waves = pd.DataFrame(self.waves)
        
        # Separar Alta e Baixa
        up_waves = df_waves[df_waves['Type'] == 'UP']
        down_waves = df_waves[df_waves['Type'] == 'DOWN']
        
        print("\n=== ESTATÍSTICAS GERAIS ===")
        print(f"Média Amplitude Onda Alta: {up_waves['Amplitude_Points'].mean():.2f}")
        print(f"Média Amplitude Onda Baixa: {down_waves['Amplitude_Points'].mean():.2f}")
        print(f"Média Volatilidade Candle (Geral): {self.df_merged['Candle_Amp'].mean():.2f}")
        
        # Correlação Score vs Onda
        corr_up = up_waves[['Start_Score_C', 'Amplitude_Points', 'Velocity', 'Avg_Candle_Vol']].corr()
        corr_down = down_waves[['Start_Score_V', 'Amplitude_Points', 'Velocity', 'Avg_Candle_Vol']].corr()
        
        print("\n=== CORRELAÇÃO SCORE COMPRA vs ONDAS DE ALTA ===")
        print(corr_up['Start_Score_C'])
        
        print("\n=== CORRELAÇÃO SCORE VENDA vs ONDAS DE BAIXA ===")
        print(corr_down['Start_Score_V'])
        
        # Salvar para CSV para uso no relatório LaTeX
        output_file = os.path.join(self.base_path, "analise_ondas_elliott.csv")
        df_waves.to_csv(output_file, index=False)
        print(f"Dados detalhados salvos em: {output_file}")
        
        return df_waves, corr_up, corr_down

if __name__ == "__main__":
    analyzer = VolatilityElliottAnalyzer(parent_dir)
    analyzer.load_data()
    analyzer.identify_zigzag_waves(deviation_percent=0.10) # 0.10% para capturar ondas médias intraday
    analyzer.generate_stats()

