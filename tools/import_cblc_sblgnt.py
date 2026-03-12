"""
SBLGNT Import Script - API Version

This script imports SBLGNT (SBL Greek New Testament) books from CenterBLC/SBLGNT corpus
to database via API with clause-by-clause analysis.

Usage Examples:
    # List all available books in SBLGNT corpus
    python import_cblc_sblgnt.py --list-books

    # Test mode - show clause analysis for first 10 verses without saving to DB
    python import_cblc_sblgnt.py Matthew 1 --test-only --max-test-verses 10 --max-verses 3

    # Test mode with lemma and detailed word breakdown
    python import_cblc_sblgnt.py Matthew 1 --test-only --max-test-verses 5 --max-verses 3 --show-lemma --show-word-details

    # Test mode with gloss (translation/meaning) for words
    python import_cblc_sblgnt.py Matthew 1 --test-only --max-test-verses 5 --max-verses 3 --show-gloss

    # Test mode with Strong's numbers
    python import_cblc_sblgnt.py Matthew 1 --test-only --max-test-verses 5 --max-verses 3 --show-strongs

    # Test mode with morphological analysis
    python import_cblc_sblgnt.py Matthew 1 --test-only --max-test-verses 5 --max-verses 3 --show-morph

    # Test mode with all analysis options and JSON export
    python import_cblc_sblgnt.py Matthew 1 --test-only --max-test-verses 5 --max-verses 3 --show-lemma --show-gloss --show-strongs --show-morph --show-word-details --save-json

    # Full import with JSON export
    python import_cblc_sblgnt.py Matthew 1 --save-json --json-file matthew_analysis.json

    # Update JSON data for existing verses only
    python import_cblc_sblgnt.py Matthew 1 --update-json-only --show-lemma --show-gloss --show-strongs --show-morph

    # Use custom API base URL
    python import_cblc_sblgnt.py Matthew 1 --api-base-url "http://localhost:8000" --test-only

    # Explore available fields in SBLGNT
    python import_cblc_sblgnt.py Matthew 1 --explore-fields

    # Full import with clause analysis for first 5 verses
    python import_cblc_sblgnt.py Matthew 1 --max-verses 5
"""

