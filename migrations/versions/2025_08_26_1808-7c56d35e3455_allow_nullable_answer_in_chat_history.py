"""AI Assistant Migration Script

Revision ID: 7c56d35e3455
Revises: 9a961f3a69ce
Create Date: 2025-08-26 18:08:02.012588

Message: Allow nullable answer in chat_history
Author: Nare
"""

from typing import Sequence, Union
from datetime import datetime
import logging

from alembic import op
import sqlalchemy as sa



logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("alembic.migration")

revision: str = '7c56d35e3455'
down_revision: Union[str, Sequence[str], None] = '9a961f3a69ce'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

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
    logger.info("Starting upgrade: %s - %s", revision, 'Allow nullable answer in chat_history')
    pass
    logger.info("Finished upgrade: %s", revision)


def downgrade() -> None:
    """Downgrade schema."""
    logger.info("Starting downgrade: %s - %s", revision, 'Allow nullable answer in chat_history')
    pass
    logger.info("Finished downgrade: %s", revision)
