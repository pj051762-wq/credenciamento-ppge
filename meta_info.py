from datetime import datetime
from pathlib import Path
import subprocess
from zoneinfo import ZoneInfo

TZ_BR = ZoneInfo("America/Sao_Paulo")

def obter_ultima_atualizacao() -> str:
    repo_root = Path(__file__).resolve().parent
    try:
        iso_date = subprocess.check_output(
            ["git", "-C", str(repo_root), "log", "-1", "--format=%cI"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        if iso_date:
            dt = datetime.fromisoformat(iso_date).astimezone(TZ_BR)
            return dt.strftime("%d/%m/%Y %H:%M:%S %Z")
    except Exception:
        pass

    # Fallback: maior data de modificação entre os .py do projeto
    arquivos = [p for p in repo_root.rglob("*.py") if ".venv" not in p.parts]
    if not arquivos:
        return "Indisponível"
    ultimo_ts = max(p.stat().st_mtime for p in arquivos)
    dt = datetime.fromtimestamp(ultimo_ts, tz=TZ_BR)
    return dt.strftime("%d/%m/%Y %H:%M:%S %Z")