import sys
import argparse
import json
import os
import asyncio
from tf.app import use
import httpx
from typing import Dict, List, Optional, Tuple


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
        
        # Check if SSL verification should be enabled via environment variable
        verify_ssl = os.getenv('VERIFY_SSL', 'false').lower() == 'true'
        
        if not verify_ssl:
            print("Warning: SSL certificate verification is disabled. Set VERIFY_SSL=true to enable.")
        
        self.client = httpx.AsyncClient(timeout=30.0, follow_redirects=True, verify=verify_ssl)
    
    async def close(self):
        """Close the HTTP client"""
        await self.client.aclose()
    
    async def get_chapter(self, book_id: int, chapter_number: int) -> Optional[Dict]:
        """
        Get chapter information from API
        """
        try:
            response = await self.client.get(
                f"{self.base_url}/api/v1/chapters",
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
            
            response = await self.client.post(
                f"{self.base_url}/api/v1/chapters",
                json=chapter_data
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            print(f"Error creating chapter {chapter_number}: {e}")
            return None
    
    async def get_verse(self, book_id: int, chapter_number: int, verse_number: int) -> Optional[Dict]:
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
                f"{self.base_url}/api/v1/verses",
                json=verse_data
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            print(f"Error creating verse {verse_number}: {e}")
            return None
    
    async def update_verse_json(self, verse_id: int, json_data: Dict) -> bool:
        """
        Update verse JSON data via API
        """
        try:
            # First get the current verse data
            current_verse = await self.get_verse_by_id(verse_id)
            if not current_verse:
                print(f"Verse {verse_id} not found")
                return False
            
            # Update only the json_data field
            update_data = {
                "name": current_verse["name"],
                "number": current_verse["number"],
                "order": current_verse["order"],
                "text": current_verse["text"],
                "json_data": json_data,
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


def print_verse_with_clauses(verse_node, verse_text, chapter_num, verse_num, show_word_details=False, show_lemma=False, show_gloss=False, show_strongs=False, show_morph=False):
    """
    Print verse with clause-by-clause breakdown and coordinates
    """
    print(f"\n=== {chapter_num}:{verse_num} ===")
    print(f"Full text: {verse_text}")
    print(f"Length: {len(verse_text)} characters")
    print("\nClauses:")
    
    try:
        # Get clauses for this verse
        clauses = L.d(verse_node, otype="clause")
        
        current_pos = 0
        for i, clause in enumerate(clauses, 1):
            clause_text = T.text(clause, fmt="text-orig-full")
            
            # Find clause position in verse text
            start_pos = verse_text.find(clause_text, current_pos)
            if start_pos == -1:
                # Try to find with some tolerance for whitespace differences
                clause_clean = clause_text.strip()
                verse_clean = verse_text.replace(' ', '').replace('\n', '')
                clause_clean_no_spaces = clause_clean.replace(' ', '').replace('\n', '')
                
                start_pos = verse_clean.find(clause_clean_no_spaces, current_pos)
                if start_pos != -1:
                    # Adjust for original text spacing
                    start_pos = verse_text.find(clause_clean, current_pos)
            
            if start_pos != -1:
                end_pos = start_pos + len(clause_text)
                current_pos = end_pos
                
                print(f"  Clause {i}: [{start_pos}:{end_pos}]")
                print(f"    Text: {clause_text}")
                
                if show_word_details:
                    # Get words in this clause
                    words = L.d(clause, otype="word")
                    for j, word in enumerate(words, 1):
                        word_text = T.text(word, fmt="text-orig-full")
                        word_info = f"    Word {j}: {word_text}"
                        
                        if show_lemma and hasattr(F, 'lemma') and F.lemma.v(word):
                            lemma_val = F.lemma.v(word)
                            if lemma_val:
                                word_info += f" [lemma: {lemma_val}]"
                        
                        if show_gloss and hasattr(F, 'gloss') and F.gloss.v(word):
                            gloss_val = F.gloss.v(word)
                            if gloss_val:
                                word_info += f" [gloss: {gloss_val}]"
                        
                        if show_strongs and hasattr(F, 'strongs') and F.strongs.v(word):
                            strongs_val = F.strongs.v(word)
                            if strongs_val:
                                word_info += f" [strongs: {strongs_val}]"
                        
                        if show_morph:
                            morph_parts = []
                            if hasattr(F, 'case') and F.case.v(word):
                                case_val = F.case.v(word)
                                if case_val:
                                    morph_parts.append(f"case:{case_val}")
                            if hasattr(F, 'gn') and F.gn.v(word):
                                gn_val = F.gn.v(word)
                                if gn_val:
                                    morph_parts.append(f"gn:{gn_val}")
                            if hasattr(F, 'nu') and F.nu.v(word):
                                nu_val = F.nu.v(word)
                                if nu_val:
                                    morph_parts.append(f"nu:{nu_val}")
                            if hasattr(F, 'mood') and F.mood.v(word):
                                mood_val = F.mood.v(word)
                                if mood_val:
                                    morph_parts.append(f"mood:{mood_val}")
                            if hasattr(F, 'tense') and F.tense.v(word):
                                tense_val = F.tense.v(word)
                                if tense_val:
                                    morph_parts.append(f"tense:{tense_val}")
                            if hasattr(F, 'voice') and F.voice.v(word):
                                voice_val = F.voice.v(word)
                                if voice_val:
                                    morph_parts.append(f"voice:{voice_val}")
                            if hasattr(F, 'ps') and F.ps.v(word):
                                ps_val = F.ps.v(word)
                                if ps_val:
                                    morph_parts.append(f"ps:{ps_val}")
                            if hasattr(F, 'degree') and F.degree.v(word):
                                degree_val = F.degree.v(word)
                                if degree_val:
                                    morph_parts.append(f"degree:{degree_val}")
                            
                            if morph_parts:
                                word_info += f" [morph: {'|'.join(morph_parts)}]"
                        
                        print(word_info)
            else:
                print(f"  Clause {i}: Could not locate clause in verse text")
    
    except Exception as e:
        print(f"      Error processing clauses: {e}")


async def update_json_data_mode(book_node, book_id, show_lemma, show_gloss, show_strongs, show_morph, save_json, json_file, multiple_results_report):
    """
    Update JSON data for existing verses in database via API
    """
    client = APIClient()
    json_data = []
    verses_processed = 0
    verses_updated = 0
    verses_already_exist = 0
    verses_not_found = 0
    verses_empty_phrases = 0
    empty_phrases_details = []

    try:
        print(f"-- Mode: UPDATE JSON DATA ONLY")
        print(f"-- Processing all verses in {book_node}...")

        for i, verse in enumerate(L.d(book_node, otype="verse")):
            section = T.sectionFromNode(verse)
            chapter_num = section[-2] if len(section) >= 2 else None
            verse_num = section[-1] if len(section) >= 1 else None
            
            if chapter_num is None or verse_num is None:
                continue
                
            verse_text = T.text(verse, fmt="text-orig-full")

            # Debug: Print verse info
            if i < 10:  # Only for first 10 verses
                print(f"DEBUG: Verse {i}: TF node={verse}, section={section}, chapter={chapter_num}, verse={verse_num}")
                print(f"DEBUG: Text preview: {verse_text[:50]}...")

            # Collect JSON data for this verse
            verse_json, error_reason = collect_verse_json_data(verse, verse_text, chapter_num, verse_num, show_lemma, show_gloss, show_strongs, show_morph)

            # Check if phrases are empty
            if not verse_json.get("phrases") or len(verse_json.get("phrases", [])) == 0:
                verses_empty_phrases += 1
                empty_phrases_details.append({
                    "chapter": chapter_num,
                    "verse": verse_num,
                    "reason": error_reason or "Unknown reason"
                })

            # Check and update in database via API
            exists, status = await check_and_update_verse_json_data_api(client, book_id, chapter_num, verse_num, verse_json, multiple_results_report)

            if exists:
                if status == "updated":
                    verses_updated += 1
                    print(f"Updated JSON for {chapter_num}:{verse_num}")
                elif status == "already_exists":
                    verses_already_exist += 1
            else:
                if status == "not_found":
                    verses_not_found += 1
                    print(f"Verse {chapter_num}:{verse_num} not found in database")

            # Collect for JSON file if requested
            if save_json:
                json_data.append(verse_json)

            verses_processed += 1

            # Show progress every 100 verses
            if verses_processed % 100 == 0:
                print(f"Progress: {verses_processed} verses processed...")

        print(f"\n=== Update Summary ===")
        print(f"Total verses processed: {verses_processed}")
        print(f"Verses updated: {verses_updated}")
        print(f"Verses already had JSON: {verses_already_exist}")
        print(f"Verses not found: {verses_not_found}")
        print(f"Verses with empty phrases: {verses_empty_phrases}")
        if verses_empty_phrases > 0:
            print(f"\n=== Verses with Empty Phrases Details ===")
            for detail in empty_phrases_details:
                print(f"  {detail['chapter']}:{detail['verse']} - {detail['reason']}")

        # Save JSON file if requested
        if save_json:
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, ensure_ascii=False, indent=2)
            print(f"JSON data saved to {json_file}")

    finally:
        await client.close()


async def check_and_update_verse_json_data_api(client: APIClient, book_id: int, chapter_num: int, verse_num: int, verse_json_data: Dict, multiple_results_report: list) -> Tuple[bool, str]:
    """
    Check if verse exists in database via API and update json_data if missing or different
    """
    try:
        # Find existing verse via API
        existing_verse = await client.get_verse(book_id, chapter_num, verse_num)

        if existing_verse:
            # Check if json_data is missing or different
            current_json = existing_verse.get("json_data")
            if not current_json or current_json != verse_json_data:
                success = await client.update_verse_json(existing_verse["id"], verse_json_data)
                if success:
                    return True, "updated"
                else:
                    return True, "error"
            else:
                return True, "already_exists"
        else:
            return False, "not_found"

    except Exception as e:
        print(f"Error checking/updating verse {chapter_num}:{verse_num}: {e}")
        return False, "error"


def collect_verse_json_data(verse_node, verse_text, chapter_num, verse_num, show_lemma=False, show_gloss=False, show_strongs=False, show_morph=False):
    """
    Collect JSON data for a verse with all clause and word analysis
    Returns tuple: (verse_data, error_reason)
    error_reason is None if phrases were collected successfully, otherwise contains error description
    """
    verse_data = {
        "chapter": chapter_num,
        "verse": verse_num,
        "text": verse_text,
        "length": len(verse_text),
        "phrases": []
    }

    error_reason = None

    try:
        # Try to get clauses first
        clauses = L.d(verse_node, otype="clause")
        
        # If no clauses, try to get words directly from verse
        if not clauses:
            # Try alternative: get words directly from verse node
            words = L.d(verse_node, otype="word")
            if words:
                # Create phrase from direct words
                phrase_data = {
                    "phrase_number": 1,
                    "text": verse_text,
                    "start_position": 0,
                    "end_position": len(verse_text),
                    "words": []
                }
                
                global_word_number = 0
                for word in words:
                    global_word_number += 1
                    word_text = T.text(word, fmt="text-orig-full")
                    word_data = {
                        "word_number": global_word_number,
                        "text": word_text
                    }
                    
                    # Add analysis data if requested (same logic as below)
                    if show_lemma and hasattr(F, 'lemma') and F.lemma.v(word):
                        lemma_val = F.lemma.v(word)
                        if lemma_val:
                            word_data["lemma"] = lemma_val
                    
                    if hasattr(F, 'lemma_dictform') and F.lemma_dictform.v(word):
                        lemma_dictform_val = F.lemma_dictform.v(word)
                        if lemma_dictform_val:
                            word_data["lemma_dictform"] = lemma_dictform_val

                    if hasattr(F, 'translit') and F.translit.v(word):
                        translit_val = F.translit.v(word)
                        if translit_val:
                            word_data["translit"] = translit_val

                    if show_gloss and hasattr(F, 'gloss') and F.gloss.v(word):
                        gloss_val = F.gloss.v(word)
                        if gloss_val:
                            word_data["gloss"] = gloss_val

                    if show_strongs and hasattr(F, 'strongs') and F.strongs.v(word):
                        strongs_val = F.strongs.v(word)
                        if strongs_val:
                            word_data["strongs"] = strongs_val
                            first_strong = None
                            if isinstance(strongs_val, str):
                                first_strong = strongs_val.split(',')[0].split(';')[0].split()[0].strip()
                            elif isinstance(strongs_val, (list, tuple)) and len(strongs_val) > 0:
                                first_strong = str(strongs_val[0])
                            else:
                                first_strong = str(strongs_val)
                            
                            if first_strong:
                                first_strong = str(first_strong).strip()
                                if first_strong and not first_strong[0].isalpha():
                                    word_data["strong_id"] = "G" + first_strong
                                else:
                                    word_data["strong_id"] = first_strong

                    if show_morph:
                        morph_data = {}
                        if hasattr(F, 'case') and F.case.v(word):
                            case_val = F.case.v(word)
                            if case_val:
                                morph_data["case"] = case_val
                        if hasattr(F, 'gn') and F.gn.v(word):
                            gn_val = F.gn.v(word)
                            if gn_val:
                                morph_data["gender"] = gn_val
                        if hasattr(F, 'nu') and F.nu.v(word):
                            nu_val = F.nu.v(word)
                            if nu_val:
                                morph_data["number"] = nu_val
                        if hasattr(F, 'mood') and F.mood.v(word):
                            mood_val = F.mood.v(word)
                            if mood_val:
                                morph_data["mood"] = mood_val
                        if hasattr(F, 'tense') and F.tense.v(word):
                            tense_val = F.tense.v(word)
                            if tense_val:
                                morph_data["tense"] = tense_val
                        if hasattr(F, 'voice') and F.voice.v(word):
                            voice_val = F.voice.v(word)
                            if voice_val:
                                morph_data["voice"] = voice_val
                        if hasattr(F, 'ps') and F.ps.v(word):
                            ps_val = F.ps.v(word)
                            if ps_val:
                                morph_data["person"] = ps_val
                        if hasattr(F, 'degree') and F.degree.v(word):
                            degree_val = F.degree.v(word)
                            if degree_val:
                                morph_data["degree"] = degree_val
                        if hasattr(F, 'morph') and F.morph.v(word):
                            morph_val = F.morph.v(word)
                            if morph_val:
                                morph_data["morph"] = morph_val
                        if morph_data:
                            word_data["morphology"] = morph_data
                    
                    phrase_data["words"].append(word_data)
                
                if phrase_data["words"]:
                    verse_data["phrases"].append(phrase_data)
                    return verse_data, None
                else:
                    error_reason = f"No words found directly in verse {chapter_num}:{verse_num}"
                    return verse_data, error_reason
            else:
                error_reason = f"No clauses and no words found for verse {chapter_num}:{verse_num}"
                return verse_data, error_reason

        # Create a single phrase for all words from all clauses
        phrase_data = {
            "phrase_number": 1,
            "text": verse_text,
            "start_position": 0,
            "end_position": len(verse_text),
            "words": []
        }

        # Global word counter across all clauses
        global_word_number = 0

        # Process all clauses and add words to the single phrase
        for clause in clauses:
            # Get words in this clause
            words = L.d(clause, otype="word")
            for word in words:
                global_word_number += 1
                word_text = T.text(word, fmt="text-orig-full")
                word_data = {
                    "word_number": global_word_number,
                    "text": word_text
                }

                # Add analysis data if requested
                if show_lemma and hasattr(F, 'lemma') and F.lemma.v(word):
                    lemma_val = F.lemma.v(word)
                    if lemma_val:
                        word_data["lemma"] = lemma_val
                
                if hasattr(F, 'lemma_dictform') and F.lemma_dictform.v(word):
                    lemma_dictform_val = F.lemma_dictform.v(word)
                    if lemma_dictform_val:
                        word_data["lemma_dictform"] = lemma_dictform_val

                # Extract translit field if available
                if hasattr(F, 'translit') and F.translit.v(word):
                    translit_val = F.translit.v(word)
                    if translit_val:
                        word_data["translit"] = translit_val

                if show_gloss and hasattr(F, 'gloss') and F.gloss.v(word):
                    gloss_val = F.gloss.v(word)
                    if gloss_val:
                        word_data["gloss"] = gloss_val

                if show_strongs and hasattr(F, 'strongs') and F.strongs.v(word):
                    strongs_val = F.strongs.v(word)
                    if strongs_val:
                        word_data["strongs"] = strongs_val
                        # Extract first strong's number for strong_id field
                        first_strong = None
                        if isinstance(strongs_val, str):
                            # If it's a string, try to extract first value (split by comma, space, or semicolon)
                            first_strong = strongs_val.split(',')[0].split(';')[0].split()[0].strip()
                        elif isinstance(strongs_val, (list, tuple)) and len(strongs_val) > 0:
                            # If it's a list/tuple, take first element
                            first_strong = str(strongs_val[0])
                        else:
                            # If it's a single value, use it directly
                            first_strong = str(strongs_val)
                        
                        # Add prefix "G" if not present
                        if first_strong:
                            first_strong = str(first_strong).strip()
                            # Check if it starts with a letter (G, H, or other)
                            if first_strong and not first_strong[0].isalpha():
                                # If it doesn't start with a letter, add "G" prefix
                                word_data["strong_id"] = "G" + first_strong
                            else:
                                # If it already starts with a letter, use it as is
                                word_data["strong_id"] = first_strong

                if show_morph:
                    morph_data = {}

                    # Case
                    if hasattr(F, 'case') and F.case.v(word):
                        case_val = F.case.v(word)
                        if case_val:
                            morph_data["case"] = case_val

                    # Gender
                    if hasattr(F, 'gn') and F.gn.v(word):
                        gn_val = F.gn.v(word)
                        if gn_val:
                            morph_data["gender"] = gn_val

                    # Number
                    if hasattr(F, 'nu') and F.nu.v(word):
                        nu_val = F.nu.v(word)
                        if nu_val:
                            morph_data["number"] = nu_val

                    # Mood
                    if hasattr(F, 'mood') and F.mood.v(word):
                        mood_val = F.mood.v(word)
                        if mood_val:
                            morph_data["mood"] = mood_val

                    # Tense
                    if hasattr(F, 'tense') and F.tense.v(word):
                        tense_val = F.tense.v(word)
                        if tense_val:
                            morph_data["tense"] = tense_val

                    # Voice
                    if hasattr(F, 'voice') and F.voice.v(word):
                        voice_val = F.voice.v(word)
                        if voice_val:
                            morph_data["voice"] = voice_val

                    # Person
                    if hasattr(F, 'ps') and F.ps.v(word):
                        ps_val = F.ps.v(word)
                        if ps_val:
                            morph_data["person"] = ps_val

                    # Degree
                    if hasattr(F, 'degree') and F.degree.v(word):
                        degree_val = F.degree.v(word)
                        if degree_val:
                            morph_data["degree"] = degree_val

                    # Morphology (comprehensive tag)
                    if hasattr(F, 'morph') and F.morph.v(word):
                        morph_val = F.morph.v(word)
                        if morph_val:
                            morph_data["morph"] = morph_val

                    if morph_data:
                        word_data["morphology"] = morph_data

                phrase_data["words"].append(word_data)

        # Add the single phrase to verse_data
        if phrase_data["words"]:
            verse_data["phrases"].append(phrase_data)
        else:
            error_reason = f"No words found in clauses for verse {chapter_num}:{verse_num}"

    except Exception as e:
        # If there's an error collecting data, log it
        error_reason = f"Error collecting phrases for verse {chapter_num}:{verse_num}: {str(e)}"

    return verse_data, error_reason


async def import_verses_api(book_node, book_id, max_verses=None, test_only=False, max_test_verses=None,
                           show_word_details=False, show_lemma=False, show_gloss=False, show_strongs=False,
                           show_morph=False, save_json=False, json_file=None, multiple_results_report=None):
    """
    Import verses from SBLGNT via API
    """
    client = APIClient()
    json_data = []
    verses_created = 0
    verses_already_exist = 0
    verses_processed = 0
    verses_empty_phrases = 0
    empty_phrases_details = []

    try:
        print(f"-- Importing verses from {book_node}...")

        for i, verse in enumerate(L.d(book_node, otype="verse")):
            if max_verses and verses_processed >= max_verses:
                break

            section = T.sectionFromNode(verse)
            chapter_num = section[-2] if len(section) >= 2 else None
            verse_num = section[-1] if len(section) >= 1 else None
            
            if chapter_num is None or verse_num is None:
                continue

            verse_text = T.text(verse, fmt="text-orig-full")

            # Test mode - print analysis
            if test_only and verses_processed < max_test_verses:
                print_verse_with_clauses(verse, verse_text, chapter_num, verse_num, show_word_details,
                                        show_lemma, show_gloss, show_strongs, show_morph)

            # Collect JSON data
            verse_json, error_reason = collect_verse_json_data(verse, verse_text, chapter_num, verse_num,
                                                 show_lemma, show_gloss, show_strongs, show_morph)

            # Check if phrases are empty
            if not verse_json.get("phrases") or len(verse_json.get("phrases", [])) == 0:
                verses_empty_phrases += 1
                empty_phrases_details.append({
                    "chapter": chapter_num,
                    "verse": verse_num,
                    "reason": error_reason or "Unknown reason"
                })

            if not test_only:
                # Get or create chapter
                chapter = await client.get_chapter(book_id, chapter_num)
                if not chapter:
                    chapter = await client.create_chapter(book_id, chapter_num)
                
                if not chapter:
                    print(f"Error: Could not get or create chapter {chapter_num}")
                    continue

                # Check if verse already exists
                existing_verse = await client.get_verse(book_id, chapter_num, verse_num)
                
                if existing_verse:
                    verses_already_exist += 1
                    # Update JSON data if needed
                    await check_and_update_verse_json_data_api(client, book_id, chapter_num, verse_num, 
                                                               verse_json, multiple_results_report)
                else:
                    # Create new verse
                    verse_created = await client.create_verse(
                        book_id, chapter["id"], verse_num, verse_text, verse_json
                    )
                    if verse_created:
                        verses_created += 1
                        print(f"Created verse {chapter_num}:{verse_num}")

            # Collect for JSON file if requested
            if save_json:
                json_data.append(verse_json)

            verses_processed += 1

            # Show progress every 50 verses
            if verses_processed % 50 == 0:
                print(f"Progress: {verses_processed} verses processed...")

        print(f"\n=== Import Summary ===")
        print(f"Total verses processed: {verses_processed}")
        if not test_only:
            print(f"Verses created: {verses_created}")
            print(f"Verses already existed: {verses_already_exist}")
        print(f"Verses with empty phrases: {verses_empty_phrases}")
        if verses_empty_phrases > 0:
            print(f"\n=== Verses with Empty Phrases Details ===")
            for detail in empty_phrases_details:
                print(f"  {detail['chapter']}:{detail['verse']} - {detail['reason']}")

        # Save JSON file if requested
        if save_json:
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, ensure_ascii=False, indent=2)
            print(f"JSON data saved to {json_file}")

    finally:
        await client.close()


def list_available_books():
    """
    List all available books in SBLGNT corpus
    """
    print("\n=== Available books in SBLGNT corpus ===\n")
    
    try:
        # Get all books from SBLGNT using F.otype.s() which returns all nodes of a given type
        books = F.otype.s("book")
        
        if not books:
            print("No books found in corpus")
            return
        
        books_info = []
        for book_node in sorted(books):
            try:
                # Get book name from section
                section = T.sectionFromNode(book_node)
                if section and len(section) > 0:
                    book_name = str(section[0]) if section[0] is not None else "Unknown"
                else:
                    book_name = "Unknown"
                
                # Count verses in this book
                verses = L.d(book_node, otype="verse")
                verse_count = len(verses) if verses else 0
                
                books_info.append({
                    'name': book_name,
                    'node': book_node,
                    'verse_count': verse_count
                })
            except Exception as e:
                print(f"Error processing book node {book_node}: {e}")
                continue
        
        # Sort by book name, handling None values
        books_info.sort(key=lambda x: (x['name'] is None, x['name'] or ''))
        
        print(f"{'ID':<8} {'Book Name':<30} {'Verses':<10}")
        print("-" * 50)
        
        for book_info in books_info:
            book_id = book_info['node']
            book_name = book_info['name'] or "Unknown"
            verse_count = book_info['verse_count'] or 0
            print(f"{book_id:<8} {book_name:<30} {verse_count:<10}")
        
        print("-" * 50)
        print(f"\nTotal books: {len(books_info)}")
        total_verses = sum(b.get('verse_count', 0) or 0 for b in books_info)
        print(f"Total verses: {total_verses}")
        
        # Also print in JSON-like format for easy copy-paste
        print(f"\n=== Book names for use in script ===\n")
        for book_info in books_info:
            book_name = book_info['name'] or "Unknown"
            print(f'  "{book_name}"')
        
        print()
    
    except Exception as e:
        import traceback
        print(f"Error listing books: {e}")
        traceback.print_exc()


def explore_available_fields():
    """
    Explore available fields in SBLGNT corpus
    """
    print("=== Exploring SBLGNT Fields ===\n")
    
    try:
        # Get a sample verse
        sample_verse = next(L.d(None, otype="verse"))
        
        print(f"Sample verse node: {sample_verse}")
        print(f"Sample verse text: {T.text(sample_verse, fmt='text-orig-full')[:100]}...\n")
        
        # Get a sample word
        words = L.d(sample_verse, otype="word")
        if words:
            sample_word = words[0]
            print(f"Sample word node: {sample_word}")
            print(f"Sample word text: {T.text(sample_word, fmt='text-orig-full')}\n")
            
            print("Available word features:")
            for feature_name in F:
                if hasattr(F, feature_name):
                    feature_obj = getattr(F, feature_name)
                    if hasattr(feature_obj, 'v'):
                        value = feature_obj.v(sample_word)
                        if value:
                            print(f"  {feature_name}: {value}")
        
        # Get a sample clause
        clauses = L.d(sample_verse, otype="clause")
        if clauses:
            sample_clause = clauses[0]
            print(f"\nSample clause node: {sample_clause}")
            print(f"Sample clause text: {T.text(sample_clause, fmt='text-orig-full')[:100]}...\n")
            
            print("Available clause features:")
            for feature_name in F:
                if hasattr(F, feature_name):
                    feature_obj = getattr(F, feature_name)
                    if hasattr(feature_obj, 'v'):
                        value = feature_obj.v(sample_clause)
                        if value:
                            print(f"  {feature_name}: {value}")
    
    except Exception as e:
        print(f"Error exploring fields: {e}")


async def main():
    """
    Main function for fetching SBLGNT books via API
    """
    parser = argparse.ArgumentParser(description='Import SBLGNT books via API')
    parser.add_argument('book_name', type=str, nargs='?', help='Book name (e.g., Matthew, Mark, Luke)')
    parser.add_argument('book_id', type=int, nargs='?', help='Book ID in database')
    parser.add_argument('--list-books', action='store_true',
                       help='List all available books in SBLGNT corpus and exit')
    parser.add_argument('--test-only', action='store_true',
                       help='Test mode: show analysis without saving to database')
    parser.add_argument('--max-test-verses', type=int, default=10,
                       help='Maximum number of verses to process in test mode (default: 10)')
    parser.add_argument('--max-verses', type=int,
                       help='Maximum number of verses to import (for testing)')
    parser.add_argument('--show-word-details', action='store_true',
                       help='Show detailed word breakdown')
    parser.add_argument('--show-lemma', action='store_true',
                       help='Show lemma (dictionary form)')
    parser.add_argument('--show-gloss', action='store_true',
                       help='Show gloss (English translation)')
    parser.add_argument('--show-strongs', action='store_true',
                       help='Show Strong\'s numbers')
    parser.add_argument('--show-morph', action='store_true',
                       help='Show morphological analysis')
    parser.add_argument('--explore-fields', action='store_true',
                       help='Explore available fields in SBLGNT corpus')
    parser.add_argument('--save-json', action='store_true',
                       help='Save JSON data for each verse to a file')
    parser.add_argument('--json-file', type=str, default='verse_analysis.json',
                       help='Output JSON file name (default: verse_analysis.json)')
    parser.add_argument('--update-json-only', action='store_true',
                       help='Only update json_data field for existing verses, do not create new verses')
    parser.add_argument('--api-base-url', type=str,
                       help='Custom API base URL (overrides environment variables)')

    args = parser.parse_args()

    book_name = args.book_name
    book_id = args.book_id
    max_verses = args.max_verses
    test_only = args.test_only
    max_test_verses = args.max_test_verses
    show_word_details = args.show_word_details
    explore_fields = args.explore_fields
    show_lemma = args.show_lemma
    show_gloss = args.show_gloss
    show_strongs = args.show_strongs
    show_morph = args.show_morph
    save_json = args.save_json
    json_file = args.json_file
    update_json_only = args.update_json_only
    custom_api_base_url = args.api_base_url

    # Statistics for multiple results tracking
    multiple_results_report = []

    # Override API_BASE_URL if custom URL provided
    if custom_api_base_url:
        global API_BASE_URL
        API_BASE_URL = custom_api_base_url

    # Load SBLGNT data - this hoists L, T, F, etc. into global namespace
    A = use("CenterBLC/SBLGNT", version="2022", hoist=globals())
    
    # List books if requested
    if args.list_books:
        list_available_books()
        return
    
    # Check required arguments for import
    if book_name is None or book_id is None:
        parser.error("book_name and book_id are required for import (use --list-books to see available books)")
    
    book_node = T.nodeFromSection((book_name,))
    print(f"-- Book: {book_name}, book_id: {book_id}")
    print(f"-- Data version: {A.version}")
    print(f"-- API Base URL: {API_BASE_URL}")
    print(f"-- Mode: {'TEST ONLY (no database save)' if test_only else 'FULL IMPORT'}")
    if test_only:
        print(f"-- Max test verses: {max_test_verses}")

    # Explore fields if requested
    if explore_fields:
        explore_available_fields()
        return

    # Update JSON only mode
    if update_json_only:
        await update_json_data_mode(book_node, book_id, show_lemma, show_gloss, show_strongs, 
                                   show_morph, save_json, json_file, multiple_results_report)
        return

    # Import verses
    await import_verses_api(book_node, book_id, max_verses, test_only, max_test_verses,
                           show_word_details, show_lemma, show_gloss, show_strongs, show_morph,
                           save_json, json_file, multiple_results_report)

    # Print multiple results report if any
    if multiple_results_report:
        print("\n=== Multiple Results Report ===")
        for report in multiple_results_report:
            print(f"Filter: {report['filter']}")
            print(f"  Found {report['count']} verses")
            print(f"  Verse IDs: {report['verse_ids']}")


if __name__ == "__main__":
    asyncio.run(main())

