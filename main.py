"""
Ponto de entrada do Scan Insli.

Rodar em modo desenvolvimento:   python main.py
Compilar (feito pelo GitHub Actions): veja .github/workflows/build.yml
"""

from scan_insli.interface.app import iniciar

if __name__ == "__main__":
    iniciar()
