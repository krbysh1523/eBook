#pip install --upgrade pip
#pip install torch transformers sentencepiece accelerate
#
#
#git lfs install
#git clone https://huggingface.co/facebook/nllb-200-distilled-600M
#
#pip install ebooklib beautifulsoup4 lxml tqdm



import os
import re
import copy
import torch
from ebooklib import epub
from bs4 import BeautifulSoup, NavigableString, ProcessingInstruction
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
from tqdm import tqdm

# =====================================================
# CONFIG
# =====================================================
MODEL_PATH = "models/nllb-200-distilled-600M"
SRC_LANG = "eng_Latn"
TGT_LANG = "kor_Hang"

SAVE_EVERY_N_LINES = 25
TRANSLATED_ATTR = "data-translated"
TRANSLATED_VALUE = "nllb"

device = "cuda" if torch.cuda.is_available() else "cpu"

# =====================================================
# LOAD MODEL ONCE
# =====================================================
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
model = AutoModelForSeq2SeqLM.from_pretrained(
    MODEL_PATH, local_files_only=True
).to(device)
model.eval()

# =====================================================
# TEXT CLEANUP
# =====================================================
OCEANOF_PDF_PATTERN = re.compile(
    r"(?:©?\s*)?(?:www\.)?oceanofpdf\.com",
    re.IGNORECASE
)

XML_DECL_PATTERN = re.compile(
    r"<\?xml[^>]*\?>",
    re.IGNORECASE
)

def clean_text(text: str) -> str:
    text = OCEANOF_PDF_PATTERN.sub("", text)
    text = re.sub(r"\s{2,}", " ", text).strip()
    return text

# =====================================================
# TRANSLATION
# =====================================================
def translate_text(text: str) -> str:
    tokenizer.src_lang = SRC_LANG
    inputs = tokenizer(
        text, return_tensors="pt", truncation=True, max_length=512
    ).to(device)

    with torch.no_grad():
        output = model.generate(
            **inputs,
            forced_bos_token_id=tokenizer.convert_tokens_to_ids(TGT_LANG),
            max_length=512
        )

    return tokenizer.batch_decode(output, skip_special_tokens=True)[0]

# =====================================================
# EPUB PROCESSING
# =====================================================
def sanitize_xml(soup: BeautifulSoup):
    """Remove XML declarations from DOM completely."""

    # Remove processing instructions
    for pi in soup.find_all(string=lambda x: isinstance(x, ProcessingInstruction)):
        pi.extract()

    # Remove stray XML declaration text
    for text_node in soup.find_all(string=True):
        if XML_DECL_PATTERN.search(text_node):
            text_node.extract()

def translate_epub(epub_path: str):
    print(f"\n📘 Processing: {epub_path}")
    output_path = epub_path.replace(".epub", " (Korean).epub")

    book = epub.read_epub(epub_path)
    new_book = copy.deepcopy(book)

    text_nodes = []

    for item in new_book.get_items():
        if not isinstance(item, epub.EpubHtml):
            continue

        soup = BeautifulSoup(item.content, "lxml")

        # ✅ CRITICAL FIX
        sanitize_xml(soup)

        for node in soup.find_all(string=True):
            if not node.strip():
                continue

            parent = node.parent
            if not parent or parent.name in ("script", "style"):
                continue

            if parent.has_attr(TRANSLATED_ATTR):
                continue

            text_nodes.append((node, parent, soup, item))

    print(f"🔍 Remaining segments: {len(text_nodes)}")
    translated = 0

    for node, parent, soup, item in tqdm(
        text_nodes, desc="Translating", unit="line"
    ):
        try:
            cleaned = clean_text(node.strip())
            if not cleaned:
                node.extract()
            else:
                translated_text = translate_text(cleaned)
                node.replace_with(NavigableString(translated_text))
                parent[TRANSLATED_ATTR] = TRANSLATED_VALUE

            item.content = soup.decode(formatter="html").encode("utf-8")
            translated += 1

            if translated % SAVE_EVERY_N_LINES == 0:
                epub.write_epub(output_path, new_book)

        except KeyboardInterrupt:
            print("\n⛔ Interrupted — saving progress…")
            epub.write_epub(output_path, new_book)
            raise

        except Exception:
            continue

    epub.write_epub(output_path, new_book)
    print(f"✅ Saved: {output_path}")

# =====================================================
# MAIN
# =====================================================
if __name__ == "__main__":
    for fname in os.listdir("."):
        if fname.lower().endswith(".epub") and "(korean)" not in fname.lower():
            translate_epub(fname)