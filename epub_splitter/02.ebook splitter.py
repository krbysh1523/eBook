# pip install ebooklib beautifulsoup4

from ebooklib import epub, ITEM_DOCUMENT
from bs4 import BeautifulSoup
import os
import re

REMOVE_TEXT = "OceanofPDF.com"

def split_kokoro_safe(text, max_chars=200):
    """
    Split text into chunks safe for Kokoro (<< 510 phonemes).
    Keeps word boundaries.
    """
    chunks = []
    current = ""

    for word in text.split():
        if len(current) + len(word) + 1 > max_chars:
            chunks.append(current.strip())
            current = word
        else:
            current += " " + word

    if current.strip():
        chunks.append(current.strip())

    return chunks

def split_epub_by_chapter(epub_path):
    book = epub.read_epub(epub_path)
    chapters = []

    for item in book.get_items():
        if item.get_type() == ITEM_DOCUMENT:
            soup = BeautifulSoup(item.get_content(), "html.parser")

            # Remove scripts and styles
            for tag in soup(["script", "style"]):
                tag.decompose()

            text = soup.get_text(separator="\n").strip()

            # ✅ REMOVE "OceanofPDF.com" everywhere (case-insensitive)
            text = re.sub(r"OceanofPDF\.com", "", text, flags=re.IGNORECASE)

            # Skip short sections such as TOC
            if len(text) > 200:
                chapters.append({
                    "id": item.id,
                    "file": item.get_name(),
                    "text": text.strip()
                })

    return chapters


def save_chapters(chapters, output_dir):
    os.makedirs(output_dir, exist_ok=True)

    for i, chapter in enumerate(chapters, start=1):
        filename = f"chapter_{i:02}.txt"
        path = os.path.join(output_dir, filename)

        safe_chunks = split_kokoro_safe(chapter["text"])

        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(safe_chunks))


# ======================
# Batch EPUB processing
# ======================

BASE_DIR = "."

for file in os.listdir(BASE_DIR):
    if not file.lower().endswith(".epub"):
        continue

    epub_path = os.path.join(BASE_DIR, file)
    file_name = os.path.splitext(file)[0]
    output_dir = os.path.join(BASE_DIR, file_name)

    # Skip if output folder already exists
    if os.path.exists(output_dir):
        print(f"SKIPPED (already exists): {file_name}")
        continue

    print(f"PROCESSING: {file}")

    chapters = split_epub_by_chapter(epub_path)
    save_chapters(chapters, output_dir)

    print(f"DONE → {output_dir}\n")