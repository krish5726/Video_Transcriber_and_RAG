#!/usr/bin/env python3
"""AI Video Transcriber startup script"""

import os
import sys
import subprocess
from pathlib import Path

def check_dependencies():
    """Check if dependencies are installed"""
    required_packages = {
        "fastapi": "fastapi",
        "uvicorn": "uvicorn", 
        "yt-dlp": "yt_dlp",
        "faster-whisper": "faster_whisper",
        "requests": "requests"
    }
    
    missing_packages = []
    for display_name, import_name in required_packages.items():
        try:
            __import__(import_name)
        except ImportError:
            missing_packages.append(display_name)
    
    if missing_packages:
        print("❌ Missing dependencies:")
        for package in missing_packages:
            print(f"   - {package}")
        print("\nPlease install dependencies:")
        print("pip install -r requirements.txt")
        return False
    
    print("✅ All dependencies installed")
    return True

def check_ffmpeg():
    """Check if FFmpeg is installed"""
    try:
        subprocess.run(["ffmpeg", "-version"], 
                      stdout=subprocess.DEVNULL, 
                      stderr=subprocess.DEVNULL, 
                      check=True)
        print("✅ FFmpeg installed")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ FFmpeg not found")
        print("Please install FFmpeg:")
        print("  macOS: brew install ffmpeg")
        print("  Ubuntu: sudo apt install ffmpeg")
        print("  Windows: Download from https://ffmpeg.org/download.html")
        return False

def setup_environment():
    """Setup environment variables"""
    print("✅ Using Hugging Face Inference API (cloud-based)")
    
    # Check for HF token
    if os.getenv("HUGGINGFACE_API_TOKEN"):
        print("✅ Hugging Face API token found (higher rate limits)")
    else:
        print("ℹ️  No HF token set (using free tier with limits)")
        print("   To increase limits, get a free token from:")
        print("   https://huggingface.co/settings/tokens")
        print("   Then add to .env: HUGGINGFACE_API_TOKEN=hf_xxx")
    
    # Set default configurations
    if not os.getenv("WHISPER_MODEL_SIZE"):
        os.environ["WHISPER_MODEL_SIZE"] = "base"
    
    print("🔑 No local model downloads required!")
    return True

def main():
    """Main function"""
    production_mode = "--prod" in sys.argv or os.getenv("PRODUCTION_MODE") == "true"
    
    print("🚀 AI Video Transcriber Startup Check")
    if production_mode:
        print("🔒 Production mode - hot reload disabled")
    else:
        print("🔧 Development mode - hot reload enabled")
    print("=" * 50)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Check FFmpeg
    if not check_ffmpeg():
        print("⚠️  FFmpeg not installed, may affect some video formats")
    
    # Setup environment
    setup_environment()
    
    print("\n🎉 Startup check complete!")
    print("=" * 50)
    
    # Start server
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8000))
    
    print(f"\n🌐 Starting server...")
    print(f"   Address: http://localhost:{port}")
    print(f"   Press Ctrl+C to stop")
    print("=" * 50)
    
    try:
        backend_dir = Path(__file__).parent / "backend"
        os.chdir(backend_dir)
        
        cmd = [
            sys.executable, "-m", "uvicorn", "main:app",
            "--host", host,
            "--port", str(port)
        ]
        
        if not production_mode:
            cmd.append("--reload")
        
        subprocess.run(cmd)
        
    except KeyboardInterrupt:
        print("\n\n👋 Service stopped")
    except Exception as e:
        print(f"\n❌ Startup failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
