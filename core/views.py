from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from .helpers import download_youtube_audio
from .transcribe import transcribe_audio
from .generate import generate_captions
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_POST
import math
import json


@csrf_exempt
def index(request):
    return render(request, "index.html")

@csrf_exempt
def generate(request):
    if request.method == 'POST':
        youtube_url = request.POST.get("youtube_url")
        try:
            wav = download_youtube_audio(youtube_url)
            transcript = transcribe_audio(wav, model_name='small')
            captions = generate_captions(transcript, n_options=5)

            # DEBUG: log captions to server console (exact representation)
            print("DEBUG (views) - captions repr:", repr(captions))
            try:
                # also print JSON for easy copy/paste
                print("DEBUG (views) - captions json:", json.dumps(captions, ensure_ascii=False))
            except Exception:
                pass

            context = {
                "youtube_url": youtube_url,
                "transcript": transcript,
                "captions": captions,
            }

            return render(request, "results.html", context)
        except Exception as e:
            return render(request, "index.html", {"error": str(e)})
    return render(request, "index.html")


@require_POST
def download_srt(request):
    """
    Accepts JSON: { "captions": [...], "transcript": "..." }
    If you have precise timestamps from Whisper (segments), send them instead:
      { "segments": [{ "start": 0.0, "end": 3.2, "text": "..." }, ...] }
    This view will prefer segments if present; otherwise it will create an evenly-spaced SRT.
    """
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception as e:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    captions = payload.get("captions") or []
    transcript = payload.get("transcript", "") or ""
    segments = payload.get("segments") or None

    # If segments provided (list of dicts with start/end/text), use them to build SRT
    srt_items = []

    def format_time(t):
        # t is seconds (float). Convert to 'HH:MM:SS,ms'
        h = int(t // 3600)
        m = int((t % 3600) // 60)
        s = int(t % 60)
        ms = int((t - int(t)) * 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    if segments and isinstance(segments, list) and len(segments) > 0:
        for i, seg in enumerate(segments, start=1):
            start = float(seg.get("start", 0.0))
            end = float(seg.get("end", start + 3.0))
            text = seg.get("text", "").strip()
            srt_items.append((i, start, end, text))
    else:
        # fallback: create even spacing across captions
        # estimate total duration from transcript length: assume 150 words/minute => wpm=150
        words = transcript.split()
        wpm = 150.0
        total_minutes_est = max(0.5, len(words) / wpm)  # at least 0.5 minutes
        total_seconds = total_minutes_est * 60.0
        n = max(1, len(captions))
        # allocate equal-length segments
        seg_dur = total_seconds / n
        for i, cap in enumerate(captions, start=1):
            start = (i - 1) * seg_dur
            end = start + seg_dur
            srt_items.append((i, start, end, cap.strip()))

    # Build SRT content
    srt_lines = []
    for idx, start, end, text in srt_items:
        srt_lines.append(str(idx))
        srt_lines.append(f"{format_time(start)} --> {format_time(end)}")
        srt_lines.append(text)
        srt_lines.append("")  # blank line

    srt_content = "\n".join(srt_lines).strip() + "\n"

    response = HttpResponse(srt_content, content_type="text/plain; charset=utf-8")
    response['Content-Disposition'] = 'attachment; filename="captions.srt"'
    return response