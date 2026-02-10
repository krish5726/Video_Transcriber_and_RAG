import os
import yt_dlp
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

class VideoProcessor:
    """Video processor using yt-dlp for download and conversion"""
    
    def __init__(self):
        self.ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': '%(title)s.%(ext)s',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'm4a',
                'preferredquality': '192'
            }],
            'postprocessor_args': ['-ac', '1', '-ar', '16000', '-movflags', '+faststart'],
            'prefer_ffmpeg': True,
            'quiet': True,
            'no_warnings': True,
            'noplaylist': True,

            # 🔥 CRITICAL ANTI-403 FIXES
            'force_ipv4': True,
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/121.0.0.0 Safari/537.36',
            'nocheckcertificate': True,
            'extractor_args': {
                'youtube': {
                    'player_client': ['android', 'web']
                }
            }
        }

    
    async def download_and_convert(self, url: str, output_dir: Path) -> tuple[str, str]:
        """
        Download video and convert to m4a format
        
        Args:
            url: Video URL
            output_dir: Output directory
            
        Returns:
            Tuple of (audio file path, video title)
        """
        try:
            # Create output directory
            output_dir.mkdir(exist_ok=True)
            
            # Generate unique filename
            import uuid
            unique_id = str(uuid.uuid4())[:8]
            output_template = str(output_dir / f"audio_{unique_id}.%(ext)s")
            
            # Update yt-dlp options
            ydl_opts = self.ydl_opts.copy()
            ydl_opts['outtmpl'] = output_template
            
            logger.info(f"Starting video download: {url}")
            
            # Execute in thread pool to avoid blocking event loop
            import asyncio
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # Get video info
                info = await asyncio.to_thread(ydl.extract_info, url, False)
                video_title = info.get('title', 'unknown')
                expected_duration = info.get('duration') or 0
                logger.info(f"Video title: {video_title}")
                
                # Download video
                await asyncio.to_thread(ydl.download, [url])
            
            # Find generated m4a file
            audio_file = str(output_dir / f"audio_{unique_id}.m4a")
            
            if not os.path.exists(audio_file):
                # If m4a doesn't exist, look for other audio formats
                for ext in ['webm', 'mp4', 'mp3', 'wav']:
                    potential_file = str(output_dir / f"audio_{unique_id}.{ext}")
                    if os.path.exists(potential_file):
                        audio_file = potential_file
                        break
                else:
                    raise Exception("Downloaded audio file not found")
            
            # Validate duration
            try:
                import subprocess, shlex
                probe_cmd = f"ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 {shlex.quote(audio_file)}"
                out = subprocess.check_output(probe_cmd, shell=True).decode().strip()
                actual_duration = float(out) if out else 0.0
            except Exception as _:
                actual_duration = 0.0
            
            # If duration mismatch is significant, try remuxing
            if expected_duration and actual_duration and abs(actual_duration - expected_duration) / expected_duration > 0.1:
                logger.warning(
                    f"Audio duration anomaly, expected {expected_duration}s, actual {actual_duration}s, attempting remux..."
                )
                try:
                    fixed_path = str(output_dir / f"audio_{unique_id}_fixed.m4a")
                    fix_cmd = f"ffmpeg -y -i {shlex.quote(audio_file)} -vn -c:a aac -b:a 160k -movflags +faststart {shlex.quote(fixed_path)}"
                    subprocess.check_call(fix_cmd, shell=True)
                    # Replace with fixed file
                    audio_file = fixed_path
                    # Re-probe
                    out2 = subprocess.check_output(probe_cmd.replace(shlex.quote(audio_file.rsplit('.',1)[0]+'.m4a'), shlex.quote(audio_file)), shell=True).decode().strip()
                    actual_duration2 = float(out2) if out2 else 0.0
                    logger.info(f"Remux complete, new duration ≈{actual_duration2:.2f}s")
                except Exception as e:
                    logger.error(f"Remux failed: {e}")
            
            logger.info(f"Audio file saved: {audio_file}")
            return audio_file, video_title
            
        except Exception as e:
            logger.error(f"Video download failed: {str(e)}")
            raise Exception(f"Video download failed: {str(e)}")
    
    def get_video_info(self, url: str) -> dict:
        """
        Get video information
        
        Args:
            url: Video URL
            
        Returns:
            Video info dictionary
        """
        try:
            with yt_dlp.YoutubeDL({'quiet': True}) as ydl:
                info = ydl.extract_info(url, download=False)
                return {
                    'title': info.get('title', ''),
                    'duration': info.get('duration', 0),
                    'uploader': info.get('uploader', ''),
                    'upload_date': info.get('upload_date', ''),
                    'description': info.get('description', ''),
                    'view_count': info.get('view_count', 0),
                }
        except Exception as e:
            logger.error(f"Failed to get video info: {str(e)}")
            raise Exception(f"Failed to get video info: {str(e)}")
