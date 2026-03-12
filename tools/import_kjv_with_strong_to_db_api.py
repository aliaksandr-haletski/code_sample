"""
KJV Import Script with Strong's Codes - API Version

This script imports KJV (King James Version) with Strong's codes to database via API.

Usage Examples:
    # List available books in the JSON file
    python import_kjv_with_strong_to_db_api.py kjv_strongs.json --list-books

    # Import Genesis (book 1 from JSON to book 10 in database)
    python import_kjv_with_strong_to_db_api.py kjv_strongs.json 1 10 gen

    # Import with overwrite existing verses
    python import_kjv_with_strong_to_db_api.py kjv_strongs.json 1 10 gen --overwrite

    # Import Exodus (book 2 from JSON to book 11 in database)
    python import_kjv_with_strong_to_db_api.py kjv_strongs.json 2 11 exo --overwrite

    # Quiet mode - minimal output
    python import_kjv_with_strong_to_db_api.py kjv_strongs.json 1 10 gen --overwrite --quiet

    # Use custom API base URL
    python import_kjv_with_strong_to_db_api.py kjv_strongs.json 1 10 gen --api-base-url "http://localhost:8000"

    # Enable SSL verification (default is disabled for self-signed certificates)
    VERIFY_SSL=true python import_kjv_with_strong_to_db_api.py kjv_strongs.json 1 10 gen

    # Clean all brackets including comments like {was}
    python import_kjv_with_strong_to_db_api.py kjv_strongs.json 1 10 gen --clean-all-brackets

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

import json
import sys
import argparse
import os
import asyncio
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import httpx
from tqdm import tqdm


# --- API Configuration ---
def get_api_base_url():
    """
    Get API base URL from environment variables or use default local configuration
    """
    return os.getenv('API_BASE_URL', 'http://localhost:8000')


API_BASE_URL = get_api_base_url()


class APIClient:
    """
    Client for interacting with the Study Platform API
    """

    def __init__(self, base_url: str = None):
        self.base_url = base_url or API_BASE_URL
        # Normalize base_url to use HTTPS if it's an external URL
        if self.base_url.startswith("http://") and "localhost" not in self.base_url and "127.0.0.1" not in self.base_url:
            self.base_url = self.base_url.replace("http://", "https://", 1)
        
        # Check if SSL verification should be enabled via environment variable
        verify_ssl = os.getenv('VERIFY_SSL', 'false').lower() == 'true'
        
        if not verify_ssl:
            print("Warning: SSL certificate verification is disabled. Set VERIFY_SSL=true to enable.")
        
        # Use follow_redirects=False for POST requests to avoid method change to GET
        self.client = httpx.AsyncClient(timeout=30.0, follow_redirects=False, verify=verify_ssl)

    async def close(self):
        """Close the HTTP client"""
        await self.client.aclose()

    async def get_book(self, book_id: int) -> Optional[Dict]:
        """
        Get book information from API
        """
        try:
            response = await self.client.get(
                f"{self.base_url}/api/v1/books/{book_id}"
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            if e.response.status_code == 404:
                return None
            print(f"Error fetching book {book_id}: {e}")
            return None

    async def create_book(self, book_id: int, name: str, code: str, order: int) -> Optional[Dict]:
        """
        Create a new book via API
        """
        try:
            book_data = {
                "id": book_id,
                "name": name,
                "code": code,
                "order": order
            }

            response = await self.client.post(
                f"{self.base_url}/api/v1/books/",
                json=book_data
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            print(f"Error creating book {book_id}: {e}")
            return None

    async def get_chapter(self, book_id: int, chapter_number: int) -> Optional[Dict]:
        """
        Get chapter information from API
        """
        try:
            print(f"book_id: {book_id=}, order: {chapter_number=}")
            response = await self.client.get(
                f"{self.base_url}/api/v1/chapters/",
                params={"book_id": book_id, "order": chapter_number}
            )
            response.raise_for_status()
            data = response.json()

            if data.get("items"):
                # Find the exact chapter by order
                for chapter in data["items"]:
                    if chapter.get("order") == chapter_number:
                        return chapter
                # If no exact match found, return the first one (fallback)
                return data["items"][0]
            return None
        except httpx.HTTPError as e:
            print(f"Error fetching chapter {chapter_number}: {e}")
            return None

    async def create_chapter(self, book_id: int, chapter_number: int) -> Optional[Dict]:
        """
        Create a new chapter via API
        """
        try:
            chapter_data = {
                "name": str(chapter_number),
                "order": chapter_number,
                "book_id": book_id
            }

            # Use normalized base_url (already HTTPS) and ensure no trailing slash
            url = f"{self.base_url}/api/v1/chapters/"
            
            # Make POST request without following redirects to avoid method change
            response = await self.client.post(
                url,
                json=chapter_data
            )
            
            # Check if we got a redirect (status 301, 302, 307, 308)
            if response.status_code in (301, 302, 307, 308):
                # If redirected, make another POST request to the redirect location
                redirect_url = response.headers.get("Location")
                if redirect_url:
                    # Make absolute URL if relative
                    if redirect_url.startswith("/"):
                        from urllib.parse import urlparse
                        parsed = urlparse(self.base_url)
                        redirect_url = f"{parsed.scheme}://{parsed.netloc}{redirect_url}"
                    # Make POST request to redirect URL (preserving POST method)
                    response = await self.client.post(
                        redirect_url,
                        json=chapter_data
                    )
            
            response.raise_for_status()
            result = response.json()
            
            # Verify that result is a dict and has 'id' field
            if isinstance(result, dict):
                if 'id' in result:
                    return result
                elif 'items' in result:
                    # Got paginated response instead of single object - this shouldn't happen
                    print(f"ERROR: POST to create chapter returned paginated response. Status: {response.status_code}, URL: {response.url}")
                    print(f"This suggests the request was redirected to GET endpoint or the endpoint is wrong.")
                    # Try to find the chapter in the paginated response as fallback
                    if result.get("items"):
                        for chapter in result["items"]:
                            if isinstance(chapter, dict):
                                chapter_order = chapter.get("order")
                                chapter_book_id = chapter.get("book_id")
                                if chapter_order == chapter_number and chapter_book_id == book_id:
                                    if 'id' in chapter:
                                        print(f"Found chapter in paginated response: {chapter}")
                                        return chapter
                    return None
                else:
                    print(f"Warning: Created chapter {chapter_number} but response missing 'id' field. Response: {result}")
                    return result
            else:
                print(f"Warning: Unexpected response format from create_chapter: {type(result)} - {result}")
                return None
        except httpx.HTTPError as e:
            print(f"Error creating chapter {chapter_number}: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"Response status: {e.response.status_code}, URL: {e.response.url}")
                try:
                    error_detail = e.response.json()
                    print(f"Error details: {error_detail}")
                except:
                    print(f"Error response text: {e.response.text}")
            return None
        except Exception as e:
            print(f"Unexpected error creating chapter {chapter_number}: {e}")
            return None

    async def get_verse(self, book_id: int, chapter_number: int, verse_number: int, multiple_results_report: list = None) -> Optional[Dict]:
        """
        Get verse information from API
        """
        try:
            response = await self.client.get(
                f"{self.base_url}/api/v1/verses/",
                params={
                    "book_id": book_id,
                    "chapter_order": chapter_number,
                    "order": verse_number
                }
            )
            response.raise_for_status()
            data = response.json()

            if data.get("items"):
                # Check for multiple results if report is provided
                if multiple_results_report is not None and len(data["items"]) > 1:
                    multiple_results_report.append({
                        "filter": f"book_id={book_id}&chapter_order={chapter_number}&order={verse_number}",
                        "count": len(data["items"]),
                        "verse_ids": [item["id"] for item in data["items"]],
                        "chapter": chapter_number,
                        "verse": verse_number
                    })
                    print(f"WARNING: Multiple verses found for {chapter_number}:{verse_number} - {len(data['items'])} results")

                # Find the exact verse by order
                for verse in data["items"]:
                    if verse.get("order") == verse_number:
                        return verse
                # If no exact match found, return the first one (fallback)
                return data["items"][0]
            return None
        except httpx.HTTPError as e:
            print(f"Error fetching verse {chapter_number}:{verse_number}: {e}")
            return None

    async def create_verse(self, book_id: int, chapter_id: int, verse_number: int,
                          verse_text: str, json_data: Dict) -> Optional[Dict]:
        """
        Create a new verse via API
        """
        try:
            verse_data = {
                "name": str(verse_number),
                "number": verse_number,
                "order": verse_number,
                "book_id": book_id,
                "chapter_id": chapter_id,
                "text": verse_text,
                "json_data": json_data
            }

            response = await self.client.post(
                f"{self.base_url}/api/v1/verses/",
                json=verse_data
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            print(f"Error creating verse {verse_number}: {e}")
            return None

    async def get_verse_by_id(self, verse_id: int) -> Optional[Dict]:
        """
        Get verse information by ID from API
        """
        try:
            response = await self.client.get(
                f"{self.base_url}/api/v1/verses/{verse_id}"
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            print(f"Error fetching verse {verse_id}: {e}")
            return None

    async def update_verse_json(self, verse_id: int, clean_text: str, json_data: Dict) -> bool:
        """
        Update verse text and JSON data via API
        """
        try:
            # First get the current verse data
            current_verse = await self.get_verse_by_id(verse_id)
            if not current_verse:
                print(f"Verse {verse_id} not found")
                return False

            # Update text and json_data fields while keeping other fields
            update_data = {
                "name": current_verse["name"],
                "number": current_verse["number"],
                "order": current_verse["order"],
                "text": clean_text,  # Updated clean text
                "json_data": json_data,  # Updated JSON data
                "book_id": current_verse["book_id"],
                "chapter_id": current_verse["chapter_id"]
            }

            response = await self.client.put(
                f"{self.base_url}/api/v1/verses/{verse_id}",
                json=update_data
            )
            response.raise_for_status()
            return True
        except httpx.HTTPError as e:
            print(f"Error updating verse {verse_id}: {e}")
            return False


def extract_strongs_mapping(text: str, clean_all_brackets: bool = False):
    """
    Extract Strong's codes from text and create mapping with positions.
    This function is copied from analyze_kjv_strongs.py

    Args:
        text: Original text with Strong's codes
        clean_all_brackets: If True, remove all content in curly brackets {}.
                           If False, only remove Strong's codes {H1234} and morphological codes {(H1234)}
    """
    # Pattern to match Strong's codes: {H1234} or {G1234}
    strongs_pattern = r'\{([HG]\d+)\}'

    # Pattern to match morphological codes: {(H8799)} or {(G1234)}
    morph_pattern = r'\{\([HG]\d+\)\}'

    # Pattern to match any content in curly brackets (for cleaning all brackets)
    all_brackets_pattern = r'\{[^}]*\}'

    # Create clean text by removing Strong's codes and morphological codes
    if clean_all_brackets:
        # Remove all content in curly brackets
        clean_text = re.sub(all_brackets_pattern, '', text)
    else:
        # Remove only Strong's codes and morphological codes
        clean_text = re.sub(strongs_pattern, '', text)
        clean_text = re.sub(morph_pattern, '', clean_text)

    # Clean up multiple spaces and normalize whitespace
    clean_text = re.sub(r'\s+', ' ', clean_text)  # Replace multiple spaces with single space
    clean_text = clean_text.strip()  # Remove leading/trailing whitespace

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


async def import_kjv_with_strongs(file_path: str, source_book_id: int, target_book_id: int, book_abbrev: str, overwrite: bool = False, quiet: bool = False, clean_all_brackets: bool = False, multiple_results_report: list = None):
    """
    Import KJV with Strong's codes to database via API.

    Args:
        file_path: Path to the KJV JSON file with Strong's codes
        source_book_id: Book ID in the JSON file (for filtering)
        target_book_id: Book ID in the database (for storage)
        book_abbrev: Book abbreviation for selection
        overwrite: Whether to overwrite existing verses
        quiet: Whether to use quiet mode (minimal output)
        clean_all_brackets: Whether to remove all content in curly brackets {} (default: False)
    """
    if multiple_results_report is None:
        multiple_results_report = []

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
        print(f"  Clean all brackets: {clean_all_brackets}")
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

    client = APIClient()
    try:
        # Check if target book exists, create if not
        book_obj = await client.get_book(target_book_id)
        if not book_obj:
            # Get book name from metadata or use abbreviation
            book_name = metadata.get('name', book_abbrev.title())
            book_obj = await client.create_book(
                book_id=target_book_id,
                name=book_name,
                code=book_abbrev.lower(),
                order=target_book_id
            )
            if book_obj:
                print(f"Created new book: {book_name} (ID: {target_book_id})")
            else:
                print(f"Failed to create book: {book_name}")
                return
        else:
            print(f"Using existing book: {book_obj['name']} (ID: {target_book_id})")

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
            chapter_obj = await client.get_chapter(target_book_id, chapter_num)

            if not chapter_obj:
                chapter_obj = await client.create_chapter(target_book_id, chapter_num)
                if not chapter_obj:
                    print(f"Failed to create chapter {chapter_num}")
                    continue
                
                # Verify chapter_obj has 'id' field after creation
                if isinstance(chapter_obj, dict) and 'id' not in chapter_obj:
                    print(f"ERROR: Created chapter {chapter_num} but response missing 'id' field. Response: {chapter_obj}")
                    continue
                
                if not quiet:
                    chapter_id = chapter_obj.get('id') if isinstance(chapter_obj, dict) else getattr(chapter_obj, 'id', 'unknown')
                    print(f"Created new chapter {chapter_num} (ID: {chapter_id})")
            else:
                # Verify chapter_obj has 'id' field
                if isinstance(chapter_obj, dict) and 'id' not in chapter_obj:
                    print(f"ERROR: Retrieved chapter {chapter_num} but response missing 'id' field. Response: {chapter_obj}")
                    continue
                
                if not quiet:
                    chapter_id = chapter_obj.get('id') if isinstance(chapter_obj, dict) else getattr(chapter_obj, 'id', 'unknown')
                    print(f"Using existing chapter {chapter_num} (ID: {chapter_id})")

            # Process verses in this chapter
            for verse_data in chapter_verses:
                try:
                    verse_num = verse_data.get('verse', 0)
                    original_text = verse_data.get('text', '')
                    verse_chapter = verse_data.get('chapter', 0)

                    # Debug: Check if verse chapter matches current chapter
                    if verse_chapter != chapter_num:
                        if not quiet:
                            print(f"WARNING: Verse {verse_num} has chapter {verse_chapter} but we're processing chapter {chapter_num}")

                    # Extract clean text and Strong's mapping
                    clean_text, strongs_mapping = extract_strongs_mapping(original_text, clean_all_brackets)

                    # Generate JSON data
                    json_data = generate_json_data(verse_data, clean_text, strongs_mapping)

                    # Check if verse already exists
                    existing_verse = await client.get_verse(target_book_id, chapter_num, verse_num, multiple_results_report)

                    if existing_verse:
                        if overwrite:
                            # Update existing verse
                            success = await client.update_verse_json(existing_verse["id"], clean_text, json_data)
                            if success:
                                updated_count += 1
                            else:
                                print(f"Failed to update verse {chapter_num}:{verse_num}")
                        else:
                            skipped_count += 1
                    else:
                        # Create new verse
                        # Get chapter_id safely
                        if isinstance(chapter_obj, dict):
                            chapter_id = chapter_obj.get("id")
                        elif hasattr(chapter_obj, "id"):
                            chapter_id = chapter_obj.id
                        else:
                            chapter_id = None
                        
                        if not chapter_id:
                            print(f"ERROR: Could not get chapter_id from chapter_obj for chapter {chapter_num}. chapter_obj type: {type(chapter_obj)}, value: {chapter_obj}")
                            continue
                        
                        verse_obj = await client.create_verse(
                            book_id=target_book_id,
                            chapter_id=chapter_id,
                            verse_number=verse_num,
                            verse_text=clean_text,
                            json_data=json_data
                        )
                        if verse_obj:
                            added_count += 1
                            if not quiet:
                                print(f"Created verse {chapter_num}:{verse_num} (ID: {verse_obj.get('id', 'unknown')})")
                        else:
                            print(f"Failed to create verse {chapter_num}:{verse_num}")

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
                    raise

        # Close progress bar
        pbar.close()

        if not quiet:
            print(f"\nImport completed successfully!")
            print(f"Total verses processed: {len(verses)}")
            print(f"  - Updated: {updated_count}")
            print(f"  - Added: {added_count}")
            print(f"  - Skipped: {skipped_count}")
        else:
            print(f"Import completed: {len(verses)} verses processed (Updated: {updated_count}, Added: {added_count}, Skipped: {skipped_count})")

        # Print multiple results report
        if multiple_results_report:
            print(f"\n=== MULTIPLE RESULTS REPORT ===")
            print(f"Found {len(multiple_results_report)} filters that returned multiple verses:")
            for report in multiple_results_report:
                print(f"  Filter: {report['filter']}")
                print(f"  Chapter:Verse: {report['chapter']}:{report['verse']}")
                print(f"  Count: {report['count']} verses")
                print(f"  Verse IDs: {report['verse_ids']}")
                print()
        else:
            print(f"\n=== MULTIPLE RESULTS REPORT ===")
            print("No multiple results found - all filters returned unique verses.")

    except Exception as e:
        print(f"Error during import: {e}")
        raise
    finally:
        await client.close()


async def main():
    parser = argparse.ArgumentParser(
        description="Import KJV with Strong's codes to database via API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python import_kjv_with_strong_to_db_api.py kjv_strongs.json --list-books
  python import_kjv_with_strong_to_db_api.py kjv_strongs.json 1 10 gen
  python import_kjv_with_strong_to_db_api.py kjv_strongs.json 1 10 gen --overwrite
  python import_kjv_with_strong_to_db_api.py kjv_strongs.json 2 11 exo --overwrite
  python import_kjv_with_strong_to_db_api.py kjv_strongs.json 1 10 gen --overwrite --quiet
  python import_kjv_with_strong_to_db_api.py kjv_strongs.json 1 10 gen --api-base-url "http://localhost:8000"
  VERIFY_SSL=true python import_kjv_with_strong_to_db_api.py kjv_strongs.json 1 10 gen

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

    parser.add_argument(
        '--api-base-url',
        type=str,
        help='Custom API base URL (overrides environment variables)'
    )

    parser.add_argument(
        '--clean-all-brackets',
        action='store_true',
        help='Remove all content in curly brackets {} (including non-Strong\'s comments like {was})'
    )

    args = parser.parse_args()

    # Statistics for multiple results tracking
    multiple_results_report = []

    # Override API_BASE_URL if custom URL provided
    if args.api_base_url:
        global API_BASE_URL
        API_BASE_URL = args.api_base_url

    # Handle list-books option
    if args.list_books:
        list_available_books(args.file_path)
        return

    # Check required arguments for import
    if args.source_book_id is None or args.target_book_id is None or args.book_abbrev is None:
        parser.error("source_book_id, target_book_id and book_abbrev are required for import (use --list-books to see available books)")

    await import_kjv_with_strongs(args.file_path, args.source_book_id, args.target_book_id, args.book_abbrev, args.overwrite, args.quiet, args.clean_all_brackets, multiple_results_report)


if __name__ == '__main__':
    asyncio.run(main())
