"""
Carregamento de dados CSV
"""

import pandas as pd
import os
from datetime import datetime
from typing import Optional, Dict
import glob


class TickDataLoader:
    """Carrega dados de tick do arquivo dados.csv"""
    
    def __init__(self, filepath: str):
        self.filepath = filepath
        self.df: Optional[pd.DataFrame] = None
    
    def load_csv(self) -> pd.DataFrame:
        """
        Carrega arquivo CSV de dados (Ticks ou Candles)
        Formato esperado (dados2.csv): <DATE> <TIME> <OPEN> <HIGH> <LOW> <CLOSE> <TICKVOL> <VOL> <SPREAD>
        """
        try:
            # Ler CSV com separador de tabulação (formato dados2.csv)
            # Tentativa 1: Formato Novo (Tabulação, cabeçalhos em maiúsculo)
            self.df = pd.read_csv(
                self.filepath,
                sep='\t',
                parse_dates=False,
                low_memory=False
            )
            
            # Verificar se é o formato novo
            cols = self.df.columns.tolist()
            if '<DATE>' in cols and '<TIME>' in cols and '<OPEN>' in cols:
                # Combinar DATE e TIME
                # Formato esperado DATE: YYYY.MM.DD
                # Formato esperado TIME: HH:MM:SS
                self.df['datetime'] = pd.to_datetime(
                    self.df['<DATE>'].astype(str) + ' ' + self.df['<TIME>'].astype(str),
                    format='%Y.%m.%d %H:%M:%S',
                    errors='coerce'
                )
                
                # Renomear para padrão interno do sistema (Compatibilidade com TickProcessor)
                # O sistema espera <LAST> e <VOLUME> se for tick, ou colunas OHLC se for candle.
                # Como o BacktestEngine usa TickProcessor para gerar candles, e aqui já temos candles,
                # vamos adaptar para que o TickProcessor entenda ou o BacktestEngine entenda.
                # A melhor abordagem é padronizar aqui para OHLC e ajustar o TickProcessor.
                
                self.df.rename(columns={
                    '<OPEN>': 'Open',
                    '<HIGH>': 'High',
                    '<LOW>': 'Low',
                    '<CLOSE>': 'Close',
                    '<TICKVOL>': 'Volume',  # Usar TICKVOL como volume principal
                    '<VOL>': 'RealVolume'
                }, inplace=True)
                
                # Criar coluna fictícia <LAST> para compatibilidade se o TickProcessor exigir
                self.df['<LAST>'] = self.df['Close']
                self.df['<VOLUME>'] = self.df['Volume']

                self.df = self.df.dropna(subset=['datetime'])
                self.df = self.df.set_index('datetime').sort_index()
                
            # Fallback para formato antigo (Ticks) se necessário
            elif '<DATE>' in cols and '<TIME>' in cols and '<LAST>' in cols:
                 self.df['datetime'] = pd.to_datetime(
                    self.df['<DATE>'].astype(str) + ' ' + self.df['<TIME>'].astype(str),
                    format='%Y.%m.%d %H:%M:%S.%f',
                    errors='coerce'
                )
                 self.df = self.df.dropna(subset=['datetime'])
                 self.df = self.df.set_index('datetime').sort_index()

            return self.df
            
        except Exception as e:
            raise Exception(f"Erro ao carregar arquivo {self.filepath}: {str(e)}")
    
    def validate_data(self) -> bool:
        """Valida integridade dos dados"""
        if self.df is None:
            return False
        
        # Aceita formato de Candles (Close) ou Ticks (<LAST>)
        if 'Close' in self.df.columns or '<LAST>' in self.df.columns:
            if len(self.df) > 0:
                return True
                
        return False
    
    def get_dataframe(self) -> pd.DataFrame:
        """Retorna o DataFrame carregado"""
        if self.df is None:
            self.load_csv()
        return self.df


