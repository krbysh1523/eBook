"""
EPUB splitter for translation
- Option to output ONE file (no split)
- Or split by chapter, then by word limit
"""

# ========== REQUIREMENTS ==========
# pip install ebooklib beautifulsoup4

import os
import re
from ebooklib import epub, ITEM_DOCUMENT
from bs4 import BeautifulSoup


# ================= USER SETTINGS =================

MAX_WORDS = 1100

# True  → output ONE combined text file (no splitting at all)
# False → split by chapter, then split further if > MAX_WORDS
NO_SPLIT_SINGLE_FILE = False

REMOVE_TEXT = "OceanofPDF.com"

# Directory containing EPUB files
BASE_DIR = "."

# =================================================


def clean_text(text: str) -> str:
    """Clean unwanted text and normalize spacing."""
    text = text.replace(REMOVE_TEXT, "")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def split_by_word_limit(text: str, max_words: int):
    """
    Split text into chunks <= max_words,
    preferring sentence boundaries.
    """
    sentences = re.split(r"(?<=[.!?])\s+", text)
    chunks = []

    current_chunk = []
    current_count = 0

    for sentence in sentences:
        words = sentence.split()
        if current_count + len(words) > max_words:
            chunks.append(" ".join(current_chunk))
            current_chunk = words
            current_count = len(words)
        else:
            current_chunk.extend(words)
            current_count += len(words)

    if current_chunk:
        chunks.append(" ".join(current_chunk))

    return chunks


def extract_chapters(epub_path: str):
    """Extract readable chapters from EPUB."""
    book = epub.read_epub(epub_path)
    chapters = []

    for item in book.get_items():
        if item.get_type() == ITEM_DOCUMENT:
            soup = BeautifulSoup(item.get_content(), "html.parser")
            text = soup.get_text(separator=" ")
            text = clean_text(text)

            # Ignore very small items (TOC, nav, etc.)
            if len(text.split()) > 50:
                chapters.append(text)

    return chapters


def save_chapters(chapters, output_dir, source_name):
    os.makedirs(output_dir, exist_ok=True)

    # ===============================
    # OPTION 1: SINGLE FILE OUTPUT
    # ===============================
    if NO_SPLIT_SINGLE_FILE:
        merged = "\n\n".join(chapters)
        filename = f"{source_name}_FULL.txt"

        with open(os.path.join(output_dir, filename), "w", encoding="utf-8") as f:
            f.write(merged)

        print(f"✅ Saved single file: {filename}")
        return

    # ==========================================
    # OPTION 2: CHAPTER + WORD-LIMIT SPLITTING
    # ==========================================
    for idx, chapter_text in enumerate(chapters, start=1):
        word_count = len(chapter_text.split())

        if word_count <= MAX_WORDS:
            filename = f"Chapter_{idx:02d}.txt"
            with open(os.path.join(output_dir, filename), "w", encoding="utf-8") as f:
                f.write(chapter_text)

        else:
            parts = split_by_word_limit(chapter_text, MAX_WORDS)
            for part_idx, part_text in enumerate(parts, start=1):
                filename = f"Chapter_{idx:02d}_part_{part_idx}.txt"
                with open(os.path.join(output_dir, filename), "w", encoding="utf-8") as f:
                    f.write(part_text)

    print(f"✅ Saved split chapters to: {output_dir}")


# =========================
# MAIN EXECUTION
# =========================

def main():
    for file in os.listdir(BASE_DIR):
        if not file.lower().endswith(".epub"):
            continue

        epub_path = os.path.join(BASE_DIR, file)
        source_name = os.path.splitext(file)[0]
        output_dir = source_name

        print(f"\n📘 Processing: {file}")

        chapters = extract_chapters(epub_path)
        if not chapters:
            print("⚠️ No chapters found. Skipping.")
            continue

        save_chapters(chapters, output_dir, source_name)


if __name__ == "__main__":
    main()