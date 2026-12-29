from sqlalchemy import create_engine, inspect, text

from app import db


def test_upgrade_unversioned_database(monkeypatch):
    engine = create_engine("sqlite://")
    db.Base.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE import_jobs"))
        connection.execute(text("ALTER TABLE issues DROP COLUMN in_snapshot"))
    monkeypatch.setattr(db, "engine", engine)
    db.init_db()
    assert "in_snapshot" in {column["name"] for column in inspect(engine).get_columns("issues")}
    assert "import_jobs" in inspect(engine).get_table_names()
