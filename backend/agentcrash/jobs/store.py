import uuid
from datetime import UTC, datetime

from sqlalchemy import JSON, Column, MetaData, String, Table, select, update

from agentcrash.db import make_engine

metadata = MetaData()
records = Table(
    "lab_records",
    metadata,
    Column("id", String, primary_key=True),
    Column("kind", String, nullable=False, index=True),
    Column("status", String),
    Column("parent_id", String, index=True),
    Column("payload", JSON, nullable=False),
    Column("created_at", String, nullable=False),
)


class Store:
    def __init__(self, url):
        self.engine = make_engine(url)
        metadata.create_all(self.engine)

    def create(self, kind, payload, status="completed", parent_id=None):
        ident = str(uuid.uuid4())
        with self.engine.begin() as c:
            c.execute(
                records.insert().values(
                    id=ident,
                    kind=kind,
                    status=status,
                    parent_id=parent_id,
                    payload=payload,
                    created_at=datetime.now(UTC).isoformat(),
                )
            )
        return self.get(ident)

    def get(self, ident):
        with self.engine.connect() as c:
            row = (
                c.execute(select(records).where(records.c.id == ident))
                .mappings()
                .first()
            )
            if row is None:
                raise KeyError(ident)
            return dict(row)

    def list(self, kind, parent_id=None):
        query = (
            select(records).where(records.c.kind == kind).order_by(records.c.created_at)
        )
        if parent_id is not None:
            query = query.where(records.c.parent_id == parent_id)
        with self.engine.connect() as c:
            return [dict(row) for row in c.execute(query).mappings()]

    def update(self, ident, payload=None, status=None):
        values = {}
        if payload is not None:
            values["payload"] = payload
        if status is not None:
            values["status"] = status
        with self.engine.begin() as c:
            c.execute(update(records).where(records.c.id == ident).values(**values))
        return self.get(ident)

    def claim(self, ident, expected, new_status):
        with self.engine.begin() as c:
            result = c.execute(
                update(records)
                .where(records.c.id == ident, records.c.status == expected)
                .values(status=new_status)
            )
            return result.rowcount == 1

    def interrupt_running(self):
        with self.engine.begin() as c:
            c.execute(
                update(records)
                .where(records.c.status == "running")
                .values(status="interrupted")
            )