class IndicatorLoader:
    """Carrega CSVs de indicadores externos"""
    
    def __init__(self, base_path: str = "."):
        self.base_path = base_path
    
    def load_radar_csv(self, date: datetime) -> Optional[pd.DataFrame]:
        """Carrega arquivo DADOS_RADAR_IBOV para uma data específica"""
        date_str = date.strftime("%Y.%m.%d")
        filename = f"DADOS_RADAR_IBOV_{date_str}.csv"
        filepath = os.path.join(self.base_path, filename)
        
        if os.path.exists(filepath):
            try:
                df = pd.read_csv(filepath, sep=';', parse_dates=['DataHora'])
                return df
            except Exception as e:
                print(f"Erro ao carregar {filename}: {e}")
                return None
        return None
    
    def load_di_quant_csv(self, date: datetime) -> Optional[pd.DataFrame]:
        """Carrega arquivo DADOS_DI_QUANT para uma data específica"""
        date_str = date.strftime("%Y.%m.%d")
        filename = f"DADOS_DI_QUANT_{date_str}.csv"
        filepath = os.path.join(self.base_path, filename)
        
        if os.path.exists(filepath):
            try:
                df = pd.read_csv(filepath, sep=';', parse_dates=['DataHora'])
                return df
            except Exception as e:
                print(f"Erro ao carregar {filename}: {e}")
                return None
        return None
    
    def load_volvol_csv(self, date: datetime) -> Optional[pd.DataFrame]:
        """Carrega arquivo DADOS_VOLVOL para uma data específica"""
        date_str = date.strftime("%Y.%m.%d")
        filename = f"DADOS_VOLVOL_{date_str}.csv"
        filepath = os.path.join(self.base_path, filename)
        
        if os.path.exists(filepath):
            try:
                df = pd.read_csv(filepath, sep=';', parse_dates=['DataHora'])
                return df
            except Exception as e:
                print(f"Erro ao carregar {filename}: {e}")
                return None
        return None
    
    def load_ea_global_csv(self, date: datetime) -> Optional[pd.DataFrame]:
        """Carrega arquivo EA_GLOBAL para uma data específica"""
        date_str = date.strftime("%Y.%m.%d")
        filename = f"EA_GLOBAL_{date_str}.csv"
        filepath = os.path.join(self.base_path, filename)
        
        if os.path.exists(filepath):
            try:
                df = pd.read_csv(filepath, sep=';', parse_dates=['DataHora'])
                return df
            except Exception as e:
                print(f"Erro ao carregar {filename}: {e}")
                return None
        return None
    
    def get_available_dates(self) -> set:
        """
        Retorna conjunto de datas que têm metadados disponíveis
        Verifica todos os tipos de CSVs (RADAR, DI_QUANT, VOLVOL, EA_GLOBAL)
        """
        available_dates = set()
        
        # Buscar todos os arquivos CSV de indicadores
        import glob
        from datetime import datetime as dt
        
        patterns = [
            "DADOS_RADAR_IBOV_*.csv",
            "DADOS_DI_QUANT_*.csv",
            "DADOS_VOLVOL_*.csv",
            "EA_GLOBAL_*.csv"
        ]
        
        print(f"   Procurando metadados em: {self.base_path}")
        
        for pattern in patterns:
            search_pattern = os.path.join(self.base_path, pattern)
            files = glob.glob(search_pattern)
            print(f"   Padrão {pattern}: {len(files)} arquivo(s) encontrado(s)")
            
            for filepath in files:
                # Extrair data do nome do arquivo
                filename = os.path.basename(filepath)
                try:
                    # Formato: TIPO_YYYY.MM.DD.csv
                    # Exemplos:
                    #   EA_GLOBAL_2025.11.27.csv -> ['EA', 'GLOBAL', '2025.11.27']
                    #   DADOS_RADAR_IBOV_2025.11.27.csv -> ['DADOS', 'RADAR', 'IBOV', '2025.11.27']
                    filename_no_ext = filename.replace('.csv', '')
                    parts = filename_no_ext.split('_')
                    
                    # A data sempre está na última parte no formato YYYY.MM.DD
                    # Tentar pegar a última parte
                    if len(parts) > 0:
                        last_part = parts[-1]
                        # Verificar se a última parte tem o formato de data (contém pontos e números)
                        if '.' in last_part and len(last_part.split('.')) == 3:
                            date_str = last_part
                            date_obj = dt.strptime(date_str, "%Y.%m.%d").date()
                            available_dates.add(date_obj)
                            print(f"      ✓ {filename} -> {date_obj}")
                        else:
                            # Tentar pegar as últimas 3 partes se a última não for data completa
                            # Mas isso não deve acontecer com os nomes atuais
                            raise ValueError(f"Formato de data não reconhecido na última parte: {last_part}")
                    else:
                        raise ValueError("Nome de arquivo sem partes separadas por '_'")
                except Exception as e:
                    print(f"      ✗ Erro ao processar {filename}: {e}")
                    continue
        
        return available_dates
    
    def get_common_available_dates(self) -> set:
        """
        Retorna apenas as datas que têm TODOS os metadados disponíveis
        (RADAR, DI_QUANT, VOLVOL e EA_GLOBAL)
        """
        from datetime import datetime as dt
        
        all_dates = self.get_available_dates()
        common_dates = set()
        
        for date_obj in all_dates:
            # Verificar se todos os CSVs existem para esta data
            test_datetime = dt.combine(date_obj, dt.min.time())
            radar = self.load_radar_csv(test_datetime)
            di_quant = self.load_di_quant_csv(test_datetime)
            volvol = self.load_volvol_csv(test_datetime)
            ea_global = self.load_ea_global_csv(test_datetime)
            
            if radar is not None and di_quant is not None and volvol is not None and ea_global is not None:
                common_dates.add(date_obj)
        
        return common_dates
    
    def load_nearest_indicator(self, indicator_type: str, timestamp: datetime) -> Optional[Dict]:
        """
        Busca o indicador mais próximo no tempo para o timestamp dado
        """
        date = timestamp.date()
        
        if indicator_type == 'RADAR':
            df = self.load_radar_csv(timestamp)
        elif indicator_type == 'DI_QUANT':
            df = self.load_di_quant_csv(timestamp)
        elif indicator_type == 'VOLVOL':
            df = self.load_volvol_csv(timestamp)
        elif indicator_type == 'EA_GLOBAL':
            df = self.load_ea_global_csv(timestamp)
        else:
            return None
        
        if df is None or len(df) == 0:
            return None
        
        # Encontrar linha mais próxima do timestamp
        df['time_diff'] = abs(df['DataHora'] - timestamp)
        nearest_idx = df['time_diff'].idxmin()
        nearest_row = df.loc[nearest_idx]
        
        return nearest_row.to_dict()
