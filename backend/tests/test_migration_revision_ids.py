"""Los ids de revisión caben en `alembic_version.version_num` (VARCHAR(32)).

SQLite no lo aplica y Postgres sí: un id largo solo rompe en el job «Migraciones · Postgres real»
(#911, `0027_agent_profile_model_nullable` tenía 33 caracteres).
"""
import re
from pathlib import Path

VERSIONS = Path(__file__).resolve().parent.parent / "alembic" / "versions"


def test_los_ids_de_revision_caben_en_alembic_version():
    largos = []
    for f in sorted(VERSIONS.glob("*.py")):
        m = re.search(r'^revision\s*=\s*["\']([^"\']+)["\']', f.read_text(encoding="utf-8"), re.M)
        if m and len(m.group(1)) > 32:
            largos.append(f"{m.group(1)} ({len(m.group(1))})")
    assert not largos, f"ids de revisión de más de 32 caracteres: {largos}"
