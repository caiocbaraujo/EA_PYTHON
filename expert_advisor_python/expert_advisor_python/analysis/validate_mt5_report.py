import pandas as pd
import numpy as np
import os
import sys

def analyze_mt5_report(file_path):
    print(f"Analisando relatório MT5: {file_path}")
    
    # O arquivo tem seções e formato irregular. Vamos focar na seção "Posições"
    # Ler o arquivo inteiro como linhas primeiro
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    # Encontrar onde começam as posições
    start_idx = -1
    for i, line in enumerate(lines):
        if "Posições" in line and "," in line: # Header da seção
            start_idx = i + 2 # Pular header e linha de colunas
            break
            
    if start_idx == -1:
        print("Erro: Seção 'Posições' não encontrada.")
        return

    # Extrair dados das posições
    positions = []
    for i in range(start_idx, len(lines)):
        line = lines[i].strip()
        if "Ordens" in line: # Fim da seção
            break
        if not line:
            continue
            
        parts = line.split(',')
        if len(parts) > 10:
            # Tentar parsear
            try:
                # Formato esperado: Horário,Position,Ativo,Tipo,Volume,Preço,S/L,T/P,Horário,Preço,Comissão,Swap,Lucro
                # Mas o CSV fornecido parece ter colunas vazias extras ou deslocamento
                # Vamos pegar por índice aproximado
                
                # Exemplo: 2025.11.28 11:53:42,2284663715,WINZ25,buy,1,159815,158805,159910,2025.11.28 11:57:05,159835,0,0,4,
                open_time = parts[0]
                ticket = parts[1]
                symbol = parts[2]
                type_ = parts[3]
                volume = float(parts[4])
                open_price = float(parts[5])
                sl = parts[6]
                tp = parts[7]
                close_time = parts[8]
                close_price = float(parts[9])
                profit = float(parts[12])
                
                positions.append({
                    'OpenTime': pd.to_datetime(open_time, format='%Y.%m.%d %H:%M:%S'),
                    'Type': type_,
                    'Volume': volume,
                    'Profit': profit,
                    'Duration_Min': (pd.to_datetime(close_time, format='%Y.%m.%d %H:%M:%S') - pd.to_datetime(open_time, format='%Y.%m.%d %H:%M:%S')).total_seconds() / 60
                })
            except Exception as e:
                # print(f"Linha ignorada: {line} -> {e}")
                pass
                
    df_pos = pd.DataFrame(positions)
    
    if df_pos.empty:
        print("Nenhuma posição extraída com sucesso.")
        return

    print(f"\nTotal de Posições Analisadas: {len(df_pos)}")
    
    # 1. Análise de Grid e Lote
    # Se volume > 1, pode ser grid ou lote fixo maior.
    # No Python, começamos com 1 lote.
    grids_executed = df_pos[df_pos['Volume'] > 1]
    print(f"Trades com aumento de posição (Grid): {len(grids_executed)} ({len(grids_executed)/len(df_pos)*100:.1f}%)")
    
    # 2. Tipos de Ordem (Via seção Ordens seria melhor, mas vamos inferir)
    # O Python usa Buy Limit / Sell Limit. O relatório mostra 'buy'/'sell' para posições consolidadas.
    # Precisamos olhar a seção "Ordens" para confirmar o uso de LIMIT.
    
    # Buscar seção Ordens
    start_ord_idx = -1
    for i, line in enumerate(lines):
        if "Ordens" in line and "," in line:
            start_ord_idx = i + 2
            break
            
    limit_orders = 0
    market_orders = 0
    canceled_orders = 0
    
    if start_ord_idx != -1:
        for i in range(start_ord_idx, len(lines)):
            line = lines[i].strip()
            if "Transações" in line:
                break
            
            line_lower = line.lower()
            if "limit" in line_lower:
                limit_orders += 1
            elif "market" in line_lower:
                market_orders += 1
            
            if "canceled" in line_lower:
                canceled_orders += 1

    print(f"Ordens Limit Detectadas: {limit_orders}")
    print(f"Ordens a Mercado Detectadas: {market_orders}")
    print(f"Ordens Canceladas (Gestão Ativa): {canceled_orders}")
    
    # 3. Análise de Horário
    print("\n=== Distribuição de Horário ===")
    df_pos['Hour'] = df_pos['OpenTime'].dt.hour
    hourly_dist = df_pos.groupby('Hour')['Profit'].agg(['count', 'sum', 'mean'])
    print(hourly_dist)
    
    # 4. Coerência com Metodologia Python
    print("\n=== Validação Metodológica ===")
    
    check_grid = len(grids_executed) > 0
    print(f"1. Uso de Grid (Aumento de Posição): {'CONFIRMADO' if check_grid else 'NÃO OBSERVADO'}")
    
    check_limit = limit_orders > market_orders
    print(f"2. Predominância de Ordens Limit: {'CONFIRMADO' if check_limit else 'DIVERGENTE (Mais Mercado)'}")
    
    avg_duration = df_pos['Duration_Min'].mean()
    print(f"3. Duração Média dos Trades: {avg_duration:.1f} minutos (Scalping: {'Sim' if avg_duration < 30 else 'Não'})")
    
    last_trade_hour = df_pos['OpenTime'].max()
    print(f"4. Último Trade Aberto: {last_trade_hour}")
    
    # Validação Final
    score = 0
    if check_grid: score += 1
    if limit_orders > 0: score += 1 # Pelo menos usa limit
    if avg_duration < 60: score += 1
    
    print(f"\nPontuação de Coerência: {score}/3")

if __name__ == "__main__":
    # Base path é 2 níveis acima de expert_advisor_python/analysis
    base_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    report_path = os.path.join(base_path, "ReportHistory_clean.csv")
    
    if not os.path.exists(report_path):
        # Tentar no diretório atual de execução
        report_path = "ReportHistory_clean.csv"
        
    analyze_mt5_report(report_path)

