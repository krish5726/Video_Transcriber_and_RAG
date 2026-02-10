# AI Video Transcriber - API-Only Version

> ✨ **No model downloads required!** Uses Hugging Face Inference API for cloud-based processing.

## Features

- 🎥 Download and transcribe videos from YouTube, TikTok, Instagram, etc.
- 🗣️ Automatic speech-to-text using Whisper
- 📝 AI-powered summarization using Hugging Face API
- 🌐 Multi-language support
- 💾 Zero local storage for AI models
- 🆓 Free tier available (no credit card required)

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```


### 2. Optional: Get Hugging Face Token

For higher rate limits (30,000 requests/month instead of ~100/day):

1. Visit https://huggingface.co/settings/tokens
2. Create a new token (read access)
3. Create `.env` file:

```bash
HUGGINGFACE_API_TOKEN=hf_your_token_here
```

### 3. Run

```bash
python start.py
```

### 4. Open Browser

Navigate to: http://localhost:8000

## How It Works

### Architecture

```
User → FastAPI Backend → HF Inference API → Response
         ↓
    Whisper (local)
```

- **Video Download**: yt-dlp
- **Transcription**: Faster-Whisper (runs locally, ~500MB)
- **Summarization**: Hugging Face API (cloud, no download)


### API Usage

**Free Tier:**
- Without token: ~100 requests/day
- With token: 30,000 requests/month
- First request: ~20 seconds (model loading)
- Subsequent: ~3-5 seconds

## Configuration

### Environment Variables (.env)

```bash
# Optional: HF API token for higher limits
HUGGINGFACE_API_TOKEN=hf_xxx

# Server settings
HOST=0.0.0.0
PORT=8000

# Whisper model (tiny, base, small, medium, large)
WHISPER_MODEL_SIZE=base
```

## Usage Tips

### First Request

The first summarization request will take ~20 seconds while Hugging Face loads the model on their servers. This is normal! Subsequent requests are much faster.

### Rate Limits

**Without Token:**
- ~100 requests per day
- Good for testing

**With Free Token:**
- 30,000 requests per month
- ~1,000 requests per day
- Perfect for personal use

### Supported Platforms

- YouTube
- TikTok
- Instagram
- And 1000+ more (via yt-dlp)

## Project Structure

```
Video_Transcriber/
├── backend/
│   ├── main.py              # FastAPI server
│   ├── summarizer.py        # HF API summarization
│   ├── transcriber.py       # Whisper transcription
│   ├── translator.py        # Translation (disabled)
│   └── video_processor.py   # Video download
├── static/
│   ├── index.html          # Web interface
│   └── app.js              # Frontend logic
├── requirements.txt        # Python dependencies
├── start.py               # Startup script
└── .env                   # Environment template
```

## Troubleshooting

### FFmpeg not found

Install FFmpeg:
- **macOS**: `brew install ffmpeg`
- **Ubuntu**: `sudo apt install ffmpeg`
- **Windows**: Download from https://ffmpeg.org/download.html



