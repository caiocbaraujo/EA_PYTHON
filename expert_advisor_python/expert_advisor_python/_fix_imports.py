"""
Helper para corrigir imports relativos quando executado diretamente
"""

import sys
import os
import importlib
import types

def fix_relative_imports():
    """Corrige imports relativos para funcionar quando executado diretamente"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(current_dir)
    
    # Adicionar ao path
    if parent_dir not in sys.path:
        sys.path.insert(0, parent_dir)
    if current_dir not in sys.path:
        sys.path.insert(0, current_dir)
    
    # Criar módulo fake para imports relativos
    if 'expert_advisor_python' not in sys.modules:
        expert_advisor_module = types.ModuleType('expert_advisor_python')
        expert_advisor_module.__path__ = [current_dir]
        sys.modules['expert_advisor_python'] = expert_advisor_module
    
    # Criar submódulos
    for submodule in ['config', 'data', 'strategy', 'simulation']:
        module_name = f'expert_advisor_python.{submodule}'
        if module_name not in sys.modules:
            module = types.ModuleType(module_name)
            module.__path__ = [os.path.join(current_dir, submodule)]
            sys.modules[module_name] = module

