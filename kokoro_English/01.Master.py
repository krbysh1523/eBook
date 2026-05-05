# python -m venv venv

# Install below
# python -m pip install numpy
# python -m pip install soundfile
# python -m pip install tqdm
# python -m pip install kokoro_onnx

# venv\Scripts\activate
# python .\01.Master.py

import os
import re
import numpy as np
import soundfile as sf
from tqdm import tqdm
from kokoro_onnx import Kokoro

import subprocess
from pathlib import Path

# =========================
# OPTIONAL CPU OPTIMIZATION
# =========================
os.environ["OMP_NUM_THREADS"] = "8"
os.environ["MKL_NUM_THREADS"] = "8"

# =========================
# 🇺🇸 AMERICAN FEMALE VOICES
# =========================
# af_alloy → Neutral, balanced American female voice.
# Good default voice; clean tone, steady pacing, natural narration.

# VOICE = "af_aoede"
# af_aoede → Soft, melodic American female voice.
# Gentle delivery, slightly lyrical flow; works well for calm storytelling.

# VOICE = "af_bella"
# af_bella → Warm, friendly American female voice.
# Excellent for audiobooks, conversational narration, and fiction.

# VOICE = "af_jessica"
# af_jessica → Clear and professional American female voice.
# Well-suited for instructional content, tutorials, or corporate narration.

# VOICE = "af_kore"
# af_kore → Controlled, slightly reserved American female voice.
# Neutral personality; good for long-form informational reading.

# VOICE = "af_nicole"
# af_nicole → Smooth, confident American female voice.
# Very popular for audiobooks; consistent tone over long chapters.

# VOICE = "af_nova"
# af_nova → Bright and modern American female voice.
# Energetic but not exaggerated; good for contemporary content.

# VOICE = "af_river"
# af_river → Relaxed, flowing American female voice.
# Natural pacing; good for reflective or narrative-driven text.

# VOICE = "af_sarah"
# af_sarah → Calm, articulate American female narrator voice.
# One of the best choices for audiobooks and long story narration.

# VOICE = "af_sky"
# af_sky → Light, crisp American female voice.
# Works well for educational content and clear explanatory speech.


# =======================
# 🇺🇸 AMERICAN MALE VOICES
# =======================

# VOICE = "am_adam"
# am_adam → Neutral, professional American male voice.
# Safe default choice; excellent clarity and steady delivery.

# VOICE = "am_echo"
# am_echo → Expressive American male voice with character.
# Strong storytelling feel; good for fiction and dramatic reading.

# VOICE = "am_eric"
# am_eric → Friendly, conversational American male voice.
# Natural dialogue tone; suitable for casual narration.

# VOICE = "am_fenrir"
# am_fenrir → Deep, authoritative American male voice.
# Excellent for epic storytelling, fantasy, or dramatic prose.

# VOICE = "am_liam"
# am_liam → Young, clean American male voice.
# Good energy without sounding forced; solid for modern content.

# VOICE = "am_michael"
# am_michael → Rich, smooth American male narrator voice.
# One of the best male voices for audiobooks and long chapters.

# VOICE = "am_onyx"
# am_onyx → Darker, slightly more dramatic American male voice.
# Works well for suspense, serious nonfiction, or intense narration.

# VOICE = "am_puck"
# am_puck → Lively, expressive American male voice.
# More animated; good for character dialogue or lighter fiction.
# =========================
VOICE = "af_bella"
PAUSE_SECONDS = 1.0

# =========================
# PATH SETUP
# =========================
BASE_DIR = Path(__file__).resolve().parent
INPUT_DIR = BASE_DIR / "01_input_text"
OUTPUT_DIR = BASE_DIR / "02_output_audio"
MODEL_PATH = BASE_DIR / "kokoro-v1.0.fp16.onnx"
VOICES_PATH = BASE_DIR / "voices-v1.0.bin"


os.makedirs(OUTPUT_DIR, exist_ok=True)

## =========================
## LOAD TXT FILES (RECURSIVE)
## =========================

