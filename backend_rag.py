import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Any
import re
from collections import Counter
import logging
from sklearn.feature_extraction.text import TfidfVectorizer
import pickle
import os

class RAGEngine:
    """RAG engine using NumPy for vector operations and Pandas for data management"""
    
    def __init__(self):
        self.faqs_df: pd.DataFrame = pd.DataFrame()
        self.vectorizer = TfidfVectorizer(
            max_features=1000,
            stop_words=None,  # Keep all words for multilingual support
            lowercase=True,
            ngram_range=(1, 2)
        )
        self.faq_vectors: np.ndarray = np.array([])
        self.query_cache: Dict[str, Dict] = {}
        self.cache_size = 100
        
    def load_faqs(self, df: pd.DataFrame):
        """Load FAQ data and build search vectors"""
        try:
            self.faqs_df = df.copy()
            
            # Combine question and intent for better matching
            search_texts = []
            for _, row in df.iterrows():
                # Combine multiple fields for richer search
                text_parts = [
                    str(row.get('question', '')),
                    str(row.get('intent', '')),
                    str(row.get('tags', '')).replace('[', '').replace(']', '').replace("'", '')
                ]
                search_text = ' '.join(filter(None, text_parts))
                search_texts.append(search_text)
            
            # Build TF-IDF vectors
            if search_texts:
                self.faq_vectors = self.vectorizer.fit_transform(search_texts).toarray()
                logging.info(f"Built vectors for {len(search_texts)} FAQs")
            else:
                logging.warning("No search texts found for vector building")
                
        except Exception as e:
            logging.error(f"Error loading FAQs: {e}")
            raise
    
    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculate cosine similarity between two vectors"""
        if np.linalg.norm(vec1) == 0 or np.linalg.norm(vec2) == 0:
            return 0.0
        return np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))
    
    def _get_answer_by_language(self, faq_row: pd.Series, lang: str) -> str:
        """Get answer in requested language with fallback to English"""
        lang_map = {
            'hi': 'answer_hi',
            'gu': 'answer_gu', 
            'mr': 'answer_mr',
            'mw': 'answer_mw',
            'pa': 'answer_pa',
            'en': 'answer_en'
        }
        
        # Try requested language first
        if lang in lang_map:
            answer_col = lang_map[lang]
            if answer_col in faq_row and pd.notna(faq_row[answer_col]) and faq_row[answer_col].strip():
                return str(faq_row[answer_col])
        
        # Fallback to English
        if 'answer_en' in faq_row and pd.notna(faq_row['answer_en']):
            return str(faq_row['answer_en'])
            
        return "I apologize, but I don't have an answer available for this question."
    
    def _generate_fallback_response(self, query: str, top_matches: List[Tuple[int, float]]) -> Dict[str, Any]:
        """Generate fallback response with related topics"""
        related_topics = []
        
        if top_matches:
            # Get top 3 related FAQs
            for idx, score in top_matches[:3]:
                if idx < len(self.faqs_df):
                    faq_row = self.faqs_df.iloc[idx]
                    related_topics.append({
                        'intent': faq_row.get('intent', 'Unknown'),
                        'question': faq_row.get('question', ''),
                        'score': score
                    })
        
        fallback_reply = "I couldn't find a specific answer to your question. "
        
        if related_topics:
            fallback_reply += "However, you might be interested in:\n"
            for i, topic in enumerate(related_topics, 1):
                fallback_reply += f"{i}. {topic['intent']}: {topic['question'][:100]}...\n"
        
        fallback_reply += "\nFor specific inquiries, please contact the college office directly."
        
        return {
            'reply': fallback_reply,
            'source': 'Fallback System',
            'confidence': 0.2,
            'intent': 'fallback',
            'related_topics': related_topics
        }
    
    def retrieve(self, query: str, lang: str = 'en', top_k: int = 5) -> Dict[str, Any]:
        """Retrieve most relevant FAQ answer"""
        try:
            # Check cache first
            cache_key = f"{query}:{lang}"
            if cache_key in self.query_cache:
                return self.query_cache[cache_key]
            
            if self.faq_vectors.size == 0:
                return self._generate_fallback_response(query, [])
            
            # Vectorize query
            try:
                query_vector = self.vectorizer.transform([query]).toarray()[0]
            except Exception as e:
                logging.error(f"Error vectorizing query: {e}")
                return self._generate_fallback_response(query, [])
            
            # Calculate similarities
            similarities = []
            for i, faq_vector in enumerate(self.faq_vectors):
                similarity = self._cosine_similarity(query_vector, faq_vector)
                similarities.append((i, similarity))
            
            # Sort by similarity
            similarities.sort(key=lambda x: x[1], reverse=True)
            top_matches = similarities[:top_k]
            
            # Check if best match is good enough
            if top_matches and top_matches[0][1] >= 0.35:  # Confidence threshold
                best_idx, confidence = top_matches[0]
                
                if best_idx < len(self.faqs_df):
                    faq_row = self.faqs_df.iloc[best_idx]
                    answer = self._get_answer_by_language(faq_row, lang)
                    
                    result = {
                        'reply': answer,
                        'source': str(faq_row.get('source', 'FAQ Database')),
                        'confidence': float(confidence),
                        'intent': str(faq_row.get('intent', 'Unknown')),
                        'faq_id': int(faq_row.get('id', best_idx))
                    }
                    
                    # Cache result
                    if len(self.query_cache) >= self.cache_size:
                        # Remove oldest entry
                        oldest_key = next(iter(self.query_cache))
                        del self.query_cache[oldest_key]
                    
                    self.query_cache[cache_key] = result
                    return result
            
            # Return fallback response
            return self._generate_fallback_response(query, top_matches)
            
        except Exception as e:
            logging.error(f"Error in retrieve: {e}")
            return {
                'reply': "I'm sorry, but I'm having trouble processing your request right now. Please try again later or contact the office directly.",
                'source': 'Error Handler',
                'confidence': 0.0,
                'intent': 'error'
            }
    
    def get_stats(self) -> Dict[str, Any]:
        """Get RAG engine statistics"""
        return {
            'total_faqs': len(self.faqs_df),
            'vector_dimensions': self.faq_vectors.shape[1] if self.faq_vectors.size > 0 else 0,
            'cache_size': len(self.query_cache),
            'available_languages': self._get_available_languages()
        }
    
    def _get_available_languages(self) -> List[str]:
        """Get list of available languages based on FAQ data"""
        lang_cols = ['answer_en', 'answer_hi', 'answer_gu', 'answer_mr', 'answer_mw', 'answer_pa']
        available_langs = []
        
        for col in lang_cols:
            if col in self.faqs_df.columns:
                # Check if column has non-empty values
                if self.faqs_df[col].notna().any():
                    lang_code = col.split('_')[1]
                    available_langs.append(lang_code)
        
        return available_langs