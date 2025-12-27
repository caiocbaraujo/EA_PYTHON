void OnTick()
  {
//---
      CandleTimeEA();
      
      bool novoDia = IsNewDay();
      bool novaBar = novaVela();
      int totalOrdens = OrdersTotal();
      SymbolInfoTick(_Symbol,tick);
      
      if( novaBar && lucroDiarioAtingido() && !PositionSelect(_Symbol))
        {
         Print("Fim... de operações com o EA Stop Gain!");
         CancelAllPendingOrders();
         pode_c = false;
         pode_v = false;
         libera_compra = false;
         libera_venda = false;
         status = "PARABÉNS META ATINGIDA R$ "+saldo_acum_dia;
        }
      if( novaBar && lossDiarioAtingido() && !PositionSelect(_Symbol))
        {
         Print("Fim... de operações com o EA Stop Loss!");
         CancelAllPendingOrders();
         pode_c = false;
         pode_v = false;
         libera_compra = false;
         libera_venda = false;
         status = "LOSS DIÁRIO ATINGIDO R$ "+saldo_acum_dia;
        }
      
      if(novaBar && !horaPodeOperar(inicio_op,limite_op))
        {
         status = "ATENÇÃO:: Fora do Horário Operacional!!";
         Print("ATENÇÃO:: Fora do Horário Operacional!!");
        }
      if(novaBar)
        {
            
            desenhaLinhaV("AberturaAcoes",StringToTime("10:00"),clrRoyalBlue); // para marcar uma linha no inínio da abertura das ações 10:00h 
            desenhaLinhaV("FechamentoAcoes",StringToTime("18:00"),clrOrangeRed);
         
            saldo_acum_dia = GetLucroDoDia(); // Saldo acumulado do dia
            
            ColetaPontosContratosGainLossDiario(pts_gain_acum,pts_loss_acum,gain_vol_acum,loss_vol_acum);
            
            liberado = true;
            CandleVolatility cv = calculaVolatilidadeCandles(per,PERIOD_CURRENT);
            
            amp_atual = RoundToNearest5(cv.med_amp);
            
            
            if(totalOrdens == 5 && !PositionSelect(_Symbol)) //
              {
               cont_wait++;
               cont_pos = 0;
              }
            
            if(PositionSelect(_Symbol)){
             cont_wait = 0;
             cont_pos++;
             }
            if(!PositionSelect(_Symbol))
              {
               cont_pos = 0;
              } 
        }
        
      if(libera_compra || libera_venda)
        {
         
         
         CandleVolatility cv = calculaVolatilidadeCandles(per,PERIOD_CURRENT);
         //amp_in = RoundToNearest5(cv.med_amp);
         if( gm == X10_GRID)
           {
              amp_in = RoundToNearest5(cv.med_amp*1.0);
           }else if(gm == X12_GRID)
              {
               amp_in = RoundToNearest5(cv.med_amp*1.2);
              }else if(gm == X15_GRID)
                      {
                       amp_in = RoundToNearest5(cv.med_amp*1.5);
                      }else
                         {
                          amp_in = RoundToNearest5(cv.med_amp*2);
                         }
         
         pts_TP = RoundToNearest5(amp_in*mult_tp);
         
         if(libera_compra && pode_c && totalOrdens==0 && !lucroDiarioAtingido() && 
             horaPodeOperar(inicio_op,limite_op) && !PositionSelect(_Symbol)  )
           {
               SymbolInfoTick(_Symbol,tick);
               if(tipo_in == LIMITE)
                 {
                  entrada = tick.ask-pts_in_limite;
                 }else
                    {
                     entrada = tick.ask;
                    }      
               
               
               
               tipo = "COMPRA";
               
                          
               linhasGradienteLiniar( entrada,ve, vt, vs,
                                        pts_stop, 
                                        pts_TP ,  //takeprofit
                                        amp_in ,  tipo);
           }// Grid COmpra
        
        if(libera_venda && pode_v && totalOrdens==0 && !lucroDiarioAtingido() && 
           horaPodeOperar(inicio_op,limite_op) && !PositionSelect(_Symbol))
          {
               SymbolInfoTick(_Symbol,tick);
                     
               if(tipo_in == LIMITE)
                 {
                  entrada = tick.bid+pts_in_limite;
                 }else
                    {
                     entrada = tick.bid;
                    }
                            
               tipo = "VENDA";
               
               
               linhasGradienteLiniar( entrada,ve, vt, vs,
                                  pts_stop, //take
                                  pts_TP,  
                                  amp_in,  tipo);
               
               
          }// Grid Venda
         
         //-- Redefinir entradas com novo grid sse tempo maior do que 7 min cont_wait>7  - COMPRA
         if(libera_compra && totalOrdens==5 && !PositionSelect(_Symbol) && cont_wait>=espera_ordens_limites )
           {
                 tipo="COMPRA";
                 pode_c = true;
                 pode_v = false;
                 CancelAllPendingOrders();
                 apagaObjetosLinhas();
                 cont_wait = 0; // para ele nao ficar lançando ordens o tempo inteiro
                 
                 SymbolInfoTick(_Symbol,tick);
                     
                 if(tipo_in == LIMITE)
                    {
                     entrada = tick.ask-pts_in_limite;
                    }else
                       {
                        entrada = tick.ask;
                       }
                    
                 
                    
                     linhasGradienteLiniar( entrada,ve, vt, vs,
                                        pts_stop, 
                                        pts_TP ,  //takeprofit
                                        amp_in ,  tipo);
           } 
         if(libera_venda && totalOrdens==5 && !PositionSelect(_Symbol) && cont_wait>=espera_ordens_limites )
            {
            
                tipo="VENDA";
                pode_v = true;
                pode_c = false;
                CancelAllPendingOrders();
                apagaObjetosLinhas();
                cont_wait = 0;  // para ele nao ficar lançando ordens o tempo inteiro
                
                if(tipo_in == LIMITE)
                 {
                  entrada = tick.bid+pts_in_limite;
                 }else
                    {
                     entrada = tick.bid;
                    }
                
               linhasGradienteLiniar( entrada,ve, vt, vs,
                                        pts_stop, 
                                        pts_TP ,  //takeprofit
                                        amp_in ,  tipo);
            
            }
         
         // Para mudar de grid caso haja um novo movimento oposto
             if(libera_compra && totalOrdens==5 && tipo=="VENDA" && !PositionSelect(_Symbol))
               {
                 tipo="COMPRA";
                 pode_c = true;
                 pode_v = false;
                 CancelAllPendingOrders();
                 apagaObjetosLinhas();
                 SymbolInfoTick(_Symbol,tick);
                     
                 if(tipo_in == LIMITE)
                    {
                     entrada = tick.ask-pts_in_limite;
                    }else
                       {
                        entrada = tick.ask;
                       }
                    
                 
                    
                     linhasGradienteLiniar( entrada,ve, vt, vs,
                                        pts_stop, 
                                        pts_TP ,  
                                        amp_in ,  tipo);
               }
             if(libera_venda && totalOrdens==5 && tipo=="COMPRA" && !PositionSelect(_Symbol))
               {
                tipo="VENDA";
                pode_v = true;
                pode_c = false;
                CancelAllPendingOrders();
                apagaObjetosLinhas();
                
                if(tipo_in == LIMITE)
                 {
                  entrada = tick.bid+pts_in_limite;
                 }else
                    {
                     entrada = tick.bid;
                    }
                
               linhasGradienteLiniar( entrada,ve, vt, vs,
                                        pts_stop, 
                                        pts_TP ,  
                                        amp_in ,  tipo);
               }
        
        
        }//<Libera Compra Ou Venda
      
      
      if( tipo =="COMPRA")
       {
        double lotes = num_lotes;
        MandaOrdensGridCompra(ve, vs, vt,lotes);
         
        
       }
     
     if( tipo =="VENDA")
       {
        double lotes = num_lotes;
        MandaOrdensGridVenda(ve, vs, vt,lotes); 

       }
      
      long   type   = PositionGetInteger(POSITION_TYPE);
      double volume = PositionGetDouble(POSITION_VOLUME);
      double lucro  = PositionGetDouble(POSITION_PROFIT);
      double TP     = PositionGetDouble(POSITION_TP);
      double price  = PositionGetDouble(POSITION_PRICE_OPEN);
      
      
      double dist_open = tick.last - price;
      double dist_tp   = tick.last - TP;
      
      //-- Cancela ordens
      if(totalOrdens==5 && tipo=="COMPRA" && !PositionSelect(_Symbol) && (tick.last-TP) >= (amp_in+5) && tipo_in==A_MERCADO)
        {
         
         if(!PositionSelect(_Symbol))
           {
               status = ":: Cancela Ordens enviadas de COMPRA...  (tick.last-TP) >= (amp_in+5)";
               CancelAllPendingOrders();
               pode_c = true;
               apagaObjetosLinhas();
               tipo="";
           }
         
        
        }
     if(totalOrdens==5 && tipo=="VENDA" && !PositionSelect(_Symbol) && (tick.last-TP) <= (-amp_in-5) && tipo_in==A_MERCADO)
        {
         
         if(!PositionSelect(_Symbol))
           {
            status = ":: Cancela Ordens enviadas de VENDA... (tick.last-TP) <= (-amp_in-5)";
            CancelAllPendingOrders();
            apagaObjetosLinhas();
            pode_v = true;
            tipo="";
           }
         
        }
      
      //--- ||||| OUT  ||||||   Se posicionado - para OUT (COM LUCRO!) ou Zero a Zero
      if(tipo == "COMPRA" && PositionSelect(_Symbol))
        {
            
            if(score_v >= score_v_in && lucro > lucro_min && score_c < score_c_in)
              {
                  status = "FECHA GRID COMPRA - score_v >= score_v_in && lucro >= lucro_min && score_c < score_c_in" ;
                  Print("FECHA GRID COMPRA - score_v >= score_v_in && lucro >= lucro_min && score_c < score_c_in");
                  CancelAllPendingOrders();
                  CloseAllPositions();
                  apagaObjetosLinhas();
                  pode_c = true;
                  tipo="";
              }
            // Filtro 1 
            if(score_c < score_c_in && score_v >= score_v_out && volume >= 3 && lucro>=lucro_min)
              {
                  status = "FECHA GRID COMPRA - score_c < score_c_in && score_v >= score_v_out && volume >= 4 && lucro>=lucro_min" ;
                  Print("FECHA GRID COMPRA - score_c < score_c_in && score_v >= score_v_out && volume >= 4 && lucro>=lucro_min");
                  CancelAllPendingOrders();
                  CloseAllPositions();
                  apagaObjetosLinhas();
                  pode_c = true;
                  tipo="";
              }
            
            if( score_v > score_c*1.3 &&  lucro>=lucro_min)
              {
               status = ":: Fecha COMPRA - score_v > score_c*1.3 &&  lucro>=lucro_min";
               Print(":: Fecha COMPRA - score_v > score_c*1.3 &&  lucro>=lucro_min");
               fechaCompraApagaGrid();
              }
            
            if(score_c == 0 && lucro>=lucro_min && score_v>0)
              {
                status = ":: Fecha COMPRA - score_c == 0 && lucro>=lucro_min && score_v>0";
                Print(":: Fecha COMPRA - score_c == 0 && lucro>=lucro_min && score_v>0");
                fechaCompraApagaGrid();
              }
            if( dist_open >= 1.5*amp_in &&  lucro >= lucro_min )
               {
                  status = ":: Fecha COMPRA - dist_open >= 1.5*amp_in &&  lucro >= lucro_min";
                  Print(":: Fecha COMPRA - dist_open >= 1.5*amp_in &&  lucro >= lucro_min");
                  fechaCompraApagaGrid();
               } 
            
          if( score_c < score_c_in && lucro >= 1.2*lucro_min && score_v >0 && score_c <= score_c_out)
              {
                 status = ":: Fecha COMPRA - score_c < score_c_in && lucro >= 1.2*lucro_min && score_v >0 && score_c <= score_c_out";
                  Print(":: Fecha COMPRA - score_c < score_c_in && lucro >= 1.2*lucro_min && score_v >0 && score_c <= score_c_out");
                  fechaCompraApagaGrid();
              } 
          if( score_v >= score_v_in && score_c < score_c_out && volume >= num_cts_min && lucro > 0)
              {
               // Breakeven COMPRA
               status = ":: Breakeven C - score_v >= score_v_in && score_c < score_c_out && volume >= num_cts_min && lucro > 0";
               Print(":: Fecha COMPRA - score_v >= score_v_in && score_c < score_c_out && volume >= num_cts_min && lucro > 0");
               fechaCompraApagaGrid();
              }
         
          if( (ve[1]-price) >= 0 && tick.last > price && lucro > lucro_min && volume == 1)  // o preço médio já não melhora!
              {
               status = "::: ::COMPRA Fechar Preço médio N melhora - ve[1]-price) >= 0 && tick.last > price && lucro > lucro_min && volume == 1";
               Print("::: ::COMPRA Fechar Preço médio N melhora - ve[1]-price) >= 0 && tick.last > price && lucro > lucro_min && volume == 1");
               fechaCompraApagaGrid();
              }
           if( MathAbs(score_v - score_c)<= 0.5 && lucro >= lucro_min*0.8 && volume > 2)
             {
               status = ":: COMPRA Breakeven MathAbs(score_v - score_c)<= 0.5 && lucro >0 && volume > 1";
               Print(":: COMPRA Breakeven MathAbs(score_v - score_c)<= 0.5 && lucro >0 && volume > 1");
               fechaCompraApagaGrid();
             }
          
          if( lucro >= 2.1*lucro_min && volume >= 3 )
            {
               status = ":: COMPRA Lucro para Melhorar Preço Médio. lucro >= 2.1*lucro_min && volume >= 3";
               Print(":: COMPRA Lucro para Melhorar Preço Médio. lucro >= 2.1*lucro_min && volume >= 3");
               fechaCompraApagaGrid();
            } 
         if(lucro > 0 && volume >= 5 && score_c <= score_c_in)
            {
               status = ":: COMPRA Breakeven: lucro > 0 && volume >= 5 && score_c <= score_c_in";
               Print(":: COMPRA Breakeven: lucro > 0 && volume >= 5 && score_c <= score_c_in");
               fechaCompraApagaGrid();
            } 

        }//compra out
      if(tipo == "VENDA" && PositionSelect(_Symbol))
        {
            
             if(score_c >= score_c_in && lucro > lucro_min && score_v < score_v_in)
              {
                  status = "FECHA GRID VENDA - score_c >= score_c_in && lucro >= lucro_min && score_v < score_v_in" ;
                  Print("FECHA GRID VENDA - score_c >= score_c_in && lucro >= lucro_min && score_v < score_v_in");
                  CancelAllPendingOrders();
                  CloseAllPositions();
                  apagaObjetosLinhas();
                  pode_v = true;
                  tipo="";
              }
            // Filtro 1 
            if(score_v < score_v_in && score_c >= score_c_out && volume >= num_cts_min && lucro>=lucro_min )
              {
                  status = "FECHA GRID VENDA -score_v < score_v_in && score_c >= score_c_out && volume >= 4 && lucro>=lucro_min";
                  Print("FECHA GRID VENDA -score_v < score_v_in && score_c >= score_c_out && volume >= 4 && lucro>=lucro_min"); 
                  CancelAllPendingOrders();
                  CloseAllPositions();
                  apagaObjetosLinhas();
                  pode_v = true;
                  tipo="";
              }
           
           if( score_c > score_v*1.3 &&  lucro>=lucro_min)
              {
               status = ":: Fecha VENDA - score_c > score_v*1.3 &&  lucro>=lucro_min";
               Print(":: Fecha VENDA - score_c > score_v*1.3 &&  lucro>=lucro_min");
               fechaVendaApagaGrid();
              }
           if(score_v == 0 && lucro>=lucro_min && score_c>0)
              {
                status = ":: Fecha VENDA - score_c == 0 && lucro>=lucro_min && score_v>0";
                Print(":: Fecha VENDA - score_c == 0 && lucro>=lucro_min && score_v>0");
                fechaVendaApagaGrid();
              }    
           if( MathAbs(dist_open) >= 1.5*amp_in &&  lucro >= lucro_min )
               {
                  status = ":: Fecha VENDA - MathAbs(dist_open) >= 1.5*amp_in &&  lucro >= lucro_min";
                  Print(":: Fecha VENDA - MathAbs(dist_open) >= 1.5*amp_in &&  lucro >= lucro_min");
                  fechaVendaApagaGrid();
               } 
            
            if( score_v < score_v_in && lucro >= 1.2*lucro_min && score_c >0 && score_v <= score_v_out)
              {
                 status = ":: Fecha VENDA - score_v < score_v_in && lucro >= 1.2*lucro_min && score_c >0 && score_v <= score_v_out";
                  Print(":: Fecha VENDA - score_v < score_v_in && lucro >= 1.2*lucro_min && score_c >0 && score_v <= score_v_out");
                  fechaVendaApagaGrid();
              }
            if( score_c >= score_c_in && score_v < score_v_out && volume >= num_cts_min && lucro > 0)
              {
               // Breakeven VENDA
               status = ":: Breakeven V - score_c >= score_c_in && score_v < score_v_out && volume >= num_cts_min && lucro > 0";
               Print(":: Fecha VENDA - score_c >= score_c_in && score_v < score_v_out && volume >= num_cts_min && lucro > 0");
               fechaVendaApagaGrid();
              } 
  
           if( (price-ve[1]) >= 0 && tick.last < price && lucro > lucro_min && volume == 1)  // o preço médio já não melhora!
              {
               status = "::: ::VENDA Fechar Preço médio N melhora - (price-ve[1]) >= 0 && tick.last < price && lucro > lucro_min";
               Print("::: ::VENDA Fechar Preço médio N melhora - (price-ve[1]) >= 0 && tick.last < price && lucro > lucro_min");
               fechaVendaApagaGrid();
              }
          if( MathAbs(score_v - score_c)<= 0.5 && lucro>= lucro_min*0.8 && volume > 2)
             {
               status = ":: VENDA Breakeven MathAbs(score_v - score_c)<= 0.5 && lucro >0 && volume > 1";
               Print(":: VENDA Breakeven MathAbs(score_v - score_c)<= 0.5 && lucro >0 && volume > 1");
               fechaVendaApagaGrid();
             }
          
          if( lucro >= 2.1*lucro_min && volume >= 3 )
            {
               status = ":: VENDA Lucro para Melhorar Preço Médio. lucro >= 2.1*lucro_min && volume >= 3";
               Print(":: VENDA Lucro para Melhorar Preço Médio. lucro >= 2.1*lucro_min && volume >= 3");
               fechaVendaApagaGrid();
            } 
          if(lucro > 0 && volume >= 5 && score_v <= score_v_in)
            {
               status = ":: VENDA Breakeven Risco lucro > 0 && volume >= 5 && score_v <= score_v_in";
               Print(":: VENDA Breakeven Risco lucro > 0 && volume >= 5 && score_v <= score_v_in");
               fechaVendaApagaGrid();
            }
            
        }//compra out - LUCRO
      
      // ||| OUT COM LOSS <---- Reduzido LOSS
      if(tipo == "COMPRA" && PositionSelect(_Symbol))
        {
            if( score_v >= score_c*1.7 && volume >= num_cts_min )
              {
                  status = ":: GRID StopLoss - COMPRA... score_v >= score_c*1.7 && volume >= num_cts_min ";
                  Print(":: GRID StopLoss - COMPRA... score_v >= score_c*1.7 && volume >= num_cts_min ");
                  fechaCompraApagaGrid();
              }
            
            if( score_v >= score_v_out && score_c == 0)
              {
                  status = ":: GRID StopLoss - COMPRA... score_v >= score_v_out && score_c == 0 ";
                  Print(":: GRID StopLoss - COMPRA... score_v >= score_v_out && score_c == 0 ");
                  fechaCompraApagaGrid();
              }
           if( score_c <= score_c_out && score_v > score_c)
              {
                  status = ":: GRID StopLoss - COMPRA... score_c <= score_c_out && score_v > score_c ";
                  Print(":: GRID StopLoss - COMPRA... score_c <= score_c_out && score_v > score_c ");
                  fechaCompraApagaGrid();
              } 

        }
      
      if(tipo == "VENDA" && PositionSelect(_Symbol))
        {
            if( score_c >= score_v*1.7 && volume >= num_cts_min )
              {
                  status = ":: GRID StopLoss - VENDA... score_c >= score_v*1.7 && volume >= num_cts_min ";
                  Print(":: GRID StopLoss - VENDA... score_c >= score_v*1.7 && volume >= num_cts_min ");
                  fechaVendaApagaGrid();
              }
            if( score_c >= score_c_out && score_v == 0)
              {
                  status = ":: GRID StopLoss - VENDA... score_c >= score_c_out && score_v == 0 ";
                  Print(":: GRID StopLoss - VENDA... score_c >= score_c_out && score_v == 0 ");
                  fechaVendaApagaGrid();
              }
            
            if( score_v <= score_v_out && score_c > score_v)
              {
                  status = ":: GRID StopLoss - VENDA... score_v >= score_v_out && score_c > score_v ";
                  Print(":: GRID StopLoss - VENDA... score_v >= score_v_out && score_c > score_v ");
                  fechaVendaApagaGrid();
              }
        }
      

      // Ultrapassou o limite operacional
      if(PositionSelect(_Symbol) && (TimeToString(TimeCurrent(),TIME_MINUTES) >= limite_fecha_op) 
            && PositionGetTicket(0)>0)
        {
          Print(":::: LIMITE DE TEMPO OPERACIONAL ATINGIDO "+limite_fecha_op);
          CloseAllPositions();
          CancelAllPendingOrders();
          apagaObjetosLinhas();
          tipo = "-";
        }
              
      MostrarInfoOperacao();
      
  }//<-OnTick