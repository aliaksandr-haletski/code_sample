import json
import sys
import argparse
import os
from pathlib import Path
from sqlalchemy import create_engine, Column, Integer, String, Text, ForeignKey, JSON
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.exc import IntegrityError
from tqdm import tqdm

def get_database_url():
    """
    Get database URL from environment variables or use default local configuration
    """
    # Try to load from environment variables first
    postgres_server = os.getenv('POSTGRES_SERVER', 'localhost')
    postgres_port = os.getenv('POSTGRES_PORT', '5432')
    postgres_user = os.getenv('POSTGRES_USER', 'myuser')
    postgres_password = os.getenv('POSTGRES_PASSWORD', 'mypassword')
    postgres_db = os.getenv('POSTGRES_DB', 'mydatabase')
    
    return f"postgresql://{postgres_user}:{postgres_password}@{postgres_server}:{postgres_port}/{postgres_db}"

DATABASE_URL = get_database_url()

# Minimal models for import
Base = declarative_base()

class Book(Base):
    __tablename__ = "book"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    name_native = Column(String, nullable=True)
    code = Column(String(10), nullable=True)
    order = Column(Integer, nullable=True)

class Chapter(Base):
    __tablename__ = "chapter"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    order = Column(Integer, nullable=False)
    book_id = Column(Integer, ForeignKey("book.id"), nullable=False)

class Verse(Base):
    __tablename__ = "verse"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    number = Column(Integer, nullable=True)
    order = Column(Integer, nullable=False)
    book_id = Column(Integer, ForeignKey("book.id"), nullable=False)
    chapter_id = Column(Integer, ForeignKey("chapter.id"), nullable=False)
    text = Column(Text, nullable=False)
    json_data = Column(JSON, nullable=True)  # Added json_data field

# SQLAlchemy engine/session
engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)

def extract_strongs_mapping(text: str):
    """
    Extract Strong's codes from text and create mapping with positions.
    This function is copied from analyze_kjv_strongs.py
    """
    import re
    
    # Pattern to match Strong's codes: {H1234} or {G1234}
    strongs_pattern = r'\{([HG]\d+)\}'
    
    # Pattern to match morphological codes: {(H8799)} or {(G1234)}
    morph_pattern = r'\{\([HG]\d+\)\}'
    
    # Create clean text by removing Strong's codes and morphological codes
    clean_text = re.sub(strongs_pattern, '', text)
    clean_text = re.sub(morph_pattern, '', clean_text)
    
    # Create mapping of Strong's codes to their positions
    strongs_mapping = {}
    
    # Find all Strong's codes and their positions in original text
    strongs_matches = list(re.finditer(strongs_pattern, text))
    
    # Process each Strong's code
    for match in strongs_matches:
        strongs_code = match.group(1)  # H1234 or G1234
        original_start = match.start()
        original_end = match.end()
        
        # Find the word that contains this Strong's code
        # Look backwards from the Strong's code to find the word start
        word_start = original_start
        while word_start > 0 and text[word_start - 1] not in ' \t\n.,;:!?':
            word_start -= 1
        
        # Look forwards from the Strong's code to find the word end
        word_end = original_end
        while word_end < len(text) and text[word_end] not in ' \t\n.,;:!?':
            word_end += 1
        
        # Extract the word from original text
        original_word = text[word_start:word_end]
        
        # Remove Strong's codes and morphological codes from the word to get clean word
        clean_word = re.sub(strongs_pattern, '', original_word)
        clean_word = re.sub(morph_pattern, '', clean_word).strip()
        
        if clean_word:
            # Find the position of this word in clean text
            clean_word_start = clean_text.find(clean_word)
            if clean_word_start != -1:
                clean_word_end = clean_word_start + len(clean_word)
                
                strongs_mapping[strongs_code] = {
                    'word': clean_word,
                    'start': clean_word_start,
                    'end': clean_word_end
                }
    
    return clean_text, strongs_mapping

