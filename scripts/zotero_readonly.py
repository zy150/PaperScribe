#!/usr/bin/env python3
"""Read-only Zotero lookup for paper PDFs."""

from __future__ import annotations

import argparse
import json
import shutil
import sqlite3
import tempfile
from pathlib import Path


def copy_db(zotero_db: Path) -> Path:
    if not zotero_db.exists():
        raise FileNotFoundError(f"Zotero database not found: {zotero_db}")
    temp_dir = Path(tempfile.mkdtemp(prefix="paper-scribe-zotero-"))
    temp_db = temp_dir / "zotero.sqlite"
    shutil.copy2(zotero_db, temp_db)
    return temp_db


def connect_readonly(zotero_db: Path) -> sqlite3.Connection:
    temp_db = copy_db(zotero_db)
    return sqlite3.connect(temp_db)


def item_field_subquery(field: str) -> str:
    return f"""
      (SELECT idv.value FROM itemData id
       JOIN itemDataValues idv ON id.valueID = idv.valueID
       JOIN fields f ON id.fieldID = f.fieldID
       WHERE id.itemID = i.itemID AND f.fieldName = '{field}' LIMIT 1)
    """


def search(conn: sqlite3.Connection, keyword: str, limit: int = 20) -> list[dict]:
    cursor = conn.cursor()
    cursor.execute(
        f"""
        SELECT i.itemID,
               {item_field_subquery('title')} AS title,
               {item_field_subquery('date')} AS date,
               {item_field_subquery('url')} AS url,
               EXISTS(
                 SELECT 1 FROM itemAttachments ia
                 WHERE ia.parentItemID = i.itemID AND ia.contentType = 'application/pdf'
               ) AS has_pdf
        FROM items i
        WHERE i.itemTypeID != 14
          AND title LIKE ?
        ORDER BY date DESC
        LIMIT ?
        """,
        (f"%{keyword}%", limit),
    )
    return [
        {"item_id": row[0], "title": row[1], "date": row[2], "url": row[3], "has_pdf": bool(row[4])}
        for row in cursor.fetchall()
    ]


def pdf_path(conn: sqlite3.Connection, item_id: int, zotero_storage: Path) -> dict:
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT ia.path, child.key,
               (SELECT idv.value FROM itemData id
                JOIN itemDataValues idv ON id.valueID = idv.valueID
                JOIN fields f ON id.fieldID = f.fieldID
                WHERE id.itemID = ia.parentItemID AND f.fieldName = 'title' LIMIT 1) AS title
        FROM itemAttachments ia
        JOIN items child ON ia.itemID = child.itemID
        WHERE ia.parentItemID = ? AND ia.contentType = 'application/pdf'
        LIMIT 1
        """,
        (item_id,),
    )
    row = cursor.fetchone()
    if not row:
        return {"item_id": item_id, "pdf_path": None, "exists": False, "error": "No PDF attachment found"}
    path, key, title = row
    if path and path.startswith("storage:"):
        full_path = zotero_storage / key / path.replace("storage:", "", 1)
    else:
        full_path = Path(path).expanduser() if path else None
    return {
        "item_id": item_id,
        "title": title,
        "pdf_path": str(full_path) if full_path else None,
        "exists": bool(full_path and full_path.exists()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Read-only Zotero lookup")
    parser.add_argument("--db", required=True, help="Path to zotero.sqlite")
    parser.add_argument("--storage", required=True, help="Path to Zotero storage directory")
    subparsers = parser.add_subparsers(dest="command", required=True)

    search_parser = subparsers.add_parser("search", help="Search paper titles")
    search_parser.add_argument("keyword")
    search_parser.add_argument("--limit", type=int, default=20)

    pdf_parser = subparsers.add_parser("pdf", help="Resolve PDF path by Zotero ItemID")
    pdf_parser.add_argument("item_id", type=int)

    args = parser.parse_args()
    db = Path(args.db).expanduser()
    storage = Path(args.storage).expanduser()

    conn = connect_readonly(db)
    try:
        if args.command == "search":
            result = search(conn, args.keyword, args.limit)
        else:
            result = pdf_path(conn, args.item_id, storage)
    finally:
        conn.close()

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
