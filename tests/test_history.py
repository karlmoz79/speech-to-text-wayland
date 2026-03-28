import sqlite3
from pathlib import Path
from voxflow.data.history import HistoryManager

def test_history_manager_adds_and_retrieves_entries(tmp_path: Path):
    db_path = tmp_path / "test.db"
    manager = HistoryManager(db_path=db_path)

    # Test initial empty state
    assert len(manager.get_recent_entries()) == 0

    # Test adding entries
    entry1 = manager.add_entry("Hola mundo")
    entry2 = manager.add_entry("Prueba de audio")

    assert entry1.id == 1
    assert entry2.id == 2

    # Test retrieval (ordered by newest first)
    recent = manager.get_recent_entries()
    assert len(recent) == 2
    assert recent[0].content == "Prueba de audio"
    assert recent[1].content == "Hola mundo"

    # Test delete
    manager.delete_entry(entry1.id)
    recent_after_delete = manager.get_recent_entries()
    assert len(recent_after_delete) == 1
    assert recent_after_delete[0].id == 2

    manager.close()