def generate_json_data(verse_data, clean_text, strongs_mapping):
    """
    Generate JSON data structure for KJV verses without phrases.
    Since KJV source data doesn't have phrase information, we use direct word array.
    """
    book_name = verse_data.get('book_name', 'Unknown')
    book = verse_data.get('book', 0)
    chapter = verse_data.get('chapter', 0)
    verse = verse_data.get('verse', 0)
    text = verse_data.get('text', '')
    
    # Create base verse data structure without phrases
    json_data = {
        "chapter": chapter,
        "verse": verse,
        "text": clean_text,
        "length": len(clean_text),
        "words": []
    }
    
    # Split text into words
    words = clean_text.split()
    current_pos = 0
    
    for j, word_text in enumerate(words, 1):
        # Find word position in clean text
        word_start = clean_text.find(word_text, current_pos)
        if word_start == -1:
            # If exact match not found, try with some tolerance
            word_clean = word_text.strip('.,;:!?')
            word_start = clean_text.find(word_clean, current_pos)
        
        if word_start != -1:
            word_end = word_start + len(word_text)
            current_pos = word_end
            
            word_data = {
                "word_number": j,
                "text": word_text,
                "start": word_start,
                "end": word_end
            }
            
            # Find Strong's code for this word
            best_match = None
            best_distance = float('inf')
            
            for strongs_code, mapping in strongs_mapping.items():
                # Check if the Strong's word matches our word text
                if mapping['word'].lower() == word_text.lower().rstrip('.,;:!?'):
                    # Calculate distance between word position and Strong's position
                    # We want the Strong's code that is closest to our word
                    distance = abs(word_start - mapping['start'])
                    
                    if distance < best_distance:
                        best_distance = distance
                        best_match = strongs_code
            
            if best_match:
                word_data["strong_id"] = best_match
            
            json_data["words"].append(word_data)
    
    return json_data

def list_available_books(file_path: str):
    """
    List all available books in the KJV JSON file.
    
    Args:
        file_path: Path to the KJV JSON file
    """
    file_path = Path(file_path)
    
    if not file_path.exists():
        print(f"Error: File {file_path} does not exist")
        return
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON file - {e}")
        return
    except Exception as e:
        print(f"Error reading file: {e}")
        return

    verses = data.get('verses', [])
    
    # Collect unique books
    books = {}
    for verse in verses:
        book_num = verse.get('book')
        book_name = verse.get('book_name', f'Book {book_num}')
        if book_num not in books:
            books[book_num] = {
                'name': book_name,
                'verse_count': 0
            }
        books[book_num]['verse_count'] += 1
    
    print(f"Available books in {file_path}:")
    print(f"{'Book ID':<8} {'Book Name':<20} {'Verses':<8}")
    print("-" * 40)
    
    for book_num in sorted(books.keys()):
        book_info = books[book_num]
        print(f"{book_num:<8} {book_info['name']:<20} {book_info['verse_count']:<8}")
    
    print(f"\nTotal books: {len(books)}")
    print(f"Total verses: {len(verses)}")

