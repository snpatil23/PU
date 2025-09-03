import re
import uuid
import logging
from typing import Dict, List, Optional
import unicodedata

# Language detection patterns (simple rule-based approach)
LANGUAGE_PATTERNS = {
    'hi': [
        r'[\u0900-\u097F]+',  # Devanagari script
        r'\b(kya|hai|ki|ka|ke|ko|main|aap|yeh|woh|iske|kaise|kab|kaha|fees|college)\b'
    ],
    'gu': [
        r'[\u0A80-\u0AFF]+',  # Gujarati script
        r'\b(shu|chhe|ma|ne|em|aapne|college|fees)\b'
    ],
    'mr': [
        r'[\u0900-\u097F]+',  # Marathi uses Devanagari
        r'\b(kay|ahe|la|chi|cha|che|college|fees|kasa|kuthe)\b'
    ],
    'pa': [
        r'[\u0A00-\u0A7F]+',  # Gurmukhi script
        r'\b(ki|hai|da|de|nu|college|fees)\b'
    ]
}

# Common English words that might appear in code-mixed text
ENGLISH_WORDS = {
    'college', 'fees', 'scholarship', 'hostel', 'certificate', 'admission', 
    'exam', 'result', 'timetable', 'library', 'canteen', 'sports', 'placement',
    'course', 'subject', 'teacher', 'student', 'class', 'semester', 'degree'
}

def detect_language(text: str) -> str:
    """
    Detect language from text using simple pattern matching.
    In production, consider using FastText or Google's language detection.
    """
    if not text or not text.strip():
        return 'en'
    
    text_lower = text.lower()
    
    # Count matches for each language
    language_scores = {'en': 0}
    
    for lang, patterns in LANGUAGE_PATTERNS.items():
        score = 0
        for pattern in patterns:
            matches = re.findall(pattern, text_lower)
            score += len(matches)
        
        if score > 0:
            language_scores[lang] = score
    
    # Check for English words
    english_words_found = sum(1 for word in ENGLISH_WORDS if word in text_lower)
    language_scores['en'] += english_words_found
    
    # Return language with highest score
    detected_lang = max(language_scores, key=language_scores.get)
    
    # If no clear winner, default to English
    if language_scores[detected_lang] == 0:
        return 'en'
    
    logging.debug(f"Language detection for '{text[:50]}...': {detected_lang} (scores: {language_scores})")
    return detected_lang

def normalize_text(text: str) -> str:
    """
    Normalize text for better matching.
    Handles code-mixing, typos, and various text formats.
    """
    if not text:
        return ""
    
    # Convert to lowercase
    text = text.lower().strip()
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Handle common abbreviations and expansions
    abbreviations = {
        'fees': 'fee fees payment',
        'scholarship': 'scholarship stipend financial aid',
        'hostel': 'hostel accommodation residence',
        'certificate': 'certificate document',
        'admission': 'admission enrollment',
        'exam': 'exam examination test',
        'timetable': 'timetable schedule time table',
        'placement': 'placement job recruitment',
    }
    
    # Expand abbreviations for better matching
    words = text.split()
    expanded_words = []
    
    for word in words:
        clean_word = re.sub(r'[^\w\s]', '', word)
        if clean_word in abbreviations:
            expanded_words.append(abbreviations[clean_word])
        else:
            expanded_words.append(word)
    
    # Handle common Hindi-English code mixing
    code_mix_replacements = {
        'ki': 'of',
        'ka': 'of',
        'ke': 'of',
        'hai': 'is',
        'kya': 'what',
        'kaise': 'how',
        'kab': 'when',
        'kaha': 'where',
        'kitna': 'how much',
        'fees ki': 'fees of',
        'last date': 'deadline',
        'form ki': 'form of',
    }
    
    normalized_text = ' '.join(expanded_words)
    
    # Apply code-mix replacements
    for hindi, english in code_mix_replacements.items():
        normalized_text = normalized_text.replace(hindi, english)
    
    # Remove unicode normalization issues
    normalized_text = unicodedata.normalize('NFKD', normalized_text)
    
    return normalized_text.strip()

