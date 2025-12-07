# core/generate.py
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
import torch
import re
import os

# --- DEBUG SWITCH ---
DEBUG = True  # set False in production

# Model to use
MODEL_NAME = "google/flan-t5-small"

# Load once at import time (saves time across requests)
_tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
_model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_NAME)
_device = "cuda" if torch.cuda.is_available() else "cpu"
_model.to(_device)

# Helpers -------------------------------------------------------------------

def _clean_caption(text: str) -> str:
    """Trim, remove numbering/bullets, collapse whitespace."""
    if text is None:
        return ""
    s = text.strip()
    s = re.sub(r"^\s*[\-\•\u2022]?\s*\d+[\.\)]\s*", "", s)
    s = re.sub(r"^\s*[\-\•\u2022]\s*", "", s)
    s = s.strip(' "\'')
    s = re.sub(r"\s+", " ", s)
    return s.strip()

def _fallback_from_transcript(transcript: str, n: int):
    """Create simple fallback captions by extracting punchy phrases from transcript."""
    if not transcript:
        return [f"Video caption {i+1}" for i in range(n)]
    sentences = re.split(r'(?<=[.!?])\s+', transcript)
    cand = []
    for s in sentences:
        s = s.strip()
        if not s:
            continue
        if len(s) <= 120:
            cand.append(s)
        else:
            words = s.split()
            cand.append(" ".join(words[:12]) + ("…" if len(words) > 12 else ""))
        if len(cand) >= n:
            break
    if len(cand) < n:
        words = transcript.split()
        for i in range(n - len(cand)):
            start = (i * 15) % max(1, len(words))
            cand.append(" ".join(words[start:start+10])[:120])
    return [c.strip() for c in cand[:n]]

# Summarization --------------------------------------------------------------

def summarize_transcript(transcript: str, max_new_tokens: int = 64):
    """
    Create a very short summary (1-3 sentences) from the transcript.
    Returns the summary string.
    """
    if not transcript or not transcript.strip():
        return ""

    prompt = (
        "Summarize the following transcript in 2 short sentences (one or two lines). "
        "Be concise and capture the main hook or message. Use plain language.\n\nTranscript:\n"
        + transcript
    )
    # Truncate input to avoid token overflow
    inputs = _tokenizer(prompt, return_tensors="pt", truncation=True, max_length=768).to(_device)

    try:
        outputs = _model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,  # deterministic summary is preferable
            temperature=0.0,
            num_return_sequences=1,
        )
    except Exception as e:
        if DEBUG:
            print("Summarization generation failed:", e)
        return ""

    summary = _tokenizer.decode(outputs[0], skip_special_tokens=True).strip()
    if DEBUG:
        print("DEBUG SUMMARY:", repr(summary))
    return summary

# Caption generation ---------------------------------------------------------

def generate_from_summary(summary: str, n_options: int = 5, max_new_tokens: int = 64):
    """
    Generate caption options from a short summary. Returns list of captions.
    """
    if not summary or not summary.strip():
        return []

    prompt = (
        "You are a sharp social media copywriter. Given a short summary of a video, "
        "produce up to {n} short, catchy caption options suitable for platforms like YouTube and Instagram. "
        "Each caption must be one line, no more than 100 characters, and should be attention-grabbing. "
        "Output captions on separate lines with no extra commentary.\n\nSummary:\n".format(n=n_options)
        + summary
    )

    inputs = _tokenizer(prompt, return_tensors="pt", truncation=True, max_length=512).to(_device)

    try:
        outputs = _model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=True,
            temperature=0.7,
            top_p=0.9,
            top_k=40,
            num_return_sequences=1,
        )
    except Exception as e:
        if DEBUG:
            print("Caption generation failed:", e)
        return []

    raw = _tokenizer.decode(outputs[0], skip_special_tokens=True).strip()
    if DEBUG:
        print("DEBUG RAW CAPTION OUTPUT:", repr(raw))

    # parse output
    lines = re.split(r'[\r\n]+|\s*[\u2022\-\–\—]\s*', raw)
    parsed = []
    for line in lines:
        cl = _clean_caption(line)
        if cl:
            parsed.append(cl)
        if len(parsed) >= n_options:
            break

    # fallback: try numbered extraction
    if len(parsed) < n_options:
        numbered = re.findall(r'\d+\.\s*([^\n\r]+)', raw)
        for item in numbered:
            cl = _clean_caption(item)
            if cl and cl not in parsed:
                parsed.append(cl)
            if len(parsed) >= n_options:
                break

    return parsed

# Public API ---------------------------------------------------------------

def generate_captions(transcript: str, n_options: int = 5):
    """
    Full pipeline: summarize, generate captions from summary, robust fallbacks.
    Returns exactly n_options strings (may include fallback text).
    """
    # quick safety
    if not transcript or not transcript.strip():
        return _fallback_from_transcript(transcript, n_options)

    # 1) Summarize transcript into short hook
    summary = summarize_transcript(transcript, max_new_tokens=48)
    if not summary:
        # if summarization failed, reduce transcript dramatically to first 400 characters
        short = transcript.strip()[:400]
        if DEBUG:
            print("DEBUG: summary empty, using transcript head:", repr(short))
        summary = short

    # 2) Generate captions from the summary
    parsed = generate_from_summary(summary, n_options=n_options, max_new_tokens=64)

    # 3) If generator returned too few captions, attempt a second pass using the full transcript (shortened)
    if len(parsed) < n_options:
        if DEBUG:
            print("DEBUG: primary caption pass returned", len(parsed), "items — attempting secondary pass from transcript head")
        head = transcript.strip()[:1200]  # short head to avoid truncation
        secondary = generate_from_summary(head, n_options=n_options, max_new_tokens=64)
        # combine unique
        for p in secondary:
            if p not in parsed:
                parsed.append(p)
            if len(parsed) >= n_options:
                break

    # 4) Final fallback extraction from transcript (guarantee n_options)
    if len(parsed) < n_options:
        fallback = _fallback_from_transcript(transcript, n_options - len(parsed))
        parsed.extend(fallback)

    # Deduplicate & trim
    final = []
    seen = set()
    for p in parsed:
        p = p[:100].strip()
        if p and p not in seen:
            seen.add(p)
            final.append(p)
        if len(final) >= n_options:
            break

    # pad if needed
    while len(final) < n_options:
        final.append(f"Watch to find out ({len(final)+1})")

    if DEBUG:
        print("DEBUG FINAL CAPTIONS:", final)

    return final
