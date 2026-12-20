"""`agent_profiles.model` admite NULL: «sin modelo propio» (#911).

Los `.agent.md` de publicador/orquestador declaran `model: null` y el editor ya puede guardarlo;
NULL se resuelve por la cascada (.agent.md -> default del proveedor). Las filas previas no cambian.

Revision ID: 0027_agent_profile_model_nullable
Revises: 0026_brief_resultados
"""
import sqlalchemy as sa
from alembic import op

revision = "0027_agent_profile_model_nullable"
down_revision = "0026_brief_resultados"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("agent_profiles") as batch:
        batch.alter_column("model", existing_type=sa.String(length=128), nullable=True)


def downgrade() -> None:
    op.execute("UPDATE agent_profiles SET model = 'llama3.2:1b' WHERE model IS NULL")
    with op.batch_alter_table("agent_profiles") as batch:
        batch.alter_column("model", existing_type=sa.String(length=128), nullable=False)
