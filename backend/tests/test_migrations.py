from sqlalchemy import create_engine, inspect, text

from backend import database


def _use_database(monkeypatch, tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'm.db'}")
    monkeypatch.setattr(database, "engine", engine)
    # env.py imports the engine from backend.database at run time.
    return engine


def test_migrations_create_schema_on_empty_database(monkeypatch, tmp_path):
    engine = _use_database(monkeypatch, tmp_path)

    database.run_migrations()

    tables = set(inspect(engine).get_table_names())
    assert {"projects", "library_papers", "alembic_version"} <= tables


def test_pre_migration_database_is_upgraded(monkeypatch, tmp_path):
    engine = _use_database(monkeypatch, tmp_path)
    with engine.begin() as conn:
        conn.execute(text(
            "CREATE TABLE sessions (id INTEGER PRIMARY KEY, title VARCHAR NOT NULL, "
            "created_at DATETIME, updated_at DATETIME)"
        ))
        conn.execute(text(
            "CREATE TABLE messages (id INTEGER PRIMARY KEY, session_id INTEGER NOT NULL, "
            "role VARCHAR NOT NULL, content VARCHAR NOT NULL, created_at DATETIME)"
        ))
        conn.execute(text("INSERT INTO sessions (title) VALUES ('old work')"))

    database.run_migrations()

    tables = set(inspect(engine).get_table_names())
    assert {"projects", "library_papers"} <= tables
    assert not {"sessions", "messages"} & tables  # v1 chat tables retired in 0005


def test_migrations_are_idempotent(monkeypatch, tmp_path):
    _use_database(monkeypatch, tmp_path)

    database.run_migrations()
    database.run_migrations()


def test_models_match_migrations(monkeypatch, tmp_path):
    """Fails when a model changes without a matching migration."""
    from alembic.autogenerate import compare_metadata
    from alembic.migration import MigrationContext

    import backend.models  # noqa: F401
    from backend.database import Base

    engine = _use_database(monkeypatch, tmp_path)
    database.run_migrations()

    with engine.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)

    assert diff == []
