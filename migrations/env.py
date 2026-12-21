from alembic import context
from sqlalchemy import create_engine, pool

from backend.core.config import database_url
from backend.models import Base

url = database_url().set(drivername="sqlite")
options = dict(target_metadata=Base.metadata, render_as_batch=True, compare_type=True)

if context.is_offline_mode():
    context.configure(url=url, literal_binds=True, **options)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, **options)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
