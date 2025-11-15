"""create resumes table

Revision ID: c44d73d7b6cc
Revises:
Create Date: 2025-10-24 12:44:58.094972
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'c44d73d7b6cc'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Upgrade schema."""
    # Create resumes table (if it doesn't already exist)
    op.create_table(
        'resumes',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('email', sa.String(length=150), nullable=False),
        sa.Column('job_title', sa.String(length=150), nullable=True),
        sa.Column('skills', sa.Text(), nullable=True),
        sa.Column('experience', sa.Text(), nullable=True),
        sa.Column('ai_resume_text', sa.Text(), nullable=True),
        sa.Column('cover_letter_text', sa.Text(), nullable=True),
        sa.Column('pdf_path', sa.String(length=500), nullable=True),
        sa.Column('paid', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('created_at', postgresql.TIMESTAMP(), nullable=False, server_default=sa.text('now()'))
    )

    # Add index on email for faster lookup
    op.create_index('ix_resumes_email', 'resumes', ['email'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    # Drop resumes table if needed
    op.drop_index('ix_resumes_email', table_name='resumes')
    op.drop_table('resumes')
