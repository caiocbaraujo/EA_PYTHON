"""
Script de diagnóstico para entender por que há poucas entradas
"""

import sys
import os
import pandas as pd

# Configurar path
_script_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_script_dir)
sys.path.insert(0, _parent_dir)
sys.path.insert(0, _script_dir)

from expert_advisor_python.config.parameters import EAParameters
from expert_advisor_python.data.loader import IndicatorLoader
from expert_advisor_python.data.tick_processor import TickProcessor
from expert_advisor_python.data.loader import TickDataLoader
from expert_advisor_python.data.indicator_calculator import IndicatorCalculator
from expert_advisor_python.strategy.signal_generator import SignalGenerator

def diagnosticar():
    """Diagnostica problemas de entrada"""
    
    print("="*70)
    print("DIAGNÓSTICO DE ENTRADAS")
    print("="*70)
    print()
    
    # Configurar caminhos
    base_path = _parent_dir
    metalogs_path = os.path.join(base_path, "metalogs")
    tick_data_path = os.path.join(metalogs_path, "OHLC.csv")
    
    if not os.path.exists(tick_data_path):
        print(f"ERRO: Arquivo não encontrado: {tick_data_path}")
        return
    
    params = EAParameters()
    
    print("1. VERIFICANDO PARÂMETROS DE ENTRADA:")
    print(f"   score_c_in: {params.score_c_in}")
    print(f"   score_v_in: {params.score_v_in}")
    print(f"   rank_topo: {params.rank_topo}")
    print(f"   rank_fundo: {params.rank_fundo}")
    print()
    
    # Carregar dados
    print("2. CARREGANDO DADOS...")
    tick_loader = TickDataLoader(tick_data_path)
    tick_df = tick_loader.load_csv()
    tick_processor = TickProcessor(tick_df)
    candles_df = tick_processor.resample_to_candles('1min')
    
    print(f"   Candles carregados: {len(candles_df)}")
    print()
    
    # Verificar CSVs de indicadores
    print("3. VERIFICANDO CSVs DE INDICADORES:")
    indicator_loader = IndicatorLoader(metalogs_path)
    
    # Pegar uma data de exemplo
    sample_date = candles_df.index[0]
    date_str = sample_date.strftime("%Y.%m.%d")
    
    radar_file = f"DADOS_RADAR_IBOV_{date_str}.csv"
    di_quant_file = f"DADOS_DI_QUANT_{date_str}.csv"
    volvol_file = f"DADOS_VOLVOL_{date_str}.csv"
    ea_global_file = f"EA_GLOBAL_{date_str}.csv"
    
    radar_path = os.path.join(metalogs_path, radar_file)
    di_quant_path = os.path.join(metalogs_path, di_quant_file)
    volvol_path = os.path.join(metalogs_path, volvol_file)
    ea_global_path = os.path.join(metalogs_path, ea_global_file)
    
    print(f"   {radar_file}: {'✓ Encontrado' if os.path.exists(radar_path) else '✗ Não encontrado'}")
    print(f"   {di_quant_file}: {'✓ Encontrado' if os.path.exists(di_quant_path) else '✗ Não encontrado'}")
    print(f"   {volvol_file}: {'✓ Encontrado' if os.path.exists(volvol_path) else '✗ Não encontrado'}")
    print(f"   {ea_global_file}: {'✓ Encontrado' if os.path.exists(ea_global_path) else '✗ Não encontrado'}")
    print()
    
    # Se EA_GLOBAL existe, usar scores reais
    if os.path.exists(ea_global_path):
        print("4. ANALISANDO SCORES DO EA_GLOBAL:")
        ea_global_df = pd.read_csv(ea_global_path, sep=';', parse_dates=['DataHora'])
        print(f"   Registros no EA_GLOBAL: {len(ea_global_df)}")
        print(f"   Score_Alta médio: {ea_global_df['Score_Alta'].mean():.2f}")
        print(f"   Score_Baixa médio: {ea_global_df['Score_Baixa'].mean():.2f}")
        print(f"   Score_Alta >= {params.score_c_in}: {len(ea_global_df[ea_global_df['Score_Alta'] >= params.score_c_in])} vezes")
        print(f"   Score_Baixa >= {params.score_v_in}: {len(ea_global_df[ea_global_df['Score_Baixa'] >= params.score_v_in])} vezes")
        print()
        
        # Analisar RankDia
        print("5. ANALISANDO RankDia:")
        print(f"   RankDia >= {params.rank_topo} (topo): {len(ea_global_df[ea_global_df['RankDia'] >= params.rank_topo])} vezes")
        print(f"   RankDia <= {params.rank_fundo} (fundo): {len(ea_global_df[ea_global_df['RankDia'] <= params.rank_fundo])} vezes")
        print()
        
        # Verificar condições combinadas
        print("6. VERIFICANDO CONDIÇÕES COMBINADAS:")
        
        # COMPRA - Topo
        cond_topo_compra = (ea_global_df['RankDia'] >= params.rank_topo) & \
                          (ea_global_df['Score_Alta'] >= params.score_c_in) & \
                          (ea_global_df['Score_Baixa'] == 0)
        print(f"   COMPRA em TOPO (RankDia>={params.rank_topo}, Score_Alta>={params.score_c_in}, Score_Baixa==0): {cond_topo_compra.sum()} vezes")
        
        # COMPRA - Normal
        cond_normal_compra = (ea_global_df['RankDia'] < params.rank_topo) & \
                             (ea_global_df['Score_Alta'] >= params.score_c_in) & \
                             (ea_global_df['Score_Alta'] > ea_global_df['Score_Baixa'] * 1.5)
        print(f"   COMPRA em NORMAL (RankDia<{params.rank_topo}, Score_Alta>={params.score_c_in}, Score_Alta>Score_Baixa*1.5): {cond_normal_compra.sum()} vezes")
        
        # VENDA - Fundo
        cond_fundo_venda = (ea_global_df['RankDia'] <= params.rank_fundo) & \
                          (ea_global_df['Score_Baixa'] >= params.score_v_in) & \
                          (ea_global_df['Score_Alta'] == 0)
        print(f"   VENDA em FUNDO (RankDia<={params.rank_fundo}, Score_Baixa>={params.score_v_in}, Score_Alta==0): {cond_fundo_venda.sum()} vezes")
        
        # VENDA - Normal
        cond_normal_venda = (ea_global_df['RankDia'] > params.rank_fundo) & \
                           (ea_global_df['Score_Baixa'] >= params.score_v_in) & \
                           (ea_global_df['Score_Baixa'] > ea_global_df['Score_Alta'] * 1.5)
        print(f"   VENDA em NORMAL (RankDia>{params.rank_fundo}, Score_Baixa>={params.score_v_in}, Score_Baixa>Score_Alta*1.5): {cond_normal_venda.sum()} vezes")
        
        total_sinais = cond_topo_compra.sum() + cond_normal_compra.sum() + cond_fundo_venda.sum() + cond_normal_venda.sum()
        print(f"\n   TOTAL DE SINAIS POTENCIAIS: {total_sinais}")
        print()
        
        # Mostrar alguns exemplos
        print("7. EXEMPLOS DE REGISTROS COM SCORES ALTOS:")
        high_scores = ea_global_df[(ea_global_df['Score_Alta'] >= params.score_c_in) | 
                                   (ea_global_df['Score_Baixa'] >= params.score_v_in)].head(10)
        for idx, row in high_scores.iterrows():
            print(f"   {row['DataHora']}: RankDia={row['RankDia']:.1f}, Score_Alta={row['Score_Alta']:.1f}, Score_Baixa={row['Score_Baixa']:.1f}")
    
    else:
        print("4. EA_GLOBAL não encontrado - usando cálculo aproximado de scores")
        print("   PROBLEMA: Sem EA_GLOBAL, os scores calculados podem estar muito baixos!")
    
    print()
    print("="*70)
    print("RECOMENDAÇÕES:")
    print("="*70)
    print("1. Verificar se os CSVs de indicadores estão no diretório correto")
    print("2. Usar scores do EA_GLOBAL.csv quando disponível (já calculados)")
    print("3. Considerar ajustar parâmetros se condições forem muito restritivas:")
    print("   - score_c_in e score_v_in podem estar muito altos")
    print("   - Condição 'score_v == 0' ou 'score_c == 0' é muito restritiva")
    print("   - Considerar usar 'score_v < threshold' ao invés de '== 0'")
    print("="*70)

if __name__ == "__main__":
    diagnosticar()

