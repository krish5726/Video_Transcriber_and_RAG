import logging
from typing import Optional
import re

logger = logging.getLogger(__name__)

class Translator:
    """Text translator - Note: Translation disabled in API-only mode"""
    
    def __init__(self):
        self.translator = None
        
        # Language mapping
        self.language_map = {
            "zh": "Chinese (Simplified)",
            "zh-tw": "Chinese (Traditional)", 
            "en": "English",
            "ja": "Japanese",
            "ko": "Korean",
            "fr": "French",
            "de": "German",
            "es": "Spanish",
            "it": "Italian",
            "pt": "Portuguese",
            "ru": "Russian",
            "ar": "Arabic",
            "hi": "Hindi"
        }
        
        logger.info("Translation feature disabled - returns original text")
    
    def _detect_source_language(self, text: str) -> str:
        """Detect source text language"""
        if "**Detected Language:**" in text:
            lines = text.split('\n')
            for line in lines:
                if "**Detected Language:**" in line:
                    lang = line.split(":")[-1].strip()
                    return lang
        
        # Character-based detection
        total_chars = len(text)
        if total_chars == 0:
            return "en"
        
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
        chinese_ratio = chinese_chars / total_chars
        
        japanese_chars = len(re.findall(r'[\u3040-\u309f\u30a0-\u30ff]', text))
        japanese_ratio = japanese_chars / total_chars
        
        korean_chars = len(re.findall(r'[\uac00-\ud7af]', text))
        korean_ratio = korean_chars / total_chars
        
        if chinese_ratio > 0.1:
            return "zh"
        elif japanese_ratio > 0.05:
            return "ja"
        elif korean_ratio > 0.05:
            return "ko"
        else:
            return "en"
    
    async def translate_text(self, text: str, target_language: str, source_language: Optional[str] = None) -> str:
        """
        Translate text to target language
        
        Note: Translation is disabled in API-only mode to avoid additional costs.
        Returns original text. To enable translation, use a translation API service.
        """
        logger.info("Translation feature disabled - returning original text")
        return text
    
    def should_translate(self, source_language: str, target_language: str) -> bool:
        """Check if translation is needed - always returns False in API-only mode"""
        # Translation disabled to avoid API costs
        return False
