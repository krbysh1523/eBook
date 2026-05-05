import os
import re
from ebooklib import epub

BASE_DIR = os.getcwd()
TARGET_KEYWORD = "(korean)"

# Regex patterns for chapter detection
CHAPTER_PATTERNS = [
    r'^\s*chapter\s+\d+.*$',
    r'^\s*chapter\s+[a-z]+.*$',
    r'^\s*제\s*\d+\s*장.*$',
    r'^[A-Z][A-Z\s\d\-:]{5,}$'
]


def is_chapter_heading(line):
    for pattern in CHAPTER_PATTERNS:
        if re.match(pattern, line.strip(), re.IGNORECASE):
            return True
    return False


def build_epub_from_folder(folder_path):
    folder_name = os.path.basename(folder_path)
    epub_filename = f"{folder_name}.epub"

    book = epub.EpubBook()
    book.set_identifier(folder_name)
    book.set_title(folder_name.replace("(Korean)", "").strip())
    book.set_language("ko")
    book.add_author("AI Translation")

    txt_files = sorted(
        f for f in os.listdir(folder_path)
        if f.lower().endswith(".txt")
    )

    if not txt_files:
        print(f"Skipping '{folder_name}' (no txt files)")
        return

    merged_html = ""
    current_chapter = None

    for txt_file in txt_files:
        txt_path = os.path.join(folder_path, txt_file)

        with open(txt_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if is_chapter_heading(line):
                    if current_chapter:
                        merged_html += "</p>"
                    current_chapter = line.strip()
                    merged_html += f"<h2>{current_chapter}</h2><p>"
                else:
                    clean_line = line.rstrip()
                    if clean_line:
                        merged_html += clean_line + "<br/>"

    merged_html = f"""
    <html>
    <head>
        <title>{folder_name}</title>
    </head>
    <body>
        {merged_html}
    </body>
    </html>
    """

    chapter = epub.EpubHtml(
        title="Content",
        file_name="content.xhtml",
        content=merged_html
    )

    book.add_item(chapter)
    book.spine = ["nav", chapter]
    book.toc = [chapter]

    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())

    epub.write_epub(epub_filename, book)
    print(f"Created EPUB: {epub_filename}")


def main():
    for item in os.listdir(BASE_DIR):
        folder_path = os.path.join(BASE_DIR, item)

        if not os.path.isdir(folder_path):
            continue

        if TARGET_KEYWORD not in item.lower():
            continue

        build_epub_from_folder(folder_path)


if __name__ == "__main__":
    main()