def import_kjv_with_strongs(file_path: str, source_book_id: int, target_book_id: int, book_abbrev: str, overwrite: bool = False, quiet: bool = False):
    """
    Import KJV with Strong's codes to database.
    
    Args:
        file_path: Path to the KJV JSON file with Strong's codes
        source_book_id: Book ID in the JSON file (for filtering)
        target_book_id: Book ID in the database (for storage)
        book_abbrev: Book abbreviation for selection
        overwrite: Whether to overwrite existing verses
        quiet: Whether to use quiet mode (minimal output)
    """
    file_path = Path(file_path)
    
    if not file_path.exists():
        print(f"Error: File {file_path} does not exist")
        return
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON file - {e}")
        return
    except Exception as e:
        print(f"Error reading file: {e}")
        return

    # Extract metadata and verses
    metadata = data.get('metadata', {})
    all_verses = data.get('verses', [])
    
    # Filter verses by source book ID
    verses = [verse for verse in all_verses if verse.get('book') == source_book_id]
    
    if not quiet:
        print(f"Importing KJV with Strong's codes:")
        print(f"  File: {file_path}")
        print(f"  Source Book ID (JSON): {source_book_id}")
        print(f"  Target Book ID (DB): {target_book_id}")
        print(f"  Book Abbrev: {book_abbrev}")
        print(f"  Metadata: {metadata.get('name', 'Unknown')}")
        print(f"  Total verses in file: {len(all_verses)}")
        print(f"  Verses for book {source_book_id}: {len(verses)}")
        print(f"  Overwrite existing: {overwrite}")
        print()
    
    if not verses:
        # Show available books in the file
        available_books = {}
        for verse in all_verses:
            book_num = verse.get('book')
            book_name = verse.get('book_name', f'Book {book_num}')
            if book_num not in available_books:
                available_books[book_num] = book_name
        
        print(f"Error: No verses found for source book ID {source_book_id} in the file")
        print(f"Available books in the file:")
        for book_num, book_name in sorted(available_books.items()):
            print(f"  Book {book_num}: {book_name}")
        return
    
    session = Session()
    try:
        # Check if target book exists, create if not
        book_obj = session.query(Book).filter_by(id=target_book_id).first()
        if not book_obj:
            # Get book name from metadata or use abbreviation
            book_name = metadata.get('name', book_abbrev.title())
            book_obj = Book(
                id=target_book_id,
                name=book_name,
                code=book_abbrev.lower(),
                order=target_book_id
            )
            session.add(book_obj)
            session.flush()  # get book_obj.id
            print(f"Created new book: {book_name} (ID: {target_book_id})")
        else:
            print(f"Using existing book: {book_obj.name} (ID: {target_book_id})")
        
        # Group verses by chapter
        chapters_data = {}
        for verse_data in verses:
            chapter_num = verse_data.get('chapter', 0)
            if chapter_num not in chapters_data:
                chapters_data[chapter_num] = []
            chapters_data[chapter_num].append(verse_data)
        
        # Create progress bar for all verses
        total_verses = len(verses)
        if quiet:
            pbar = tqdm(total=total_verses, desc="Processing verses", unit="verse", disable=True)
        else:
            pbar = tqdm(total=total_verses, desc="Processing verses", unit="verse")
        
        updated_count = 0
        added_count = 0
        skipped_count = 0
        
        for chapter_num in sorted(chapters_data.keys()):
            chapter_verses = chapters_data[chapter_num]
            
            # Create or get chapter
            chapter_obj = session.query(Chapter).filter_by(
                book_id=target_book_id, 
                order=chapter_num
            ).first()
            
            if not chapter_obj:
                chapter_obj = Chapter(
                    name=str(chapter_num),
                    order=chapter_num,
                    book_id=target_book_id
                )
                session.add(chapter_obj)
                session.flush()  # get chapter_obj.id
            
            # Process verses in this chapter
            for verse_data in chapter_verses:
                try:
                    verse_num = verse_data.get('verse', 0)
                    original_text = verse_data.get('text', '')
                    
                    # Extract clean text and Strong's mapping
                    clean_text, strongs_mapping = extract_strongs_mapping(original_text)
                    
                    # Generate JSON data
                    json_data = generate_json_data(verse_data, clean_text, strongs_mapping)
                    
                    # Check if verse already exists
                    existing_verse = session.query(Verse).filter_by(
                        book_id=target_book_id,
                        chapter_id=chapter_obj.id,
                        order=verse_num
                    ).first()
                    
                    if existing_verse:
                        if overwrite:
                            # Update existing verse
                            existing_verse.text = clean_text
                            existing_verse.json_data = json_data
                            session.flush()  # Flush changes immediately
                            updated_count += 1
                        else:
                            skipped_count += 1
                    else:
                        # Create new verse
                        verse_obj = Verse(
                            name=str(verse_num),
                            number=verse_num,
                            order=verse_num,
                            text=clean_text,
                            json_data=json_data,
                            book_id=target_book_id,
                            chapter_id=chapter_obj.id
                        )
                        session.add(verse_obj)
                        session.flush()  # Flush changes immediately
                        added_count += 1
                    
                    # Update progress bar
                    pbar.update(1)
                    pbar.set_postfix({
                        'Updated': updated_count,
                        'Added': added_count,
                        'Skipped': skipped_count
                    })
                        
                except Exception as e:
                    pbar.close()
                    print(f"\nError processing verse {verse_num}: {e}")
                    session.rollback()
                    raise
        
        # Close progress bar
        pbar.close()
        
        session.commit()
        if not quiet:
            print(f"\nImport completed successfully!")
            print(f"Total verses processed: {len(verses)}")
            print(f"  - Updated: {updated_count}")
            print(f"  - Added: {added_count}")
            print(f"  - Skipped: {skipped_count}")
        else:
            print(f"Import completed: {len(verses)} verses processed (Updated: {updated_count}, Added: {added_count}, Skipped: {skipped_count})")
        
    except Exception as e:
        session.rollback()
        print(f"Error during import: {e}")
        raise
    finally:
        session.close()

