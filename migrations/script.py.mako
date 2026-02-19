"""AI Assistant Migration Script

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}

Message: ${message}
Author: Nare
"""

from typing import Sequence, Union
from datetime import datetime
import logging

from alembic import op
import sqlalchemy as sa
${imports if imports else ""}


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("alembic.migration")

revision: str = ${repr(up_revision)}
down_revision: Union[str, Sequence[str], None] = ${repr(down_revision)}
branch_labels: Union[str, Sequence[str], None] = ${repr(branch_labels)}
depends_on: Union[str, Sequence[str], None] = ${repr(depends_on)}

def table_exists(table_name: str) -> bool:
    """Check if a table exists in the database."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    return table_name in inspector.get_table_names()


def column_exists(table_name: str, column_name: str) -> bool:
    """Check if a column exists in a table."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = [c['name'] for c in inspector.get_columns(table_name)]
    return column_name in columns

def upgrade() -> None:
    """Upgrade schema."""
    logger.info("Starting upgrade: %s - %s", revision, ${repr(message)})
    ${upgrades if upgrades else "pass"}
    logger.info("Finished upgrade: %s", revision)


def downgrade() -> None:
    """Downgrade schema."""
    logger.info("Starting downgrade: %s - %s", revision, ${repr(message)})
    ${downgrades if downgrades else "pass"}
    logger.info("Finished downgrade: %s", revision)
