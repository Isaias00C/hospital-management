"""Compatibilidade com o caminho antigo: executa o teste atual do artefato v2.0."""

from pathlib import Path
import runpy

runpy.run_path(str(Path(__file__).resolve().parents[1] / "teste_carregamento.py"), run_name="__main__")