def main():
    parser = argparse.ArgumentParser(
        description="Import KJV with Strong's codes to database",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python import_kjv_with_strong_to_db.py kjv_strongs.json --list-books
  python import_kjv_with_strong_to_db.py kjv_strongs.json 1 10 gen
  python import_kjv_with_strong_to_db.py kjv_strongs.json 1 10 gen --overwrite
  python import_kjv_with_strong_to_db.py kjv_strongs.json 2 11 exo --overwrite
  python import_kjv_with_strong_to_db.py kjv_strongs.json 1 10 gen --overwrite --quiet

Note: source_book_id is the book ID in the JSON file, target_book_id is the book ID in the database.

JSON file format (from analyze_kjv_strongs.py):
{
  "metadata": {...},
  "verses": [
    {
      "book": 1,
      "book_name": "Genesis",
      "chapter": 1,
      "verse": 1,
      "text": "In the beginning{H7225} God{H430} created{H1254}..."
    }
  ]
}
        """
    )
    
    parser.add_argument(
        'file_path',
        help='Path to the KJV JSON file with Strong\'s codes'
    )
    
    parser.add_argument(
        'source_book_id',
        type=int,
        nargs='?',
        help='Source book ID in JSON file (required unless --list-books)'
    )
    
    parser.add_argument(
        'target_book_id',
        type=int,
        nargs='?',
        help='Target book ID in database (required unless --list-books)'
    )
    
    parser.add_argument(
        'book_abbrev',
        nargs='?',
        help='Book abbreviation (for reference only, required unless --list-books)'
    )
    
    parser.add_argument(
        '--overwrite',
        action='store_true',
        help='Overwrite existing verses (default: skip existing)'
    )
    
    parser.add_argument(
        '--quiet',
        action='store_true',
        help='Quiet mode - minimal output'
    )
    
    parser.add_argument(
        '--list-books',
        action='store_true',
        help='List available books in the file and exit'
    )
    
    args = parser.parse_args()
    
    # Handle list-books option
    if args.list_books:
        list_available_books(args.file_path)
        return
    
    # Check required arguments for import
    if args.source_book_id is None or args.target_book_id is None or args.book_abbrev is None:
        parser.error("source_book_id, target_book_id and book_abbrev are required for import (use --list-books to see available books)")
    
    import_kjv_with_strongs(args.file_path, args.source_book_id, args.target_book_id, args.book_abbrev, args.overwrite, args.quiet)

if __name__ == '__main__':
    main()
