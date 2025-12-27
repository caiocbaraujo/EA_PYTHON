# Como Iniciar o Projeto

## Pré-requisitos

1. **Python 3.7+** instalado
2. **Pandas e NumPy** instalados

### Instalar dependências:

```bash
pip install pandas numpy
```

Ou usando o arquivo requirements.txt:

```bash
cd expert_advisor_python
pip install -r requirements.txt
```

## Formas de Executar

### Opção 1: Executar como Módulo Python (Recomendado)

Do diretório raiz do projeto (`EA_GLOBAL`):

```bash
python -m expert_advisor_python.main
```

### Opção 2: Usar o Script Wrapper

Do diretório raiz do projeto (`EA_GLOBAL`):

```bash
python run_backtest.py
```

### Opção 3: Executar do Diretório expert_advisor_python

Dentro do diretório `expert_advisor_python`:

```bash
python run.py
```

## Estrutura de Diretórios Esperada

```
EA_GLOBAL/
├── dados.csv                    # Dados de ticks (ou tempdata.csv para teste)
├── DADOS_RADAR_IBOV_*.csv      # Metadados (opcional)
├── DADOS_DI_QUANT_*.csv        # Metadados (opcional)
├── DADOS_VOLVOL_*.csv          # Metadados (opcional)
├── EA_GLOBAL_*.csv             # Metadados (recomendado - tem scores)
├── run_backtest.py              # Script wrapper
└── expert_advisor_python/
    ├── main.py
    ├── run.py
    └── ...
```

## O que Acontece ao Executar

1. **Detecção de Metadados**: O sistema verifica quais datas têm metadados disponíveis
2. **Carregamento de Dados**: Carrega ticks do `dados.csv` (ou `tempdata.csv`)
3. **Filtragem**: Filtra dados apenas para datas com metadados completos
4. **Processamento**: Converte ticks em candles de 1 minuto
5. **Backtest**: Executa simulação do Expert Advisor
6. **Resultados**: Gera relatório e salva em `backtest_results.csv`

## Exemplo de Execução Completa

```bash
# 1. Navegar para o diretório do projeto
cd "C:\Users\ojuar\OneDrive\Documentos\Zomma Quant\DAYTRADE\EA_GLOBAL"

# 2. Executar o backtest
python -m expert_advisor_python.main
```

## Saída Esperada

```
======================================================================
INICIALIZANDO BACKTEST
======================================================================

1. Verificando metadados disponíveis...
   Datas com metadados disponíveis: 1
   - 2025-11-27

2. Carregando dados de ticks...
   Total de ticks carregados: 4,273,012

3. Filtrando dados para datas com metadados...
   Datas válidas (tick + metadados): 1
   - 2025-11-27
   Ticks após filtro: X

4. Processando ticks em candles...
   Candles criados: X candles de 1 minuto

5. Período do backtest:
   Início: 2025-11-27 HH:MM:SS
   Fim: 2025-11-27 HH:MM:SS

======================================================================
INICIANDO BACKTEST COM X CANDLES
======================================================================

[Backtest executando...]

======================================================================
RELATÓRIO DE PERFORMANCE
======================================================================
Total de Trades: X
Lucro Total: R$ X.XX
Taxa de Acerto: XX.XX%
...

Resultados salvos em: backtest_results.csv
```

## Solução de Problemas

### Erro: "Nenhum metadado encontrado"
- **Verifique o diretório base**: O sistema mostra onde está procurando
- **Verifique se os CSVs estão no diretório correto**: Devem estar no diretório raiz (`EA_GLOBAL/`)
- **Verifique os nomes dos arquivos**: Devem seguir o padrão:
  - `EA_GLOBAL_YYYY.MM.DD.csv`
  - `DADOS_RADAR_IBOV_YYYY.MM.DD.csv`
  - `DADOS_DI_QUANT_YYYY.MM.DD.csv`
  - `DADOS_VOLVOL_YYYY.MM.DD.csv`
- **Exemplo correto**: `EA_GLOBAL_2025.11.27.csv` (com pontos, não hífens)

### Erro: "Nenhuma data comum encontrada"
- Verifique se há dados de tick para as datas dos metadados
- Verifique se o formato de data nos ticks corresponde às datas dos CSVs
- O sistema mostra quais datas têm metadados e quais têm ticks

### Erro: "NameError: name 'pkg' is not defined"
- Use `python main.py` diretamente (já corrigido)
- Ou use `python -m expert_advisor_python.main` do diretório raiz

### Erro de Import
- Certifique-se de executar do diretório correto
- Use uma das 3 opções de execução listadas acima
- Se executar `python main.py` diretamente, certifique-se de estar no diretório `expert_advisor_python`

## Personalização

Para ajustar parâmetros, edite `expert_advisor_python/config/parameters.py` ou crie uma instância customizada:

```python
from expert_advisor_python.config.parameters import EAParameters
from expert_advisor_python.simulation.backtest_engine import BacktestEngine

params = EAParameters()
params.meta_diaria_real = 100.0
params.score_c_in = 40.0

engine = BacktestEngine("dados.csv", params)
results = engine.run()
```

