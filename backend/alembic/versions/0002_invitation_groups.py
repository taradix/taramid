"""Invite to groups through Keycloak users.

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column("invitations", "roles", new_column_name="groups")
    op.add_column("invitations", sa.Column("user_id", sa.Uuid(), nullable=True))
    # Pending invitations had roles and no Keycloak user to email.
    op.execute("UPDATE invitations SET status = 'expired' WHERE status = 'pending'")


def downgrade():
    op.drop_column("invitations", "user_id")
    op.alter_column("invitations", "groups", new_column_name="roles")
