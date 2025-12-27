"""
Script para executar o backtest diretamente do diretório expert_advisor_python
Execute: python run.py

Este script executa o main.py como um módulo Python do diretório pai.
"""

import sys
import os
import subprocess

if __name__ == "__main__":
    # Obter diretórios
    current_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(current_dir)
    
    # Executar como módulo Python do diretório pai
    python_exe = sys.executable
    result = subprocess.run(
        [python_exe, "-m", "expert_advisor_python.main"],
        cwd=parent_dir
    )
    sys.exit(result.returncode)

