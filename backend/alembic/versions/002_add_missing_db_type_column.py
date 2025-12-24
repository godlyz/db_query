"""Add missing db_type column to databaseconnections

Revision ID: 002
Revises: 001
Create Date: 2025-01-15

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '002'
down_revision: Union[str, None] = '001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add missing db_type column to databaseconnections table."""
    # Add db_type column to databaseconnections table
    op.add_column('databaseconnections', sa.Column('db_type', sa.String(length=20), nullable=True))

    # Update existing rows to use postgresql as default
    op.execute("UPDATE databaseconnections SET db_type = 'postgresql' WHERE db_type IS NULL")


def downgrade() -> None:
    """Remove db_type column from databaseconnections table."""
    op.drop_column('databaseconnections', 'db_type')