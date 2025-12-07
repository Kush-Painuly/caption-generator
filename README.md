# 🎬 Auto YouTube Caption Generator

Generate clean, catchy captions automatically from any YouTube video — using Whisper for transcription + FLAN-T5 for caption creation.

---

## 🚀 Features

* 🧠 **Automatic YouTube transcript extraction** using `yt-dlp`
* 🎤 **AI transcription** powered by OpenAI Whisper (local inference)
* ✍️ **AI caption generation** using FLAN-T5 (`google/flan-t5-small`)
* 🎨 **Beautiful, responsive UI**
* ⚡ Fast local processing
* 🛠️ Built with **Python + Django**

---

## 🏗️ Project Structure

```
YT-Caps/
│
├── core/
│   ├── generate.py        # Caption generation logic (FLAN-T5)
│   ├── whisper_utils.py   # Whisper-based transcription
│   ├── views.py           # Django views
│   ├── urls.py
│   ├── templates/
│   │   ├── index.html     # Main input page
│   │   └── results.html   # Output results page
│
├── manage.py
├── requirements.txt
└── README.md
```

---

## 🛠️ Installation

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
cd YOUR_REPO_NAME
```

### 2. Create & activate a virtual environment

```bash
python -m venv env
env\Scripts\activate    # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Install FFmpeg (required for Whisper)

Download from:
[https://www.gyan.dev/ffmpeg/builds/](https://www.gyan.dev/ffmpeg/builds/)

After downloading:

* Extract the `.zip`
* Copy the `bin` folder path
* Add it to **Environment Variables → PATH**

### 5. Run the Django server

```bash
python manage.py runserver
```

Then visit:
[http://127.0.0.1:8000/](http://127.0.0.1:8000/)

---

## 🎯 How It Works (Pipeline)

1. User enters **YouTube URL**
2. Backend uses **yt-dlp** to fetch audio
3. **Whisper (tiny/base)** transcribes the audio
4. Transcript is passed to **FLAN-T5** to generate catchy captions
5. Results are rendered cleanly on the final page

---

## 🖼️ Screenshots

*(Add when deployed or finished)*

---

## 📦 Requirements

* Python 3.9+
* Django 5+
* FFmpeg
* PyTorch
* Transformers
* Whisper
* yt-dlp

---

## ⚠️ Troubleshooting

### “HTTP Error 400” when downloading YouTube audio

Install latest yt-dlp:

```bash
pip install -U yt-dlp
```

### Whisper slow?

Use a smaller model:

```python
model = whisper.load_model("tiny")
```

### Captions empty?

Use debug mode:
See server console for **DEBUG RAW CAPTION OUTPUT**.

---

## 🧑‍💻 Contributing

PRs are welcome — feel free to improve prompts, UI, or add new models!

---

## 📄 License

MIT License © 2025 YOUR NAME

---

## ⭐ Support

If you find this useful, please star ⭐ the repo!