txt_files = sorted(INPUT_DIR.rglob("*.txt"))

if not txt_files:
    raise FileNotFoundError("❌ No .txt files found in 01_input_text")

print(f"📄 Found {len(txt_files)} files (recursive)")

# =========================
# INIT KOKORO (ONCE)
# =========================
tts = Kokoro(
    model_path=MODEL_PATH,
    voices_path=VOICES_PATH,
)

def split_long_text(text, max_chars=250):
    chunks = []
    while len(text) > max_chars:
        split_at = text.rfind(" ", 0, max_chars)
        if split_at == -1:
            split_at = max_chars
        chunks.append(text[:split_at].strip())
        text = text[split_at:].strip()
    if text:
        chunks.append(text)
    return chunks

# =========================
# TTS WITH PAUSES + SENTENCE PROGRESS
# =========================
def synthesize_with_pauses(
    tts,
    text,
    voice,
    pause_seconds=0.4,
    desc="",
    max_chars=250
):
    """
    Safely synthesize long text by splitting into sentences and
    further chunking long sentences to avoid Kokoro token limits.
    """

    def split_long_text(text, max_chars):
        """Split long text into chunks under max_chars."""
        chunks = []
        while len(text) > max_chars:
            split_at = text.rfind(" ", 0, max_chars)
            if split_at == -1:
                split_at = max_chars
            chunks.append(text[:split_at].strip())
            text = text[split_at:].strip()
        if text:
            chunks.append(text)
        return chunks

    # Initial sentence split
    sentences = re.split(r'(?<=[.!?])\s+', text)

    audio_chunks = []
    sample_rate = None

    for sentence in tqdm(
        sentences,
        desc=desc,
        leave=False,
        unit="sentence"
    ):
        sentence = sentence.strip()
        if not sentence:
            continue

        # Split long sentences into safe chunks
        sub_sentences = split_long_text(sentence, max_chars)

        for sub in sub_sentences:
            audio, sr = tts.create(text=sub, voice=voice)

            if isinstance(audio, list):
                audio = np.concatenate(audio)

            if sample_rate is None:
                sample_rate = sr

            audio_chunks.append(audio)

        # Pause after each sentence
        silence = np.zeros(
            int(sample_rate * pause_seconds),
            dtype=np.float32
        )
        audio_chunks.append(silence)

    if not audio_chunks:
        return np.array([], dtype=np.float32), sample_rate

    return np.concatenate(audio_chunks), sample_rate


## =========================
## PROCESS FILES (PRESERVE FOLDER STRUCTURE)
## =========================

for txt_path in tqdm(txt_files, desc="📁 Processing files", unit="file"):
    # Relative path from INPUT_DIR
    rel_path = txt_path.relative_to(INPUT_DIR)

    # Create matching output directory
    output_dir = OUTPUT_DIR / rel_path.parent
    output_dir.mkdir(parents=True, exist_ok=True)

    # Output file path
    output_wav = output_dir / f"{txt_path.stem}.wav"

    with open(txt_path, "r", encoding="utf-8") as f:
        text = f.read().strip()

    audio, sample_rate = synthesize_with_pauses(
        tts=tts,
        text=text,
        voice=VOICE,
        pause_seconds=PAUSE_SECONDS,
        desc=f"🎙️ {rel_path}"
    )

    sf.write(output_wav, audio, sample_rate)

print("🎉 All files processed!")

# Convert to mp3
for wav_file in OUTPUT_DIR.rglob("*.wav"):
    mp3_file = wav_file.with_suffix(".mp3")

    if mp3_file.exists():
        print(f"Skipping (already exists): {mp3_file}")
        continue

    print(f"Converting: {wav_file} -> {mp3_file}")

    subprocess.run(
        [
            "ffmpeg",
            "-y",                  # overwrite if needed
            "-i", str(wav_file),
            "-codec:a", "libmp3lame",
            "-qscale:a", "2",      # high-quality VBR
            str(mp3_file)
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.STDOUT,
        check=True
    )

print("Conversion complete.")
