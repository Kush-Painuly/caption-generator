import whisper

def transcribe_audio(wav_path, model_name="small"):
    """
    Transcribes the provided WAV file using whisper.
    Returns the raw transcript string.
    """
    model = whisper.load_model(model_name)  # downlods weights for the first time
    # options: you can set task="transcribe" or task="translate" for translation
    result = model.transcribe(wav_path, verbose=False)
    text = result.get("text", " ").strip()
    return text