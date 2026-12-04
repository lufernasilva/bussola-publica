import subprocess
import sys
from pathlib import Path

PASTA_RAIZ = Path(__file__).resolve().parent

ETAPAS = [
    ("Etapa 1 — Extração (API da Câmara)", PASTA_RAIZ / "src" / "etl_camara.py"),
    ("Etapa 2 — Carga no Supabase",        PASTA_RAIZ / "src" / "carga_supabase.py"),
    ("Etapa 3 — Classificação e resumo com IA", PASTA_RAIZ / "src" / "ia_classificacao.py"),
]

for nome, script in ETAPAS:
    print(f"\n### {nome}", flush=True)  # flush: mantém a ordem do log no GitHub Actions
    resultado = subprocess.run([sys.executable, str(script)], cwd=PASTA_RAIZ)
    if resultado.returncode != 0:        # 0 = deu certo; qualquer outro número = erro
        print(f"{nome} falhou. As próximas etapas não serão executadas.")
        sys.exit(1)

print("\nPipeline concluído com sucesso.")