def generate_session_id() -> str:
    """Generate a unique session ID"""
    return str(uuid.uuid4())

def extract_keywords(text: str) -> List[str]:
    """Extract keywords from text for better matching"""
    # Remove punctuation and split into words
    words = re.findall(r'\b\w+\b', text.lower())
    
    # Common stop words to filter out
    stop_words = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
        'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
        'should', 'may', 'might', 'must', 'can', 'this', 'that', 'these', 'those',
        # Hindi stop words
        'hai', 'hain', 'tha', 'thi', 'the', 'ka', 'ki', 'ke', 'ko', 'se', 'me',
        'aur', 'ya', 'jo', 'woh', 'yeh', 'main', 'aap', 'ham'
    }
    
    # Filter out stop words and short words
    keywords = [word for word in words if len(word) > 2 and word not in stop_words]
    
    return keywords

def clean_response_text(text: str) -> str:
    """Clean and format response text"""
    if not text:
        return ""
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    
    # Ensure proper sentence ending
    if text and not text.endswith('.'):
        text += '.'
    
    return text

def validate_admin_token(token: str) -> bool:
    """Validate admin token"""
    import os
    expected_token = os.getenv("ADMIN_TOKEN", "admin123")
    return token == expected_token

def format_confidence_score(confidence: float) -> str:
    """Format confidence score for display"""
    percentage = confidence * 100
    if percentage >= 80:
        return f"High ({percentage:.1f}%)"
    elif percentage >= 50:
        return f"Medium ({percentage:.1f}%)"
    else:
        return f"Low ({percentage:.1f}%)"

def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe file operations"""
    # Remove any path components
    filename = filename.split('/')[-1].split('\\')[-1]
    
    # Remove or replace unsafe characters
    filename = re.sub(r'[^\w\.-]', '_', filename)
    
    # Ensure it's not empty and has reasonable length
    if not filename:
        filename = "unnamed_file"
    
    return filename[:100]  # Limit length

def parse_tags_string(tags_str: str) -> List[str]:
    """Parse tags string into list"""
    if not tags_str:
        return []
    
    # Handle various formats: "tag1,tag2", "['tag1','tag2']", etc.
    tags_str = tags_str.strip()
    
    # Remove brackets if present
    tags_str = re.sub(r'[\[\]"\']', '', tags_str)
    
    # Split by comma and clean
    tags = [tag.strip() for tag in tags_str.split(',') if tag.strip()]
    
    return tags

def calculate_text_similarity_simple(text1: str, text2: str) -> float:
    """Simple text similarity using word overlap"""
    if not text1 or not text2:
        return 0.0
    
    words1 = set(extract_keywords(text1))
    words2 = set(extract_keywords(text2))
    
    if not words1 or not words2:
        return 0.0
    
    intersection = words1.intersection(words2)
    union = words1.union(words2)
    
    return len(intersection) / len(union) if union else 0.0

def log_performance_metric(operation: str, duration: float, additional_data: dict = None):
    """Log performance metrics for monitoring"""
    log_data = {
        'operation': operation,
        'duration_ms': round(duration * 1000, 2),
        'timestamp': logging.Formatter().formatTime(logging.LogRecord(
            name='perf', level=logging.INFO, pathname='', lineno=0,
            msg='', args=(), exc_info=None
        ))
    }
    
    if additional_data:
        log_data.update(additional_data)
    
    logging.info(f"PERF: {log_data}")

class RateLimiter:
    """Simple rate limiter for API endpoints"""
    
    def __init__(self):
        self.requests = {}
    
    def is_allowed(self, identifier: str, limit: int = 60, window: int = 60) -> bool:
        """Check if request is allowed within rate limit"""
        import time
        
        now = time.time()
        
        if identifier not in self.requests:
            self.requests[identifier] = []
        
        # Clean old requests outside the window
        self.requests[identifier] = [
            req_time for req_time in self.requests[identifier]
            if now - req_time < window
        ]
        
        # Check if under limit
        if len(self.requests[identifier]) < limit:
            self.requests[identifier].append(now)
            return True
        
        return False