void OnTimer()
  {
//---
      int seg = espera_seg;
      
      if(liberado && k<3) //liberado && k<2
        {
         k++;
         Print("Espera! Passou ", k," segundo(s).");
        }
      if(k>2) //k>1
        {
         fazleitura = true;
         liberado = false;
         Print(":: Libera rastreio dos arquivos...");
         k = 0;
        }
      
      if(fazleitura)
        {
                      
            //-- Ler Última Linha Radar Ibov Quant
            string ulima_linha_radar   = LerUltimaLinhaCSV("DADOS_RADAR_IBOV_"+TimeToString(TimeCurrent(),TIME_DATE)+".csv");
            string ulima_linha_di      = LerUltimaLinhaCSV("DADOS_DI_QUANT_"+TimeToString(TimeCurrent(),TIME_DATE)+".csv");
            string ultima_linha_volvol = LerUltimaLinhaCSV("DADOS_VOLVOL_"+TimeToString(TimeCurrent(),TIME_DATE)+".csv"); 
            
            // Divide a string pelos ';'
            string partes_RADAR[];
            string partes_DI[];
            string partes_VOLVOL[];
            
            
            int total_radar = StringSplit(ulima_linha_radar, ';', partes_RADAR);
            int total_di = StringSplit(ulima_linha_di, ';', partes_DI);
            int total_volvol = StringSplit(ultima_linha_volvol, ';', partes_VOLVOL);
           
            
            datetime Data_Radar = StringToTime(partes_RADAR[0]);
            double   P_Radar_Ibov0 = StringToDouble(partes_RADAR[1]);
            double   P_Radar_Ibov1 = StringToDouble(partes_RADAR[2]);
            double   P_Radar_Ibov2 = StringToDouble(partes_RADAR[3]);
            double   P_ProbAltaCorrPond = StringToDouble(partes_RADAR[4]);
            double   P_Radar_Ind_C = StringToDouble(partes_RADAR[5]);
            double   P_Radar_Ind_V = StringToDouble(partes_RADAR[6]);
            
            datetime Data_Di = StringToTime(partes_DI[0]);
            double   P_Ibov0 = StringToDouble(partes_DI[1]);
            double   P_Ibov1 = StringToDouble(partes_DI[2]);
            double   P_Ibov2 = StringToDouble(partes_DI[3]);
            double   Per7 = StringToDouble(partes_DI[4]);
            double   Per14 = StringToDouble(partes_DI[5]);
            double   Per21 = StringToDouble(partes_DI[6]);
                  
            datetime Data_Volvol = StringToTime(partes_VOLVOL[0]);
            double   P_Volvol_Ibov0 = StringToDouble(partes_VOLVOL[1]);
            double   P_Volvol_Ibov1 = StringToDouble(partes_VOLVOL[2]);
            double   P_Volvol_Ibov2 = StringToDouble(partes_VOLVOL[3]);
            double   Temp_Normal = StringToDouble(partes_VOLVOL[4]);
            double   Temp_Med = StringToDouble(partes_VOLVOL[5]);
            double   Temp_Filtro = StringToDouble(partes_VOLVOL[6]);
            double   Ind_C = StringToDouble(partes_VOLVOL[7]);
            double   Ind_V = StringToDouble(partes_VOLVOL[8]);
            double   Med_Mais = StringToDouble(partes_VOLVOL[9]);
            double   Med_Menos = StringToDouble(partes_VOLVOL[10]);
            
            score_c = ScoreNormalizado_COMPRA(P_ProbAltaCorrPond,P_ProbAltaCorrPond,P_Radar_Ind_C,P_Radar_Ind_V,Per7,Per14,Per21,Temp_Normal,
                 Temp_Med,Temp_Filtro,Ind_C,Ind_V,Med_Mais,Med_Menos);
           
            score_v = ScoreNormalizado_VENDA(P_ProbAltaCorrPond,P_ProbAltaCorrPond,P_Radar_Ind_C,P_Radar_Ind_V,Per7,Per14,Per21,Temp_Normal,
                 Temp_Med,Temp_Filtro,Ind_C,Ind_V,Med_Mais,Med_Menos);    
            
            //-- Salvar scores c e v em vetores
            ArrayResize(V_ScoreC,ks+1);
            ArrayResize(V_ScoreV,ks+1);
            ArrayResize(Xevol,ks+1);
            
            V_ScoreC[ks] = score_c;
            V_ScoreV[ks] = score_v;
            Xevol[ks] = ks;

            ks++;
            bool cresce_c = IsMonotonic(V_ScoreC,3,true);
            bool cresce_v = IsMonotonic(V_ScoreV,3,true);
            
            //LerArquivosParaScoreCompraVenda(score_c,score_v);
            MERCADO M_C = Classificar(score_c);
            MERCADO M_V = Classificar(score_v); 
            Forca_C = EnumToString(M_C);
            Forca_V = EnumToString(M_V);
            rankdia = RankDia()*100;
            
            string t = Data_Volvol+" Score C = "+DoubleToString(score_c,1)+" -> "+EnumToString(M_C)+
             ", | V = "+ DoubleToString(score_v,1)+" -> "+EnumToString(M_V)+
             ", Cresce? C = "+cresce_c+", V = "+cresce_v+", RankDia= "+DoubleToString(rankdia,1);
            Print(t );
            
            double pricesIbov[];
            CopyClose(_Symbol,_Period,1,3,pricesIbov);
            ArraySetAsSeries(pricesIbov,true);
            SymbolInfoTick(_Symbol,tick);
            
            SaveDataEA_Global("EA_GLOBAL_"+TimeToString(TimeCurrent(),TIME_DATE)+".csv",tick.time,pricesIbov,score_c,score_v,rankdia);
            
           
            // |||| Sinais de Entrada baseadas nos pontos proximos de FUNDO (RankDia<10) e TOPO(RankDia>90)
            if( rankdia >= rank_topo ) // muito no topo - pq rank acima de 90 -- mais restritivo
              {
                  // mais restrições
                  if(score_c >= score_c_in  && score_v==0) // && score_v==0
                    {
                        libera_compra = true;
                        libera_venda = false;
                        
                    }
                  
              }else
                 {
                   // mais leve as entradas de compra
                   if(score_c >= score_c_in && score_c > score_v*1.5 ) //&& score_c > score_v*0.6 
                    {
                        libera_compra = true;
                        libera_venda = false;
                        
                    }
                  
                 }//<- COMPRA
            
            if( rankdia <= rank_fundo ) // muito no fundo - pq rank abaixo de 10
              {
                     if(score_v >= score_v_in  && score_c == 0)  //&& score_c == 0
                       {
                           libera_compra = false;
                           libera_venda = true;
                           
                       }
              }else
                 {
                     if(score_v >= score_v_in && score_v > score_c*1.5  ) //&& score_v > score_c*0.6
                       {
                           libera_compra = false;
                           libera_venda = true;
                           
                       }
                 }//<- VENDA
            

            if(score_c < score_c_in && score_v < score_v_in)
              {
                  libera_compra = false;
                  libera_venda = false;
                  num_in_seq_v = 0;
                  num_in_seq_c = 0;
              }
            
            fazleitura = false;
        }
  }