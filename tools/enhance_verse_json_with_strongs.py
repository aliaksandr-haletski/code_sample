#!/usr/bin/env python3
"""
Script to enhance verse JSON data with Strong's numbers for words.

This script reads existing JSON data from verses in the database and enhances
each word with Strong's number information if available. It works similarly
to open_api.py for local testing and manual execution.

Usage:
    python enhance_verse_json_with_strongs.py --book-id 1 --chapter 1 --verse 1
    python enhance_verse_json_with_strongs.py --book-id 1 --chapter 1 --verse 1 --test-only
    python enhance_verse_json_with_strongs.py --book-id 1 --chapter 1 --verse 1 --update-db
    python enhance_verse_json_with_strongs.py --book-id 1 --chapter 1 --verse 1 --show-before-after
    python enhance_verse_json_with_strongs.py --book-id 1 --chapter 1 --verse 1 --test-openai
    python enhance_verse_json_with_strongs.py --book-id 1 --chapter 1 --verse 1 --test-openai --openai-key "your-api-key"
"""

import sys
import os
import argparse
import json
from typing import Dict, List, Optional, Any
from openai import OpenAI

from server.core.celery.constants import OPENAI_MAPPING_CONTEXT_WITH_STRONG_NUMBERS

# Add the server directory to the Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'server'))

from server.config import Settings
from sqlalchemy import create_engine, text, Column, Integer, String, Text, DateTime, JSON
from sqlalchemy.orm import declarative_base, sessionmaker

settings = Settings()


DATABASE_URL = "postgresql://myuser:mypassword@localhost:5432/mydatabase"

Base = declarative_base()

# --- Simple models for database access ---
class Verse(Base):
    __tablename__ = "verse"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    number = Column(Integer, nullable=True)
    order = Column(Integer, nullable=False)
    book_id = Column(Integer, nullable=False)
    chapter_id = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)
    json_data = Column(JSON, nullable=True)
    created_at = Column(DateTime, nullable=True)
    updated_on = Column(DateTime, nullable=True)

class Chapter(Base):
    __tablename__ = "chapter"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    order = Column(Integer, nullable=False)
    book_id = Column(Integer, nullable=False)

class Book(Base):
    __tablename__ = "book"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)

# --- SQLAlchemy engine/session ---
engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)

# Text-Fabric functionality removed - not available in backend environment

OPENAI_API_KEY = settings.OPENAI_API_KEY
client = OpenAI(api_key=OPENAI_API_KEY)
context = OPENAI_MAPPING_CONTEXT_WITH_STRONG_NUMBERS

# Text-Fabric functions removed - not available in backend environment


def get_verse_with_json_data(session, book_id: int, chapter_num: int, verse_num: int):
    """
    Get verse with JSON data from database
    """
    # First get the chapter
    chapter = session.query(Chapter).filter(
        Chapter.book_id == book_id,
        Chapter.order == chapter_num
    ).first()
    
    if not chapter:
        return None
    
    # Then get the verse
    verse = session.query(Verse).filter(
        Verse.chapter_id == chapter.id,
        Verse.number == verse_num
    ).first()
    
    return verse


