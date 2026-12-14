"""Создание таблиц пользователей, сессий и сообщений."""
from alembic import op
import sqlalchemy as sa

revision = '001'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('users', sa.Column('id', sa.Integer, primary_key=True), sa.Column('username', sa.String(50), nullable=False), sa.Column('password_hash', sa.String(255), nullable=False))
    op.create_index('ix_users_username', 'users', ['username'], unique=True)
    op.create_table('sessions', sa.Column('id', sa.Integer, primary_key=True), sa.Column('user_id', sa.Integer, sa.ForeignKey('users.id'), nullable=False), sa.Column('created_at', sa.DateTime, nullable=False))
    op.create_index('ix_sessions_user_id', 'sessions', ['user_id'])
    op.create_table('messages', sa.Column('id', sa.Integer, primary_key=True), sa.Column('session_id', sa.Integer, sa.ForeignKey('sessions.id'), nullable=False), sa.Column('sender', sa.String(10), nullable=False), sa.Column('text', sa.Text, nullable=False), sa.Column('created_at', sa.DateTime, nullable=False))
    op.create_index('ix_messages_session_id', 'messages', ['session_id'])

def downgrade():
    op.drop_table('messages')
    op.drop_table('sessions')
    op.drop_table('users')
