"""
Permite executar como módulo: python -m expert_advisor_python
"""

from expert_advisor_python.main import main

if __name__ == "__main__":
    import sys
    try:
        results = main()
        print("\nBacktest concluído com sucesso!")
    except Exception as e:
        print(f"\nERRO durante execução: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

