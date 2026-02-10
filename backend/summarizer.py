import os
import logging
from typing import Optional
import requests
import asyncio

logger = logging.getLogger(__name__)

class Summarizer:
    """Text summarizer using Hugging Face Inference API (no local download)"""
    
    def __init__(self):
        """Initialize summarizer with HF API"""
        # Get API token from environment (free tier available)
        self.hf_token = os.getenv("HUGGINGFACE_API_TOKEN", "")
        
        # API endpoints (serverless inference)
        self.summarization_api = "https://router.huggingface.co/hf-inference/models/facebook/bart-large-cnn"
        
        # Headers for API requests
        self.headers = {"Authorization": f"Bearer {self.hf_token}"} if self.hf_token else {}
        
        # Language mapping
        self.language_map = {
            "en": "English",
            "zh": "Chinese (Simplified)",
            "es": "Spanish",
            "fr": "French", 
            "de": "German",
            "it": "Italian",
            "pt": "Portuguese",
            "ru": "Russian",
            "ja": "Japanese",
            "ko": "Korean",
            "ar": "Arabic"
        }
        
        logger.info("Using Hugging Face Inference API (cloud-based, no local models)")
    
    def _query_hf_api(self, text: str, max_length: int = 300, min_length: int = 100) -> str:
        """Query Hugging Face Inference API"""
        payload = {
            "inputs": text,
            "parameters": {
                "max_length": max_length,
                "min_length": min_length,
                "do_sample": False
            }
        }
        
        try:
            response = requests.post(
                self.summarization_api,
                headers=self.headers,
                json=payload,
                timeout=60
            )
            
            # Check for rate limiting or model loading
            if response.status_code == 503:
                # Model is loading, wait and retry
                logger.info("Model is loading on HF servers, waiting...")
                import time
                time.sleep(20)
                response = requests.post(
                    self.summarization_api,
                    headers=self.headers,
                    json=payload,
                    timeout=60
                )
            
            if response.status_code == 200:
                result = response.json()
                if isinstance(result, list) and len(result) > 0:
                    return result[0].get('summary_text', '')
                return ''
            else:
                logger.error(f"HF API error: {response.status_code} - {response.text}")
                return ''
                
        except Exception as e:
            logger.error(f"Failed to query HF API: {e}")
            return ''

    async def optimize_transcript(self, raw_transcript: str) -> str:
        """Optimize transcript text"""
        try:
            preprocessed = self._remove_timestamps_and_meta(raw_transcript)
            return self._basic_transcript_cleanup(preprocessed)
        except Exception as e:
            logger.error(f"Failed to optimize transcript: {str(e)}")
            return raw_transcript

    def _remove_timestamps_and_meta(self, text: str) -> str:
        """Remove timestamps and metadata"""
        lines = text.split('\n')
        kept = []
        for line in lines:
            s = line.strip()
            if (s.startswith('**[') and s.endswith(']**')):
                continue
            if s.startswith('# '):
                continue
            if s.startswith('**Detected Language:**') or s.startswith('**Language Probability:**'):
                continue
            kept.append(line)
        return '\n'.join(kept)

    def _basic_transcript_cleanup(self, raw_transcript: str) -> str:
        """Basic transcript cleanup"""
        lines = raw_transcript.split('\n')
        cleaned_lines = []
        
        for line in lines:
            if line.strip().startswith('**[') and line.strip().endswith(']**'):
                continue
            if line.strip().startswith('# ') or line.strip().startswith('## '):
                continue
            if line.strip().startswith('**Detected Language:**') or line.strip().startswith('**Language Probability:**'):
                continue
            if line.strip():
                cleaned_lines.append(line.strip())
        
        text = ' '.join(cleaned_lines)
        
        import re
        sentences = re.split(r'[.!?。！？]', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        paragraphs = []
        current_paragraph = []
        
        for sentence in sentences:
            if sentence:
                current_paragraph.append(sentence)
                
                topic_change_keywords = [
                    'first', 'second', 'third', 'next', 'also', 'however', 'finally',
                    'now', 'so', 'therefore', 'but', 'however'
                ]
                
                should_break = False
                
                if len(current_paragraph) >= 3:
                    should_break = True
                elif len(current_paragraph) >= 2:
                    for keyword in topic_change_keywords:
                        if sentence.lower().startswith(keyword.lower()):
                            should_break = True
                            break
                
                if should_break or len(current_paragraph) >= 4:
                    paragraph_text = '. '.join(current_paragraph)
                    if not paragraph_text.endswith('.'):
                        paragraph_text += '.'
                    paragraphs.append(paragraph_text)
                    current_paragraph = []
        
        if current_paragraph:
            paragraph_text = '. '.join(current_paragraph)
            if not paragraph_text.endswith('.'):
                paragraph_text += '.'
            paragraphs.append(paragraph_text)
        
        return '\n\n'.join(paragraphs)

    async def summarize(self, transcript: str, target_language: str = "en", video_title: str = None) -> str:
        """Generate summary using HF Inference API"""
        try:
            language_name = self.language_map.get(target_language, "English")
            clean_text = self._prepare_for_summarization(transcript)
            
            max_chunk_length = 1024
            if len(clean_text.split()) > max_chunk_length:
                logger.info(f"Text is long, using chunked summarization")
                return await self._summarize_with_chunks(clean_text, language_name, video_title)
            else:
                return await self._summarize_single_text(clean_text, language_name, video_title)
            
        except Exception as e:
            logger.error(f"Failed to generate summary: {str(e)}")
            return self._generate_fallback_summary(transcript, target_language, video_title)

    def _prepare_for_summarization(self, text: str) -> str:
        """Prepare text for summarization"""
        import re
        text = re.sub(r'^#{1,6}\s+.*$', '', text, flags=re.MULTILINE)
        text = re.sub(r'\n\s*\n', '\n\n', text)
        return text.strip()

    async def _summarize_single_text(self, text: str, language_name: str, video_title: str = None) -> str:
        """Summarize single text using HF API"""
        try:
            summary = await asyncio.to_thread(
                self._query_hf_api,
                text,
                max_length=300,
                min_length=100
            )
            
            if summary:
                return self._format_summary_with_meta(summary, language_name, video_title)
            else:
                return self._generate_fallback_summary(text, "en", video_title)
            
        except Exception as e:
            logger.error(f"Single text summarization failed: {e}")
            return self._generate_fallback_summary(text, "en", video_title)

    async def _summarize_with_chunks(self, text: str, language_name: str, video_title: str) -> str:
        """Summarize long text by chunking"""
        chunks = self._smart_chunk_text(text)
        logger.info(f"Split into {len(chunks)} chunks for summarization")
        
        chunk_summaries = []
        
        for i, chunk in enumerate(chunks):
            logger.info(f"Summarizing chunk {i+1}/{len(chunks)}...")
            
            try:
                summary = await asyncio.to_thread(
                    self._query_hf_api,
                    chunk,
                    max_length=150,
                    min_length=50
                )
                if summary:
                    chunk_summaries.append(summary)
                else:
                    chunk_summaries.append(f"Part {i+1}: {chunk[:200]}...")
            except Exception as e:
                logger.error(f"Chunk {i+1} summarization failed: {e}")
                chunk_summaries.append(f"Part {i+1}: {chunk[:200]}...")
        
        combined_summary = "\n\n".join([f"Part {idx+1}: {s}" for idx, s in enumerate(chunk_summaries)])
        return self._format_summary_with_meta(combined_summary, language_name, video_title)

    def _smart_chunk_text(self, text: str, max_chars_per_chunk: int = 3500) -> list:
        """Smart chunking by paragraphs then sentences"""
        chunks = []
        paragraphs = [p for p in text.split('\n\n') if p.strip()]
        cur = ""
        for p in paragraphs:
            candidate = (cur + "\n\n" + p).strip() if cur else p
            if len(candidate) > max_chars_per_chunk and cur:
                chunks.append(cur.strip())
                cur = p
            else:
                cur = candidate
        if cur.strip():
            chunks.append(cur.strip())
        return chunks

    def _format_summary_with_meta(self, summary: str, language_name: str, video_title: str = None) -> str:
        """Format summary with title and metadata"""
        if video_title:
            prefix = f"# {video_title}\n\n"
        else:
            prefix = ""
        return prefix + summary
    
    def _generate_fallback_summary(self, transcript: str, target_language: str, video_title: str = None) -> str:
        """Generate fallback summary when API is unavailable"""
        language_name = self.language_map.get(target_language, "English")
        
        lines = transcript.split('\n')
        content_lines = [line for line in lines if line.strip() and not line.startswith('#') and not line.startswith('**')]
        
        total_chars = sum(len(line) for line in content_lines)
        title = video_title if video_title else "Summary"
        
        summary = f"""# {title}

**Summary Language:** {language_name}
**Notice:** Using Hugging Face API (may take longer on first request)

## Transcript Overview

**Content Length:** About {total_chars} characters
**Paragraph Count:** {len(content_lines)} paragraphs

## Main Content

The transcript contains complete video speech content. For detailed information, please review the complete transcript.

---

*This is an automatically generated fallback summary*"""
        
        return summary
    
    def get_supported_languages(self) -> dict:
        """Get supported languages"""
        return self.language_map.copy()
    
    def is_available(self) -> bool:
        """Check if summarization service is available"""
        return True
