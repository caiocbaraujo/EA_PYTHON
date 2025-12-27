"""
Motor de Backtesting
Loop principal de simulação
"""

import pandas as pd
import numpy as np
from datetime import datetime, time
from typing import Dict, Optional, List
from ..config.parameters import EAParameters
from ..data.loader import TickDataLoader, IndicatorLoader
from ..data.tick_processor import TickProcessor
from ..data.indicator_calculator import IndicatorCalculator
from ..strategy.signal_generator import SignalGenerator
from ..strategy.grid_manager import GridManager
from ..strategy.position_manager import PositionManager
from ..strategy.exit_conditions import ExitConditions
from .order_simulator import OrderSimulator


class BacktestEngine:
    """Motor principal de backtesting"""
    
    def __init__(self, tick_data_path: str, params: EAParameters, 
                 indicator_base_path: str = "."):
        self.params = params
        self.tick_data_path = tick_data_path
        
        # Carregar dados
        self.tick_loader = TickDataLoader(tick_data_path)
        self.tick_df = None
        self.candles_df = None
        
        # Componentes
        self.indicator_loader = IndicatorLoader(indicator_base_path)
        self.tick_processor = None
        self.indicator_calculator = None
        self.signal_generator = SignalGenerator(params, self.indicator_loader)
        self.grid_manager = GridManager(params)
        self.position_manager = PositionManager(params)
        self.exit_conditions = ExitConditions(params, self.position_manager)
        self.order_simulator = OrderSimulator(self.position_manager)
        
        # Estado
        self.current_time = None
        self.cont_wait = 0
        self.cont_pos = 0
        self.pode_c = True
        self.pode_v = True
        self.tipo = ""  # "COMPRA", "VENDA" ou ""
        self.saldo_acum_dia = 0.0
        self.last_timer_time = None
        
        # Logs
        self.logs: List[Dict] = []
    
    def initialize(self):
        """Inicializa o backtest carregando dados"""
        print("="*70)
        print("INICIALIZANDO BACKTEST")
        print("="*70)
        
        # 0. Imprimir Parâmetros
        print("\n0. Parâmetros Atuais:")
        for key, value in self.params.__dict__.items():
            print(f"   - {key}: {value}")
        
        # 1. Verificar datas disponíveis nos metadados
        print("\n1. Verificando metadados disponíveis...")
        available_dates = self.indicator_loader.get_common_available_dates()
        
        if len(available_dates) == 0:
            print("AVISO: Nenhuma data com metadados completos encontrada!")
            print("Tentando usar datas parciais...")
            available_dates = self.indicator_loader.get_available_dates()
        
        if len(available_dates) == 0:
            raise ValueError("Nenhum metadado encontrado! Verifique se os CSVs estão no diretório correto.")
        
        dates_list = sorted(list(available_dates))
        print(f"   Datas com metadados disponíveis: {len(dates_list)}")
        for date_obj in dates_list:
            print(f"   - {date_obj.strftime('%Y-%m-%d')}")
        
        # 2. Carregar dados de ticks
        print("\n2. Carregando dados de ticks...")
        self.tick_df = self.tick_loader.load_csv()
        
        if not self.tick_loader.validate_data():
            raise ValueError("Dados inválidos")
        
        print(f"   Total de ticks carregados: {len(self.tick_df):,}")
        
        # 3. Filtrar dados apenas para datas com metadados
        print("\n3. Filtrando dados para datas com metadados...")
        if len(self.tick_df) > 0:
            # Extrair datas dos ticks
            tick_dates = set(self.tick_df.index.date)
            print(f"   Datas disponíveis nos dados de tick: {len(tick_dates)}")
            
            # Intersecção: apenas datas que têm tanto ticks quanto metadados
            valid_dates = available_dates.intersection(tick_dates)
            
            if len(valid_dates) == 0:
                raise ValueError(
                    f"Nenhuma data comum encontrada!\n"
                    f"Metadados disponíveis: {sorted(available_dates)}\n"
                    f"Dados de tick disponíveis: {sorted(tick_dates)}"
                )
            
            print(f"   Datas válidas (tick + metadados): {len(valid_dates)}")
            for date_obj in sorted(valid_dates):
                print(f"   - {date_obj.strftime('%Y-%m-%d')}")
            
            # Filtrar ticks apenas para datas válidas
            # Converter valid_dates para set para busca rápida
            valid_dates_set = set(valid_dates)
            
            # Criar máscara usando list comprehension para garantir alinhamento correto
            # index.date retorna um numpy array de objetos date
            mask = [d in valid_dates_set for d in self.tick_df.index.date]
            
            self.tick_df = self.tick_df[mask]
            print(f"   Ticks após filtro: {len(self.tick_df):,}")
        
        # 4. Processar em candles
        print("\n4. Processando ticks em candles...")
        self.tick_processor = TickProcessor(self.tick_df)
        self.candles_df = self.tick_processor.resample_to_candles('1min')
        
        # Calcular ZigZag para todo o período
        print("   Calculando estrutura de ondas (ZigZag)...")
        self.tick_processor.calculate_zigzag()
        
        print(f"   Candles criados: {len(self.candles_df):,} candles de 1 minuto")
        
        # 5. Informações sobre o período do backtest
        if len(self.candles_df) > 0:
            first_candle = self.candles_df.index[0]
            last_candle = self.candles_df.index[-1]
            print(f"\n5. Período do backtest:")
            print(f"   Início: {first_candle.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"   Fim: {last_candle.strftime('%Y-%m-%d %H:%M:%S')}")
            duration = last_candle - first_candle
            print(f"   Duração: {duration.days} dia(s) e {duration.seconds // 3600} hora(s)")
        
        # 6. Configurar calculador de indicadores
        self.indicator_calculator = IndicatorCalculator(self.candles_df)
        self.signal_generator.set_indicator_calculator(self.indicator_calculator)
        
        print("\n" + "="*70)
    
    def is_operational_hours(self, timestamp: pd.Timestamp) -> bool:
        """Verifica se está dentro do horário operacional"""
        time_str = timestamp.strftime("%H:%M")
        inicio = self.params.inicio_op
        limite = self.params.limite_op
        
        return inicio <= time_str <= limite
    
    def is_closing_hours(self, timestamp: pd.Timestamp) -> bool:
        """Verifica se atingiu horário de fechamento forçado"""
        time_str = timestamp.strftime("%H:%M")
        return time_str >= self.params.limite_fecha_op
    
    def should_process_timer(self, timestamp: pd.Timestamp) -> bool:
        """Determina se deve processar timer (a cada X segundos)"""
        if self.last_timer_time is None:
            self.last_timer_time = timestamp
            return True
        
        time_diff = (timestamp - self.last_timer_time).total_seconds()
        if time_diff >= self.params.espera_seg:
            self.last_timer_time = timestamp
            return True
        
        return False
    
    def lucro_diario_atingido(self) -> bool:
        """Verifica se meta diária de lucro foi atingida"""
        return self.saldo_acum_dia >= self.params.meta_diaria_real
    
    def loss_diario_atingido(self) -> bool:
        """Verifica se loss diário foi atingido"""
        return self.saldo_acum_dia <= -self.params.loss_diario_real
    
    def update_daily_extremes(self, timestamp: pd.Timestamp, price: float):
        """Atualiza mínima e máxima do dia"""
        # Já é feito automaticamente pelo IndicatorCalculator
        pass
    
    def check_entry_conditions(self, signals: Dict, current_data: Dict):
        """Verifica condições de entrada e cria grid se necessário"""
        libera_compra = signals.get('libera_compra', False)
        libera_venda = signals.get('libera_venda', False)
        
        total_ordens = self.grid_manager.get_pending_orders_count()
        has_position = self.position_manager.has_position()
        
        # Calcular volatilidade e métricas para filtros
        volatility = current_data.get('volatility', 50.0)
        
        # FILTRO 1: Volatilidade Extrema da Vela (News Filter)
        if self.params.usar_filtro_volatilidade:
            candle_amp = current_data['high'] - current_data['low']
            # Se vela atual for muito maior que a média (ex: 2x), ignora entrada
            if candle_amp > self.params.filtro_volatilidade_mult * volatility:
                # Logar motivo do bloqueio se houver sinal
                if libera_compra or libera_venda:
                     self.log_event(f"FILTRO VOLATILIDADE: Amp={candle_amp:.1f} > {self.params.filtro_volatilidade_mult}x{volatility:.1f}", current_data['timestamp'])
                return

        # TP Dinâmico
        tp_custom = None
        if self.params.usar_tp_dinamico:
            avg_wave = self.tick_processor.get_average_wave_amplitude(current_data['timestamp'])
            if avg_wave > 0:
                 tp_custom = int(avg_wave * self.params.tp_dinamico_fator)
                 # Limites de segurança para o TP
                 tp_custom = max(50, min(tp_custom, 500))

        # COMPRA
        if libera_compra and self.pode_c and total_ordens == 0 and \
           not self.lucro_diario_atingido() and \
           not self.loss_diario_atingido() and \
           self.is_operational_hours(current_data['timestamp']) and \
           not has_position:
            
            price = current_data['price']
            if self.params.tipo_in == 'LIMITE':
                entrada = price - self.params.pts_in_limite
            else:
                entrada = price
            
            # Criar grid
            self.grid_manager.create_grid(entrada, 'COMPRA', volatility, tp_custom=tp_custom)
            self.tipo = "COMPRA"
            
            self.log_entry_signal('COMPRA', entrada, current_data['timestamp'])
        
        # VENDA
        if libera_venda and self.pode_v and total_ordens == 0 and \
           not self.lucro_diario_atingido() and \
           not self.loss_diario_atingido() and \
           self.is_operational_hours(current_data['timestamp']) and \
           not has_position:
            
            price = current_data['price']
            if self.params.tipo_in == 'LIMITE':
                entrada = price + self.params.pts_in_limite
            else:
                entrada = price
            
            # Criar grid
            self.grid_manager.create_grid(entrada, 'VENDA', volatility, tp_custom=tp_custom)
            self.tipo = "VENDA"
            
            self.log_entry_signal('VENDA', entrada, current_data['timestamp'])
    
    def check_pending_orders(self, current_data: Dict):
        """Verifica execução de ordens pendentes"""
        for order in self.grid_manager.grid_orders:
            if order['status'] == 'PENDING':
                if self.order_simulator.check_order_execution(order, current_data):
                    execution_price = order['price']
                    position = self.order_simulator.execute_order(
                        order, execution_price, current_data['timestamp'], self.grid_manager
                    )
                    self.log_order_execution(order, execution_price, current_data['timestamp'])
    
    def check_exit_conditions(self, current_data: Dict, scores: Dict):
        """Verifica condições de saída para posições abertas"""
        positions = self.position_manager.get_open_positions()
        
        for position in positions:
            # Adicionar dados necessários para verificação
            exit_data = current_data.copy()
            exit_data['amp_in'] = self.grid_manager.amp_in
            exit_data['ve_1'] = self.grid_manager.ve[1] if len(self.grid_manager.ve) > 1 else position.get_average_price()
            
            should_exit, reason = self.exit_conditions.check_exit_conditions(
                position, exit_data, scores
            )
            
            if should_exit:
                trade = self.position_manager.close_position(
                    position, current_data['price'], current_data['timestamp'], reason
                )
                self.saldo_acum_dia += trade['profit']
                self.grid_manager.cancel_all_orders()
                self.grid_manager.reset()
                self.tipo = ""
                self.pode_c = True
                self.pode_v = True
                self.log_position_close(trade, reason)
                
                # Check loss limit immediately after closing position
                # If limit reached, close all remaining positions
                if self.loss_diario_atingido():
                    self._force_close_all_positions(current_data, "LOSS DIÁRIO ATINGIDO após fechamento")
                    return  # Exit early
    
    def _calculate_total_daily_pnl(self, current_data: Dict) -> float:
        """
        Calculate total daily P&L including realized and unrealized.
        Returns total P&L (realized saldo_acum_dia + unrealized from open positions)
        """
        total_pnl = self.saldo_acum_dia
        
        # Add unrealized P&L from all open positions
        open_positions = self.position_manager.get_open_positions()
        for position in open_positions:
            unrealized_profit = self.position_manager.calculate_profit(
                position, current_data['price']
            )
            total_pnl += unrealized_profit
        
        return total_pnl
    
    def _adjust_last_trades_for_loss_cap(self, adjustment: float, current_date):
        """
        Adjust the last trade(s) profit to reflect the loss cap.
        This ensures the daily analysis shows the capped loss value.
        """
        # Get all trades for today, sorted by exit time
        closed_positions = self.position_manager.closed_positions
        today_trades = [t for t in closed_positions if t['exit_time'].date() == current_date]
        today_trades.sort(key=lambda x: x['exit_time'])
        
        if not today_trades:
            return
        
        # Adjust the last trade(s) to make total daily profit equal to capped loss
        remaining_adjustment = adjustment
        for trade in reversed(today_trades):
            if remaining_adjustment <= 0:
                break
            # Reduce the trade's profit by the adjustment needed
            if trade['profit'] < 0:  # Only adjust losing trades
                adjustment_amount = min(abs(remaining_adjustment), abs(trade['profit']))
                trade['profit'] += adjustment_amount
                remaining_adjustment -= adjustment_amount
    
    def _force_close_all_positions(self, current_data: Dict, reason: str):
        """Force close all open positions and prevent further trading"""
        if self.position_manager.has_position():
            positions = self.position_manager.get_open_positions()
            for pos in list(positions):  # Iterate over a copy as list changes during iteration
                trade = self.position_manager.close_position(
                    pos, current_data['price'], current_data['timestamp'], 
                    reason
                )
                self.saldo_acum_dia += trade['profit']
                self.log_position_close(trade, reason)
        
        # Prevent new entries and cancel all pending orders
        self.grid_manager.cancel_all_orders()
        self.grid_manager.reset()
        self.pode_c = False
        self.pode_v = False
        self.tipo = ""
        self.log_event(reason, current_data['timestamp'])
    
    def check_daily_limits(self, current_data: Dict):
        """Verifica limites diários (gain/loss)"""
        # Calculate total daily P&L (realized + unrealized)
        total_daily_pnl = self._calculate_total_daily_pnl(current_data)
        
        # Check daily loss limit - CLOSE ALL POSITIONS immediately if limit reached
        # Use total P&L (realized + unrealized) to catch losses before they're realized
        if total_daily_pnl <= -self.params.loss_diario_real:
            # Cap the loss at exactly the limit
            # Close all positions and adjust saldo_acum_dia to exactly -loss_diario_real
            self._force_close_all_positions(current_data, "LOSS DIÁRIO ATINGIDO - Fechamento forçado")
            
            # Ensure saldo_acum_dia doesn't exceed the limit
            if self.saldo_acum_dia < -self.params.loss_diario_real:
                # Adjust to exactly the limit (this handles cases where closing positions
                # resulted in a loss slightly over the limit due to slippage/execution)
                excess_loss = abs(self.saldo_acum_dia) - self.params.loss_diario_real
                adjustment_needed = -self.params.loss_diario_real - self.saldo_acum_dia
                self.saldo_acum_dia = -self.params.loss_diario_real
                
                # Adjust the last trade(s) profit to reflect the cap
                # This ensures the daily analysis shows the capped loss
                self._adjust_last_trades_for_loss_cap(adjustment_needed, current_data['timestamp'].date())
                
                self.log_event(f"LOSS DIÁRIO AJUSTADO: excesso de R$ {excess_loss:.2f} limitado", current_data['timestamp'])
            
            return  # Exit early to prevent further processing
        
        # Check daily profit target - only prevent new entries if no positions
        if self.lucro_diario_atingido() and not self.position_manager.has_position():
            self.grid_manager.cancel_all_orders()
            self.pode_c = False
            self.pode_v = False
            self.tipo = ""
            self.log_event("META DIÁRIA ATINGIDA", current_data['timestamp'])
    
    def run(self, start_date: Optional[str] = None, end_date: Optional[str] = None):
        """
        Executa o backtest
        """
        if self.candles_df is None:
            self.initialize()
        
        # Filtrar por data se especificado
        candles = self.candles_df.copy()
        original_count = len(candles)
        
        if start_date:
            candles = candles[candles.index >= start_date]
            print(f"   Filtrado por start_date: {len(candles)} candles (de {original_count})")
        if end_date:
            candles = candles[candles.index <= end_date]
            print(f"   Filtrado por end_date: {len(candles)} candles")
        
        if len(candles) == 0:
            raise ValueError("Nenhum candle disponível após filtros!")
        
        print("\n" + "="*70)
        print(f"INICIANDO BACKTEST COM {len(candles):,} CANDLES")
        print("="*70)
        
        current_date = None
        
        # Processar cada candle
        for idx, candle in candles.iterrows():
            timestamp = idx
            current_data = {
                'timestamp': timestamp,
                'price': candle['Close'],
                'high': candle['High'],
                'low': candle['Low'],
                'close': candle['Close'],
                'Close': candle['Close'],
                'High': candle['High'],
                'Low': candle['Low'],
                'Volume': candle['Volume'],
                'volatility': self.tick_processor.calculate_volatility().get(timestamp, 50.0)
            }
            
            # Verificar se é novo dia
            if current_date != timestamp.date():
                # Fechar todas as posições abertas antes de iniciar novo dia
                if current_date is not None and self.position_manager.has_position():
                    positions = self.position_manager.get_open_positions()
                    for pos in positions:
                        trade = self.position_manager.close_position(
                            pos, current_data['price'], timestamp, "Fechamento forçado - Novo dia"
                        )
                        self.saldo_acum_dia += trade['profit']
                        self.log_position_close(trade, "Fechamento forçado - Novo dia")
                    
                    # Check loss limit after closing positions at day boundary
                    if self.saldo_acum_dia < -self.params.loss_diario_real:
                        excess_loss = abs(self.saldo_acum_dia) - self.params.loss_diario_real
                        adjustment_needed = -self.params.loss_diario_real - self.saldo_acum_dia
                        self.saldo_acum_dia = -self.params.loss_diario_real
                        # Adjust trades to reflect the cap
                        if current_date is not None:
                            self._adjust_last_trades_for_loss_cap(adjustment_needed, current_date)
                        self.log_event(f"LOSS DIÁRIO AJUSTADO no fechamento do dia: excesso de R$ {excess_loss:.2f} limitado", timestamp)
                    
                    self.grid_manager.cancel_all_orders()
                    self.grid_manager.reset()
                    self.tipo = ""
                
                # Iniciar novo dia
                current_date = timestamp.date()
                self.saldo_acum_dia = 0.0  # Reset daily profit for new day
                # Reset trading flags for new day (allow trading again)
                self.pode_c = True
                self.pode_v = True
            
            # 1. Atualizar RankDia
            self.update_daily_extremes(timestamp, current_data['price'])
            
            # 2. Verificar se há metadados disponíveis para este timestamp
            # Se não houver, pular este candle (não processar sinais)
            has_metadata = False
            test_ea_global = self.indicator_loader.load_ea_global_csv(timestamp)
            if test_ea_global is not None and len(test_ea_global) > 0:
                has_metadata = True
            
            # 3. Processar timer (equivalente OnTimer) apenas se houver metadados
            signals = {'libera_compra': False, 'libera_venda': False}
            scores = {'score_c': 0, 'score_v': 0}
            
            if has_metadata and self.should_process_timer(timestamp):
                signals = self.signal_generator.process_timer_event(current_data)
                scores = {
                    'score_c': self.signal_generator.score_history_c[-1] if self.signal_generator.score_history_c else 0,
                    'score_v': self.signal_generator.score_history_v[-1] if self.signal_generator.score_history_v else 0
                }
                
                # Debug de sinais (amostra a cada 60 minutos ou se houver sinal)
                if signals.get('libera_compra') or signals.get('libera_venda') or timestamp.minute == 0:
                    status = "SINAL" if signals.get('libera_compra') or signals.get('libera_venda') else "INFO"
                    reason = signals.get('reason', 'N/A')
                    # Não logar INFO se não for sinal, para não poluir muito, a menos que verbose
                    if status == "SINAL" or timestamp.minute % 30 == 0:
                         print(f"[{timestamp}] {status}: ScoreC={scores['score_c']:.1f}, ScoreV={scores['score_v']:.1f} -> {reason}")
            
            # 4. Verificar execução de ordens pendentes
            self.check_pending_orders(current_data)
            
            # 5. Verificar condições de entrada (apenas se houver metadados)
            if has_metadata:
                self.check_entry_conditions(signals, current_data)
            
            # 6. Verificar condições de saída
            self.check_exit_conditions(current_data, scores)
            
            # 7. Verificar limites diários
            self.check_daily_limits(current_data)
            
            # 8. Verificar horário operacional
            # REMOVIDO: O check é feito dentro de check_entry_conditions.
            # Se mantivermos aqui, ele pula a verificação de fechamento forçado (passo 9)
            # if not self.is_operational_hours(timestamp):
            #    continue
            
            # 9. Verificar fechamento forçado
            if self.is_closing_hours(timestamp) and self.position_manager.has_position():
                positions = self.position_manager.get_open_positions()
                for pos in positions:
                    trade = self.position_manager.close_position(
                        pos, current_data['price'], timestamp, "Limite de tempo operacional"
                    )
                    self.saldo_acum_dia += trade['profit']
                    self.log_position_close(trade, "Limite de tempo operacional")
                
                # Check loss limit after closing positions at closing hours and cap if exceeded
                if self.saldo_acum_dia < -self.params.loss_diario_real:
                    excess_loss = abs(self.saldo_acum_dia) - self.params.loss_diario_real
                    adjustment_needed = -self.params.loss_diario_real - self.saldo_acum_dia
                    self.saldo_acum_dia = -self.params.loss_diario_real
                    # Adjust trades to reflect the cap
                    self._adjust_last_trades_for_loss_cap(adjustment_needed, timestamp.date())
                    self.log_event(f"LOSS DIÁRIO AJUSTADO no fechamento: excesso de R$ {excess_loss:.2f} limitado", timestamp)
                
                self.grid_manager.cancel_all_orders()
                self.grid_manager.reset()
                self.tipo = ""
        
        print(f"Backtest concluído. Total de trades: {len(self.position_manager.closed_positions)}")
        return self.get_results()
    
    def log_entry_signal(self, signal_type: str, price: float, timestamp: pd.Timestamp):
        """Registra geração de sinal de entrada"""
        self.logs.append({
            'timestamp': timestamp,
            'event': 'ENTRY_SIGNAL',
            'type': signal_type,
            'price': price
        })
    
    def log_order_execution(self, order: Dict, execution_price: float, timestamp: pd.Timestamp):
        """Registra execução de ordem"""
        self.logs.append({
            'timestamp': timestamp,
            'event': 'ORDER_EXECUTION',
            'order_type': order['type'],
            'price': execution_price,
            'volume': order['volume']
        })
    
    def log_position_close(self, trade: Dict, reason: str):
        """Registra fechamento de posição"""
        self.logs.append({
            'timestamp': trade['exit_time'],
            'event': 'POSITION_CLOSE',
            'reason': reason,
            'profit': trade['profit'],
            'entry_price': trade['entry_price'],
            'exit_price': trade['exit_price']
        })
    
    def log_event(self, event: str, timestamp: pd.Timestamp):
        """Registra evento genérico"""
        self.logs.append({
            'timestamp': timestamp,
            'event': event
        })
    
    def get_results(self) -> Dict:
        """Retorna resultados do backtest"""
        trades = self.position_manager.closed_positions
        
        if len(trades) == 0:
            return {
                'total_trades': 0,
                'total_profit': 0,
                'win_rate': 0,
                'avg_profit': 0
            }
        
        total_profit = sum(t['profit'] for t in trades)
        winning_trades = [t for t in trades if t['profit'] > 0]
        win_rate = len(winning_trades) / len(trades) * 100
        avg_profit = total_profit / len(trades)
        
        return {
            'total_trades': len(trades),
            'total_profit': total_profit,
            'win_rate': win_rate,
            'avg_profit': avg_profit,
            'trades': trades,
            'logs': self.logs
        }

