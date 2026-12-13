import sqlite3
from pathlib import Path
from datetime import datetime
import os
import tempfile

DB = Path(os.environ.get("CAREERPILOT_DB", str(Path(__file__).resolve().parent / "backend" / "workspace.sqlite3")))
BACKUPS = Path(__file__).resolve().parent / "backups"

def copy_db(source, target):
    with sqlite3.connect(source.as_uri()+"?mode=ro", uri=True) as src:
        if src.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("Database integrity check failed")
        tables = {r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"accounts","jobs","applications","profiles"} <= tables:
            raise ValueError("Not a CareerPilot database")
        with sqlite3.connect(target) as dst:
            src.backup(dst)
def backup():
    BACKUPS.mkdir(exist_ok=True)
    target = BACKUPS / ("workspace-"+datetime.now().strftime("%Y%m%d-%H%M%S-%f")+".sqlite3")
    copy_db(DB.resolve(), target)
    print("Backup:", target)
def restore():
    files = sorted(BACKUPS.glob("workspace-*.sqlite3"), reverse=True)
    for i,p in enumerate(files,1): print(i,p.name)
    if not files: print("No backups"); return
    index=int(input("Backup number: "))
    if not 1 <= index <= len(files): raise ValueError("Invalid selection")
    if input("Stop CareerPilot first. Type RESTORE to replace the current database: ") != "RESTORE": return
    if DB.exists(): backup()
    DB.parent.mkdir(parents=True,exist_ok=True)
    copy_db(files[index-1].resolve(), DB)
    with sqlite3.connect(DB) as con: con.execute("DELETE FROM sessions")
    print("Restored. Sign in again.")
if __name__ == "__main__":
    try:
        choice=input("1 Backup / 2 Restore: ")
        if choice=="1": backup()
        elif choice=="2": restore()
    except Exception as e: print("Operation failed:",e)
    input("Press Enter to close.")
