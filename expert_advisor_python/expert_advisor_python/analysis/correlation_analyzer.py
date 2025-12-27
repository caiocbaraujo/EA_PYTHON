import pandas as pd
import numpy as np
import os
import glob
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime

class CorrelationAnalyzer:
    def __init__(self, base_path):
        self.base_path = base_path
        self.merged_df = None

    def find_available_dates(self):
        """Identifica datas que possuem todos os arquivos necessários (EA, VOLVOL, DI)."""
        dates = set()
        # Padrão: EA_GLOBAL_YYYY.MM.DD.csv
        pattern = os.path.join(self.base_path, "EA_GLOBAL_*.csv")
        ea_files = glob.glob(pattern)
        
        print(f"Procurando arquivos em: {pattern}")
        
        for f in ea_files:
            try:
                # Extrair data do nome do arquivo
                # Ex: ...\EA_GLOBAL_2025.11.27.csv -> 2025.11.27
                filename = os.path.basename(f)
                date_str = filename.replace('EA_GLOBAL_', '').replace('.csv', '')
                
                # Verificar se os outros arquivos existem para esta data
                path_vol = os.path.join(self.base_path, f"DADOS_VOLVOL_{date_str}.csv")
                path_di = os.path.join(self.base_path, f"DADOS_DI_QUANT_{date_str}.csv")
                
                if os.path.exists(path_vol) and os.path.exists(path_di):
                    dates.add(date_str)
            except Exception as e:
                print(f"Erro ao processar arquivo {f}: {e}")
                continue
                
        return sorted(list(dates))

    def load_and_align_data(self, date_str):
        """
        Carrega e alinha dados de VOLVOL, DI_QUANT e EA_GLOBAL para uma data específica.
        Resample para 1 minuto para garantir alinhamento.
        """
        print(f"--- Processando data: {date_str} ---")
        
        # Caminhos dos arquivos
        path_vol = os.path.join(self.base_path, f"DADOS_VOLVOL_{date_str}.csv")
        path_di = os.path.join(self.base_path, f"DADOS_DI_QUANT_{date_str}.csv")
        path_ea = os.path.join(self.base_path, f"EA_GLOBAL_{date_str}.csv")
        
        dfs = []

        # 1. Carregar VOLVOL (Fonte principal de Preço e Volatilidade)
        if os.path.exists(path_vol):
            try:
                df_vol = pd.read_csv(path_vol, sep=';')
                df_vol['DataHora'] = pd.to_datetime(df_vol['DataHora'].str.replace('.', '-', regex=False))
                df_vol.set_index('DataHora', inplace=True)
                df_vol = df_vol.resample('1min').last().ffill()
                # Selecionar colunas úteis
                cols_vol = ['P_Ibov0', 'Temp_Normal', 'Ind_C', 'Ind_V']
                df_vol = df_vol[[c for c in cols_vol if c in df_vol.columns]]
                dfs.append(df_vol)
            except Exception as e:
                print(f"Erro ao carregar VOLVOL {date_str}: {e}")
                return None

        # 2. Carregar DI_QUANT (Juros)
        if os.path.exists(path_di):
            try:
                df_di = pd.read_csv(path_di, sep=';')
                df_di['DataHora'] = pd.to_datetime(df_di['DataHora'].str.replace('.', '-', regex=False))
                df_di.set_index('DataHora', inplace=True)
                df_di = df_di.resample('1min').last().ffill()
                df_di = df_di[['Per7', 'Per21']]
                dfs.append(df_di)
            except Exception as e:
                print(f"Erro ao carregar DI {date_str}: {e}")
                return None
        
        # 3. Carregar EA_GLOBAL (Scores)
        if os.path.exists(path_ea):
            try:
                df_ea = pd.read_csv(path_ea, sep=';')
                # Ajustar formato de data
                if df_ea['DataHora'].dtype == 'object':
                    df_ea['DataHora'] = pd.to_datetime(df_ea['DataHora'].str.replace('.', '-', regex=False))
                
                df_ea.set_index('DataHora', inplace=True)
                df_ea = df_ea.resample('1min').last().ffill()
                
                if 'Score_Alta' in df_ea.columns and 'Score_Baixa' in df_ea.columns:
                    df_ea = df_ea[['Score_Alta', 'Score_Baixa']]
                    dfs.append(df_ea)
                else:
                    print("AVISO: Colunas Score_Alta/Score_Baixa não encontradas no EA_GLOBAL")
            except Exception as e:
                print(f"Erro ao carregar EA {date_str}: {e}")
                return None

        # Concatenar todos os dataframes alinhados pelo índice (DataHora)
        if len(dfs) == 3:
            df_day = pd.concat(dfs, axis=1).dropna()
            
            # Feature Engineering
            # Retorno do Ibovespa nos próximos 5 minutos (Alvo)
            df_day['Retorno_Futuro_5min'] = df_day['P_Ibov0'].pct_change(5).shift(-5)
            df_day['Retorno_Atual'] = df_day['P_Ibov0'].pct_change()
            df_day['Hora'] = df_day.index.hour
            
            return df_day
        
        return None

    def analyze_multiple_days(self):
        """
        Carrega e consolida dados de todos os dias disponíveis.
        """
        dates = self.find_available_dates()
        print(f"Datas completas encontradas: {dates}")
        
        if not dates:
            print("Nenhuma data com todos os arquivos foi encontrada.")
            return None

        all_dfs = []
        for date_str in dates:
            df = self.load_and_align_data(date_str)
            if df is not None:
                all_dfs.append(df)
        
        if all_dfs:
            self.merged_df = pd.concat(all_dfs)
            print(f"\n--- Dados Consolidados: {len(self.merged_df)} registros de {len(dates)} dias ---")
            return self.merged_df
        
        return None

    def analyze_hourly_correlations(self):
        """
        Analisa a correlação entre Scores e Retorno Futuro por horário
        """
        if self.merged_df is None:
            return None
        
        print("\n=== ANÁLISE DE CORRELAÇÃO POR HORÁRIO (CONSOLIDADO) ===")
        
        # Filtrar horários de mercado (10h as 17h)
        df_market = self.merged_df[(self.merged_df['Hora'] >= 10) & (self.merged_df['Hora'] <= 17)]
        
        results = []
        
        for hour in range(10, 18):
            df_hour = df_market[df_market['Hora'] == hour]
            if len(df_hour) < 30: continue # Mínimo de dados para relevância estatística
            
            # Correlação Score Alta vs Retorno Positivo
            corr_alta = df_hour['Score_Alta'].corr(df_hour['Retorno_Futuro_5min'])
            
            # Correlação Score Baixa vs Retorno Negativo
            corr_baixa = df_hour['Score_Baixa'].corr(df_hour['Retorno_Futuro_5min'])
            
            # Correlação DI vs Ibov
            corr_di = df_hour['Per7'].corr(df_hour['P_Ibov0'])
            
            results.append({
                'Hora': f"{hour}:00 - {hour}:59",
                'Corr_Compra_vs_Retorno': corr_alta,
                'Corr_Venda_vs_Queda': -corr_baixa, # Invertido para legibilidade
                'Corr_DI_vs_Ibov': corr_di,
                'Volatilidade_Media': df_hour['Temp_Normal'].mean()
            })
            
        df_res = pd.DataFrame(results)
        print(df_res.round(3))
        return df_res

    def analyze_cross_assets(self):
        """
        Analisa relações entre DI, Volatilidade e Preço
        """
        if self.merged_df is None:
            return

        print("\n=== MATRIZ DE CORRELAÇÃO GERAL (CONSOLIDADO) ===")
        # Adicionar Retorno_Atual à lista de colunas para cálculo da matriz
        cols = ['P_Ibov0', 'Retorno_Futuro_5min', 'Retorno_Atual', 'Score_Alta', 'Score_Baixa', 'Per7', 'Temp_Normal']
        # Garantir que as colunas existem
        valid_cols = [c for c in cols if c in self.merged_df.columns]
        
        corr_matrix = self.merged_df[valid_cols].corr()
        print(corr_matrix.round(3))
        
        # Insights textuais
        print("\n=== INSIGHTS ===")
        
        try:
            # DI
            di_corr = corr_matrix.loc['Per7', 'P_Ibov0']
            print(f"1. Relação DI x Ibov: {di_corr:.3f}")
            if di_corr < -0.3:
                print("   -> Forte correlação negativa. Confirma tese macro clássica.")
            else:
                print("   -> Correlação fraca ou atípica no período.")

            # Scores
            score_c_eff = corr_matrix.loc['Score_Alta', 'Retorno_Futuro_5min']
            print(f"3. Eficiência Score Alta (Preditiva 5min): {score_c_eff:.3f}")
        except KeyError:
            print("Algumas colunas faltaram para os insights completos.")

def main():
    # Caminho base
    base_dir = os.path.dirname(os.path.abspath(__file__))
    # Ajuste para rodar na raiz do projeto se necessário
    if "expert_advisor_python" in base_dir:
        root_dir = os.path.dirname(os.path.dirname(base_dir))
    else:
        root_dir = base_dir

    analyzer = CorrelationAnalyzer(root_dir)
    
    # Executar análise consolidada
    print(f"Diretório base: {root_dir}")
    df_consolidated = analyzer.analyze_multiple_days()
    
    if df_consolidated is not None:
        df_hourly = analyzer.analyze_hourly_correlations()
        analyzer.analyze_cross_assets()
        
        # Salvar resultados
        output_file = os.path.join(root_dir, "analise_correlacao_consolidada.csv")
        if df_hourly is not None:
            df_hourly.to_csv(output_file, index=False)
            print(f"\nResultados salvos em: {output_file}")

if __name__ == "__main__":
    main()
