from agentcrash.config import Settings
from agentcrash.db import make_engine
from alembic import context

engine = make_engine(Settings().database_url)
with engine.connect() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