def enhance_word_with_strongs(word_data: Dict[str, Any], strong_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Enhance a single word with Strong's number information
    """
    # Check if word already has Strong's information
    if 'strong_id' in word_data and word_data['strong_id']:
        return word_data
    
    # Add Strong's ID if provided
    if strong_id:
        word_data['strong_id'] = strong_id
        print(f"Added Strong's ID '{strong_id}' for word '{word_data.get('text', '')}'")
    
    return word_data


def enhance_phrase_with_strongs(phrase_data: Dict[str, Any], ai_phrase_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Enhance a phrase with Strong's numbers for its words using AI response
    """
    if 'words' not in phrase_data:
        return phrase_data
    
    enhanced_words = []
    
    # If we have AI response data, use it to enhance words
    if ai_phrase_data and 'words' in ai_phrase_data:
        ai_words = {word.get('word_number'): word.get('strong_id') for word in ai_phrase_data['words']}
        
        for word in phrase_data['words']:
            word_number = word.get('word_number')
            strong_id = ai_words.get(word_number) if word_number else None
            enhanced_word = enhance_word_with_strongs(word, strong_id)
            enhanced_words.append(enhanced_word)
    else:
        # No AI data, just pass through
        for word in phrase_data['words']:
            enhanced_word = enhance_word_with_strongs(word)
            enhanced_words.append(enhanced_word)
    
    phrase_data['words'] = enhanced_words
    return phrase_data


def enhance_verse_json_data(json_data: Dict[str, Any], ai_response: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Enhance verse JSON data with Strong's numbers using AI response
    """
    if not json_data or 'phrases' not in json_data:
        return json_data
    
    enhanced_phrases = []
    
    # If we have AI response, use it to enhance phrases
    if ai_response and 'phrases' in ai_response:
        ai_phrases = {phrase.get('phrase_number'): phrase for phrase in ai_response['phrases']}
        
        for phrase in json_data['phrases']:
            phrase_number = phrase.get('phrase_number')
            ai_phrase_data = ai_phrases.get(phrase_number) if phrase_number else None
            enhanced_phrase = enhance_phrase_with_strongs(phrase, ai_phrase_data)
            enhanced_phrases.append(enhanced_phrase)
    else:
        # No AI data, just pass through
        for phrase in json_data['phrases']:
            enhanced_phrase = enhance_phrase_with_strongs(phrase)
            enhanced_phrases.append(enhanced_phrase)
    
    json_data['phrases'] = enhanced_phrases
    return json_data


def validate_ai_response(ai_response: Dict[str, Any]) -> bool:
    """
    Validate AI response format
    """
    if not isinstance(ai_response, dict):
        print("AI response is not a dictionary")
        return False
    
    if 'phrases' not in ai_response:
        print("AI response missing 'phrases' key")
        return False
    
    if not isinstance(ai_response['phrases'], list):
        print("AI response 'phrases' is not a list")
        return False
    
    for phrase in ai_response['phrases']:
        if not isinstance(phrase, dict):
            print("AI response phrase is not a dictionary")
            return False
        
        if 'words' not in phrase:
            print("AI response phrase missing 'words' key")
            return False
        
        if not isinstance(phrase['words'], list):
            print("AI response phrase 'words' is not a list")
            return False
        
        for word in phrase['words']:
            if not isinstance(word, dict):
                print("AI response word is not a dictionary")
                return False
            
            if 'word_number' not in word:
                print("AI response word missing 'word_number' key")
                return False
            
            # strong_id is optional - only for words that have Strong's numbers
            if 'strong_id' in word:
                strong_id = word['strong_id']
                if not isinstance(strong_id, str):
                    print("AI response strong_id is not a string")
                    return False
                
                # Check if strong_id follows the format H#### or G####
                if not (strong_id.startswith("H") or strong_id.startswith("G")):
                    print(f"AI response strong_id '{strong_id}' does not start with H or G")
                    return False
                
                try:
                    int(strong_id[1:])
                except ValueError:
                    print(f"AI response strong_id '{strong_id}' has invalid number format")
                    return False
    
    return True


def test_openai_mapping(json_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Test OpenAI mapping for verse JSON data
    """
    if not client:
        print("OpenAI client not available - API key not set or invalid")
        return None
    
    try:
        # Create input text for OpenAI with the JSON data
        user_text = f"Please enhance this verse JSON data with Strong's numbers:\n{json.dumps(json_data, indent=2, ensure_ascii=False)}"
        
        completion = client.chat.completions.create(
            model="gpt-4o-mini",
            store=True,
            messages=[
                {"role": "system", "content": context},
                {"role": "user", "content": user_text}
            ]
        )
        
        content = completion.choices[0].message.content
        if content:
            # Try to extract JSON from markdown code block
            json_content = content
            
            # Check if response is wrapped in markdown code block
            if "```json" in content:
                # Extract JSON from markdown code block
                start = content.find("```json") + 7
                end = content.find("```", start)
                if end != -1:
                    json_content = content[start:end].strip()
            elif "```" in content:
                # Extract JSON from generic code block
                start = content.find("```") + 3
                end = content.find("```", start)
                if end != -1:
                    json_content = content[start:end].strip()
            
            # Try to parse the JSON response
            try:
                data_dict = json.loads(json_content)
                
                # Validate the response format
                if validate_ai_response(data_dict):
                    print("AI response validation passed")
                    return data_dict
                else:
                    print("AI response validation failed")
                    return None
                    
            except json.JSONDecodeError as e:
                print(f"Failed to parse AI response as JSON: {e}")
                print(f"Extracted JSON content: {json_content[:200]}...")
                return None
    except Exception as e:
        print(f"Error in OpenAI mapping: {e}")
        return None


def print_json_comparison(before: Dict[str, Any], after: Dict[str, Any], title: str = "JSON Comparison"):
    """
    Print before/after comparison of JSON data
    """
    print(f"\n=== {title} ===")
    print("BEFORE:")
    print(json.dumps(before, indent=2, ensure_ascii=False))
    print("\nAFTER:")
    print(json.dumps(after, indent=2, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description="Enhance verse JSON data with Strong's numbers")
    parser.add_argument('--book-id', type=int, required=True, help='Book ID')
    parser.add_argument('--chapter', type=int, required=True, help='Chapter number')
    parser.add_argument('--verse', type=int, required=True, help='Verse number')
    parser.add_argument('--test-only', action='store_true', help='Test mode - no database updates')
    parser.add_argument('--update-db', action='store_true', help='Update database with enhanced JSON')
    parser.add_argument('--show-before-after', action='store_true', help='Show before/after comparison')
    parser.add_argument('--test-openai', action='store_true', help='Test OpenAI mapping for this verse')
    parser.add_argument('--openai-key', type=str, help='OpenAI API key (overrides environment variable)')
    
    args = parser.parse_args()
    
    print(f"Enhancing verse JSON data for Book ID: {args.book_id}, Chapter: {args.chapter}, Verse: {args.verse}")
    print(f"Mode: {'TEST ONLY' if args.test_only else 'UPDATE DATABASE' if args.update_db else 'DISPLAY ONLY'}")
    
    # Text-Fabric functionality removed - not available in backend environment
    print("Using basic enhancement mode")
    
    # Override OpenAI client if custom API key provided
    global client
    if args.openai_key:
        try:
            client = OpenAI(api_key=args.openai_key)
            print("Using custom OpenAI API key")
        except Exception as e:
            print(f"Error initializing OpenAI client with custom key: {e}")
            client = None
    
    # Get database session
    session = Session()
    
    try:
        # Get verse from database
        verse = get_verse_with_json_data(session, args.book_id, args.chapter, args.verse)
        
        if not verse:
            print(f"Verse not found: Book ID {args.book_id}, Chapter {args.chapter}, Verse {args.verse}")
            return
        
        print(f"Found verse: {verse.text[:100]}...")
        
        # Get book name for display
        book = session.query(Book).filter(Book.id == args.book_id).first()
        book_name = book.name if book else f"Book {args.book_id}"
        
        # Get existing JSON data
        original_json = verse.json_data
        if not original_json:
            print("No JSON data found for this verse")
            return
        
        print(f"Original JSON data has {len(original_json.get('phrases', []))} phrases")
        
        # Text-Fabric functionality removed
        
        # Use OpenAI mapping to get Strong's numbers
        ai_response = None
        if args.test_openai or args.update_db:
            print("\n=== Using OpenAI for Strong's Numbers ===")
            ai_response = test_openai_mapping(original_json)
            if ai_response:
                print("OpenAI mapping result:")
                print(json.dumps(ai_response, indent=2, ensure_ascii=False))
            else:
                print("OpenAI mapping failed - proceeding without Strong's numbers")
        
        # Enhance JSON data with AI response
        enhanced_json = enhance_verse_json_data(original_json.copy(), ai_response)
        
        # Show comparison if requested
        if args.show_before_after:
            print_json_comparison(original_json, enhanced_json, "JSON Enhancement")
        
        # Update database if requested
        if args.update_db and not args.test_only:
            verse.json_data = enhanced_json
            session.commit()
            print("Database updated with enhanced JSON data")
        elif args.test_only:
            print("Test mode - no database updates made")
        
        # Show summary
        print(f"\n=== Summary ===")
        print(f"Original phrases: {len(original_json.get('phrases', []))}")
        print(f"Enhanced phrases: {len(enhanced_json.get('phrases', []))}")
        
        # Count words with Strong's numbers
        original_strongs_count = 0
        enhanced_strongs_count = 0
        
        for phrase in original_json.get('phrases', []):
            for word in phrase.get('words', []):
                if word.get('strong_id'):
                    original_strongs_count += 1
        
        for phrase in enhanced_json.get('phrases', []):
            for word in phrase.get('words', []):
                if word.get('strong_id'):
                    enhanced_strongs_count += 1
        
        print(f"Words with Strong's numbers - Before: {original_strongs_count}, After: {enhanced_strongs_count}")
        
    except Exception as e:
        print(f"Error: {e}")
        session.rollback()
    finally:
        session.close()


if __name__ == "__main__":
    main()
