import uuid
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import (
    JSON,
    Column,
    MetaData,
    String,
    Table,
    create_engine,
    delete,
    event,
    select,
    update,
)

metadata = MetaData()
evaluations = Table(
    "output_evaluations",
    metadata,
    Column("id", String, primary_key=True),
    Column("created_at", String, nullable=False),
    Column("result", JSON, nullable=False),
)
estimates = Table(
    "review_estimates",
    metadata,
    Column("id", String, primary_key=True),
    Column("status", String, nullable=False),
    Column("payload", JSON, nullable=False),
)


class Store:
    def __init__(self, url):
        if url.startswith("sqlite:///") and ":memory:" not in url:
            Path(url.removeprefix("sqlite:///")).parent.mkdir(
                parents=True, exist_ok=True
            )
        self.engine = create_engine(
            url,
            connect_args={"check_same_thread": False}
            if url.startswith("sqlite")
            else {},
        )
        if url.startswith("sqlite"):

            @event.listens_for(self.engine, "connect")
            def configure(connection, _):
                connection.execute("PRAGMA journal_mode=WAL")

        metadata.create_all(self.engine)

    def save(self, result):
        result = {
            **result,
            "id": str(uuid.uuid4()),
            "created_at": datetime.now(UTC).isoformat(),
        }
        with self.engine.begin() as c:
            c.execute(
                evaluations.insert().values(
                    id=result["id"], created_at=result["created_at"], result=result
                )
            )
        return result

    def get(self, ident):
        with self.engine.connect() as c:
            value = c.execute(
                select(evaluations.c.result).where(evaluations.c.id == ident)
            ).scalar_one_or_none()
        if value is None:
            raise KeyError(ident)
        return value

    def list(self):
        with self.engine.connect() as c:
            return list(
                c.execute(
                    select(evaluations.c.result)
                    .order_by(evaluations.c.created_at.desc())
                    .limit(100)
                ).scalars()
            )

    def delete(self, ident):
        with self.engine.begin() as c:
            return (
                c.execute(delete(evaluations).where(evaluations.c.id == ident)).rowcount
                > 0
            )

    def set_review(self, ident, review):
        result = self.get(ident)
        result["ai_review"] = review
        with self.engine.begin() as c:
            c.execute(
                update(evaluations)
                .where(evaluations.c.id == ident)
                .values(result=result)
            )
        return result

    def estimate(self, payload):
        result = {
            "id": str(uuid.uuid4()),
            "created_at": datetime.now(UTC).isoformat(),
            **payload,
        }
        with self.engine.begin() as c:
            c.execute(
                estimates.insert().values(
                    id=result["id"], status="ready", payload=result
                )
            )
        return result

    def claim(self, ident):
        with self.engine.begin() as c:
            value = c.execute(
                select(estimates.c.payload).where(estimates.c.id == ident)
            ).scalar_one_or_none()
            if value is None:
                raise KeyError(ident)
            claimed = c.execute(
                update(estimates)
                .where(estimates.c.id == ident, estimates.c.status == "ready")
                .values(status="used")
            ).rowcount
            if not claimed:
                raise ValueError("This approval has already been used")
        return value
