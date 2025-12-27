# Como Executar o Expert Advisor

## Opção 1: Executar como Módulo Python (Recomendado)

Do diretório raiz do projeto (`EA_GLOBAL`):

```bash
python -m expert_advisor_python.main
```

## Opção 2: Usar o Script Wrapper

Do diretório raiz do projeto:

```bash
python run_backtest.py
```

## Opção 3: Executar do Diretório expert_advisor_python

Se você estiver dentro do diretório `expert_advisor_python`:

```bash
python run.py
```

## Por que não funciona `python main.py` diretamente?

Quando você executa `python main.py` diretamente do diretório `expert_advisor_python`, o Python não reconhece `expert_advisor_python` como um pacote. Os módulos internos usam imports relativos (`..config`, `..data`, etc.) que só funcionam quando o código é executado como parte de um pacote Python.

## Solução Alternativa

Se você realmente precisa executar `python main.py` diretamente, você pode modificar temporariamente o `main.py` para usar imports absolutos, mas isso não é recomendado porque quebra a estrutura de pacotes.

A melhor prática é sempre executar como módulo Python usando uma das opções acima.

