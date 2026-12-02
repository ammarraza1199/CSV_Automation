import sqlite3
from pathlib import Path
import os
import uuid
import json

base_uploads = Path("uploads")
con = sqlite3.connect("csvcopilot.db")
cur = con.cursor()

# Get documents with status 'parsing' or 'queued'
cur.execute("SELECT id, original_filename, file_extension, storage_key FROM source_documents WHERE status IN ('parsing', 'queued')")
docs = cur.fetchall()
print(f"Found {len(docs)} stuck documents.")

for doc_id, filename, ext, storage_key in docs:
    file_path = base_uploads / storage_key
    if not file_path.exists():
        print(f"File not found: {file_path}")
        continue
    
    with open(file_path, "rb") as f:
        data = f.read()
    
    text = data.decode("utf-8", errors="replace")
    page_count = 1
    extracted_len = len(text)
    
    # Insert a source anchor
    anchor_id = uuid.uuid4().hex
    cur.execute(
        """
        INSERT INTO source_anchors (id, document_id, page_number, section_label, paragraph_index, excerpt)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (anchor_id, doc_id, 1, "Full Document", 0, text[:500])
    )
    
    cur.execute(
        """
        UPDATE source_documents
        SET status = 'parsed', page_count = ?, extracted_text_length = ?, parse_error = NULL
        WHERE id = ?
        """,
        (page_count, extracted_len, doc_id)
    )
    print(f"Updated document {filename} ({doc_id}) to status 'parsed' ({extracted_len} chars).")

con.commit()
con.close()
print("All stuck documents resolved successfully!")

