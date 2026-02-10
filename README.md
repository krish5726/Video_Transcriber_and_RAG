# AI Video Transcriber - API-Only Version

> ✨ **No model downloads required!** Uses Hugging Face Inference API for cloud-based processing.

## Features

- 🎥 Download and transcribe videos from YouTube, TikTok, Bilibili, etc.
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

**Installation size:** ~50 MB (no AI models downloaded!)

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
- **Translation**: Disabled (to avoid API costs)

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
└── .env.example           # Environment template
```

## Troubleshooting

### "Model is loading" message

This is normal on the first request. The HF API needs to load the model into memory. Wait 20-30 seconds and it will complete.

### Rate limit exceeded

**Solutions:**
1. Get a free HF token (30,000 requests/month)
2. Wait for the limit to reset (daily/monthly)
3. Use a different API service (see alternatives below)

### FFmpeg not found

Install FFmpeg:
- **macOS**: `brew install ffmpeg`
- **Ubuntu**: `sudo apt install ffmpeg`
- **Windows**: Download from https://ffmpeg.org/download.html

## Alternatives

If you need more requests or better performance:

### 1. Groq (Recommended for heavy use)
- **Free**: 14,400 requests/day
- **Faster**: ~1 second per summary
- **Better quality**: Uses Llama 3
- Setup: See `COMPARISON.md`

### 2. Together.ai
- **$25 free credits** (~125,000 requests)
- **Great quality**: Llama 3, Mixtral
- Setup: See `COMPARISON.md`

### 3. Local Models
- **Unlimited**: No rate limits
- **Offline**: Works without internet
- **Storage**: Requires ~2GB disk space
- Setup: Change `requirements.txt` to include `transformers` and `torch`

## Performance

| Metric | Value |
|--------|-------|
| Video Download | 30s - 2min |
| Transcription | 1-5min |
| Summarization (first) | 20-30s |
| Summarization (after) | 3-5s |
| Total (5min video) | ~3-7min |


