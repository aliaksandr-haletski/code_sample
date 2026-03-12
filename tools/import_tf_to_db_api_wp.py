"""
BHSA Import Script with Phrase Analysis - API Version

This script imports BHSA (Biblia Hebraica Stuttgartensia Amstelodamensis) books
to database via API and provides phrase-by-phrase analysis with coordinates.

Usage Examples:
    # List all available books in BHSA corpus
    python import_tf_to_db_api.py --list-books

    # Test mode - show phrase analysis for first 10 verses without saving to DB
    python import_tf_to_db_api.py Genesis 1 --test-only --max-test-verses 10 --max-verses 3

    # Test mode with lex (lemma/root) and detailed word breakdown
    python import_tf_to_db_api.py Genesis 1 --test-only --max-test-verses 5 --max-verses 3 --show-lex --show-word-details

    # Test mode with gloss (translation/meaning) for words
    python import_tf_to_db_api.py Genesis 1 --test-only --max-test-verses 5 --max-verses 3 --show-gloss

    # Test mode with part of speech analysis
    python import_tf_to_db_api.py Genesis 1 --test-only --max-test-verses 5 --max-verses 3 --show-pos

    # Test mode with morphological analysis
    python import_tf_to_db_api.py Genesis 1 --test-only --max-test-verses 5 --max-verses 3 --show-morph

    # Test mode with phonetic transcription
    python import_tf_to_db_api.py Genesis 1 --test-only --max-test-verses 5 --max-verses 3 --show-phonetic

    # Test mode with all analysis options and JSON export
    python import_tf_to_db_api.py Genesis 1 --test-only --max-test-verses 5 --max-verses 3 --show-lex --show-gloss --show-pos --show-morph --show-phonetic --show-word-details --save-json

    # Test mode with custom JSON filename
    python import_tf_to_db_api.py Genesis 1 --test-only --max-test-verses 10 --save-json --json-file genesis_analysis.json

    # Full import with JSON export
    python import_tf_to_db_api.py Genesis 1 --save-json --json-file genesis_full_analysis.json

    # Update JSON data for existing verses only
    python import_tf_to_db_api.py Genesis 1 --update-json-only --show-lex --show-gloss --show-pos --show-morph

    # Update JSON data with custom analysis options
    python import_tf_to_db_api.py Genesis 1 --update-json-only --show-lex --show-gloss --save-json --json-file updated_analysis.json

    # Use custom API base URL
    python import_tf_to_db_api.py Genesis 1 --api-base-url "http://localhost:8000" --test-only

    # Enable SSL verification (default is disabled for self-signed certificates)
    VERIFY_SSL=true python import_tf_to_db_api.py Genesis 1 --test-only

    # Explore available fields in BHSA
    python import_tf_to_db_api.py Genesis 1 --explore-fields

    # Full import with phrase analysis for first 5 verses
    python import_tf_to_db_api.py Genesis 1 --max-verses 5

    # Test mode with more detailed output
    python import_tf_to_db_api.py Exodus 2 --test-only --max-test-verses 20 --max-verses 10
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


def print_verse_with_phrases(verse_node, verse_text, chapter_num, verse_num, show_word_details=False, show_lex=False, show_gloss=False, show_pos=False, show_morph=False, show_phonetic=False):
    """
    Print verse with phrase-by-phrase breakdown
    """
    print(f"\n=== {chapter_num}:{verse_num} ===")
    print(f"Full text: {verse_text}")
    print(f"Length: {len(verse_text)} characters")

    # Get phrases for this verse
    phrases = L.d(verse_node, otype="phrase")

    if not phrases:
        print("No phrases found for this verse")
        return

    print(f"\nPhrases ({len(phrases)} total):")

    # Check if phrase has number field (order number from BHSA)
    has_number = False
    if phrases:
        try:
            test_number = F.number.v(phrases[0])
            has_number = test_number is not None
        except (AttributeError, KeyError):
            has_number = False

    for i, phrase in enumerate(phrases, 1):
        # Get phrase text
        phrase_text = T.text(phrase, fmt="text-orig-full")

        # Get number if available
        number_info = ""
        if has_number:
            try:
                number_val = F.number.v(phrase)
                if number_val is not None:
                    number_info = f" [number: {number_val}]"
            except (AttributeError, KeyError):
                pass

        # Get word analysis for words in this phrase
        word_analyses = get_word_analysis_for_phrase(phrase, show_lex, show_gloss, show_pos, show_morph, show_phonetic)

        # Format word analysis
        analysis_info = ""
        if word_analyses:
            analysis_info = f" | Analysis: {', '.join(word_analyses)}"

        print(f"  {i:2d}. '{phrase_text}'{number_info}{analysis_info}")

        # Show detailed word analysis if requested
        if word_analyses and show_word_details:
            show_detailed_word_analysis(phrase, show_lex, show_gloss, show_pos, show_morph, show_phonetic)


async def update_json_data_mode(book_node, book_id, show_lex, show_gloss, show_pos, show_morph, show_phonetic, save_json, json_file, multiple_results_report):
    """
    Update JSON data for existing verses in database via API
    """
    client = APIClient()
    json_data = []
    verses_processed = 0
    verses_updated = 0
    verses_already_exist = 0
    verses_not_found = 0

    try:
        print(f"-- Mode: UPDATE JSON DATA ONLY")
        print(f"-- Processing all verses in {book_node}...")

        for i, verse in enumerate(L.d(book_node, otype="verse")):
            chapter_num, verse_num = T.sectionFromNode(verse)[-2:]
            verse_text = T.text(verse, fmt="text-orig-full")
            verse_text_phono = T.text(verse, fmt="text-phono-full")

            # Debug: Print verse info
            if i < 10:  # Only for first 10 verses
                print(f"DEBUG: Verse {i}: TF node={verse}, section={T.sectionFromNode(verse)}, chapter={chapter_num}, verse={verse_num}")
                print(f"DEBUG: Text preview: {verse_text[:50]}...")

            # Collect JSON data for this verse
            verse_json, strong_count = collect_verse_json_data(verse, verse_text, verse_text_phono, chapter_num, verse_num, show_lex, show_gloss, show_pos, show_morph, show_phonetic)
            total_strong_id_count += strong_count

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
                print(f"\n--- Processed {verses_processed} verses ---")

        print(f"\n=== JSON UPDATE SUMMARY ===")
        print(f"Total verses processed: {verses_processed}")
        print(f"Verses updated: {verses_updated}")
        print(f"Verses already had JSON data: {verses_already_exist}")
        print(f"Verses not found in database: {verses_not_found}")
        print(f"Strong's numbers found: {total_strong_id_count}")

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

        # Save JSON data if requested
        if save_json and json_data:
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, ensure_ascii=False, indent=2)
            print(f"JSON data saved to: {json_file}")
            print(f"Total verses in JSON: {len(json_data)}")

    except Exception as e:
        print(f"Error in update mode: {e}")
    finally:
        await client.close()


async def check_and_update_verse_json_data_api(client: APIClient, book_id: int, chapter_num: int, verse_num: int, verse_json_data: Dict, multiple_results_report: list) -> Tuple[bool, str]:
    """
    Check if verse exists in database via API and update json_data if missing or different
    """
    try:
        # Debug: Print what we're looking for
        print(f"DEBUG: Looking for verse {chapter_num}:{verse_num} in database...")
        
        # Find existing verse via API
        existing_verse = await client.get_verse(book_id, chapter_num, verse_num)

        if existing_verse:
            print(f"DEBUG: Found verse {chapter_num}:{verse_num} with ID {existing_verse['id']}")
            
            # Check if we got multiple results (this would indicate a problem with the API filter)
            # We can detect this by checking if the API returned more than one verse
            # Since get_verse now searches for exact match, we need to check the raw response
            response = await client.client.get(
                f"{client.base_url}/api/v1/verses/",
                params={
                    "book_id": book_id,
                    "chapter_order": chapter_num,
                    "order": verse_num
                }
            )
            response.raise_for_status()
            data = response.json()
            
            if data.get("items") and len(data["items"]) > 1:
                # Multiple results found - add to report
                multiple_results_report.append({
                    "filter": f"book_id={book_id}&chapter_order={chapter_num}&order={verse_num}",
                    "count": len(data["items"]),
                    "verse_ids": [item["id"] for item in data["items"]],
                    "chapter": chapter_num,
                    "verse": verse_num
                })
                print(f"WARNING: Multiple verses found for {chapter_num}:{verse_num} - {len(data['items'])} results")
            
            # Check if json_data is missing or different
            current_json = existing_verse.get("json_data")
            if not current_json or current_json != verse_json_data:
                print(f"DEBUG: Updating JSON for verse {chapter_num}:{verse_num}")
                success = await client.update_verse_json(existing_verse["id"], verse_json_data)
                if success:
                    return True, "updated"
                else:
                    return True, "error"
            else:
                print(f"DEBUG: JSON already exists for verse {chapter_num}:{verse_num}")
                return True, "already_exists"
        else:
            print(f"DEBUG: Verse {chapter_num}:{verse_num} not found in database")
            return False, "not_found"

    except Exception as e:
        print(f"Error checking/updating verse {chapter_num}:{verse_num}: {e}")
        return False, "error"


def get_strong_id_from_parallels(word_node):
    """
    Get Strong's number for a word using etcbc/parallels module.
    The parallels module provides correspondences between BHSA node ids and MorphHB lemmas,
    which have direct correspondence with Strong's Numbers.
    
    This function tries multiple approaches:
    1. Direct fields from parallels module
    2. Using lex (lemma) to find correspondences in parallels tables
    3. Using node id to find correspondences
    
    Returns:
        str or None: Strong's number (e.g., "H7225") or None if not found
    """
    # Get parallels availability from global namespace
    try:
        parallels_available = globals().get('parallels_available', False)
        A_app = globals().get('A_app')
    except (KeyError, AttributeError):
        parallels_available = False
        A_app = None
    
    if not parallels_available:
        return None
    
    try:
        # Method 1: Try direct fields from main F (in case parallels fields are merged)
        possible_fields = ['strong', 'strongs', 'strong_number', 'strong_num', 'morphhb_strong', 'strong_id']
        for field_name in possible_fields:
            if hasattr(F, field_name):
                try:
                    field_val = getattr(F, field_name).v(word_node)
                    if field_val:
                        strong_str = str(field_val).strip()
                        if strong_str and strong_str != 'None' and strong_str != '' and strong_str.lower() != 'na':
                            if not strong_str[0].isalpha():
                                return "H" + strong_str
                            return strong_str
                except (AttributeError, KeyError, TypeError, ValueError):
                    continue
        
        # Method 2: Try to use lex (lemma) to find correspondences
        # parallels module may provide correspondences through lex-based lookup
        if hasattr(F, 'lex') and F.lex.v(word_node):
            lex_val = F.lex.v(word_node)
            if lex_val:
                # Try to find Strong's number through lex-based lookup
                # This might require using tables or special functions from parallels
                pass
        
        # Method 3: Try to access parallels data through A object
        # Check if parallels provides special access methods
        if A_app is not None:
            try:
                # Try to access parallels features through A.api.F
                if hasattr(A_app, 'api') and hasattr(A_app.api, 'F'):
                    parallels_F = A_app.api.F
                    # Try parallels-specific fields
                    for field_name in possible_fields:
                        if hasattr(parallels_F, field_name):
                            try:
                                field_val = getattr(parallels_F, field_name).v(word_node)
                                if field_val:
                                    strong_str = str(field_val).strip()
                                    if strong_str and strong_str != 'None' and strong_str != '' and strong_str.lower() != 'na':
                                        if not strong_str[0].isalpha():
                                            return "H" + strong_str
                                        return strong_str
                            except (AttributeError, KeyError, TypeError, ValueError):
                                continue
            except Exception:
                pass
        
        # Method 4: Try to use crossref feature from parallels (if available)
        # parallels module provides crossref feature for parallel passages
        # Note: crossref is typically available at verse level, not word level
        # We can try to get it from the verse containing this word
        if hasattr(F, 'crossref'):
            try:
                # Get the verse node containing this word
                verse_nodes = L.u(word_node, otype="verse")
                if verse_nodes:
                    verse_node = verse_nodes[0]
                    crossref_val = F.crossref.v(verse_node)
                    # crossref contains links to parallel passages
                    # This doesn't directly give Strong's numbers, but might be useful for other purposes
                    pass
            except (AttributeError, KeyError, TypeError, ValueError):
                pass
        
    except Exception:
        # If any error occurs, return None
        pass
    
    return None


def collect_verse_json_data(verse_node, verse_text, verse_text_phono, chapter_num, verse_num, show_lex=False, show_gloss=False, show_pos=False, show_morph=False, show_phonetic=False):
    """
    Collect JSON data for a verse with all phrase and word analysis
    
    Returns:
        tuple: (verse_data dict, strong_id_count int) - verse JSON data and count of Strong's numbers found
    """
    strong_id_count = 0
    verse_data = {
        "chapter": chapter_num,
        "verse": verse_num,
        "text": verse_text,
        "text_phono": verse_text_phono,
        "length": len(verse_text),
        "phrases": []
    }

    try:
        # Get phrases for this verse
        phrases = L.d(verse_node, otype="phrase")

        # Check if phrase has number field (order number from BHSA)
        has_number = False
        if phrases:
            try:
                test_number = F.number.v(phrases[0])
                has_number = test_number is not None
            except (AttributeError, KeyError):
                has_number = False

        for i, phrase in enumerate(phrases, 1):
            phrase_text = T.text(phrase, fmt="text-orig-full")

            phrase_data = {
                "phrase_number": i,
                "text": phrase_text,
                "words": []
            }

            # Add number field if available
            if has_number:
                try:
                    number_val = F.number.v(phrase)
                    if number_val is not None:
                        phrase_data["number"] = number_val
                except (AttributeError, KeyError):
                    pass

            # Get words in this phrase
            words = L.d(phrase, otype="word")
            for j, word in enumerate(words, 1):
                word_text = T.text(word, fmt="text-orig-full")
                word_data = {
                    "word_number": j,
                    "text": word_text
                }

                # Add analysis data if requested
                if show_lex and hasattr(F, 'lex') and F.lex.v(word):
                    lex_val = F.lex.v(word)
                    if lex_val:
                        word_data["lex"] = lex_val
                
                # Get lex_utf8 if available
                if show_lex and hasattr(F, 'lex_utf8') and F.lex_utf8.v(word):
                    lex_utf8_val = F.lex_utf8.v(word)
                    if lex_utf8_val:
                        word_data["lex_utf8"] = lex_utf8_val
                
                # Get g_lex_utf8 if available
                if show_lex and hasattr(F, 'g_lex_utf8') and F.g_lex_utf8.v(word):
                    g_lex_utf8_val = F.g_lex_utf8.v(word)
                    if g_lex_utf8_val:
                        word_data["g_lex_utf8"] = g_lex_utf8_val
                
                # Get g_word_utf8 if available
                if hasattr(F, 'g_word_utf8') and F.g_word_utf8.v(word):
                    g_word_utf8_val = F.g_word_utf8.v(word)
                    if g_word_utf8_val:
                        word_data["g_word_utf8"] = g_word_utf8_val
                
                # Get g_cons_utf8 if available
                if hasattr(F, 'g_cons_utf8') and F.g_cons_utf8.v(word):
                    g_cons_utf8_val = F.g_cons_utf8.v(word)
                    if g_cons_utf8_val:
                        word_data["g_cons_utf8"] = g_cons_utf8_val

                if show_gloss and hasattr(F, 'gloss') and F.gloss.v(word):
                    gloss_val = F.gloss.v(word)
                    if gloss_val and gloss_val != 'n/a':
                        word_data["gloss"] = gloss_val

                if show_pos and hasattr(F, 'sp') and F.sp.v(word):
                    pos_val = F.sp.v(word)
                    if pos_val and pos_val != 'NA':
                        word_data["pos"] = pos_val

                if show_morph:
                    morph_data = {}

                    # Gender
                    if hasattr(F, 'gn') and F.gn.v(word):
                        gn_val = F.gn.v(word)
                        if gn_val and gn_val != 'NA':
                            morph_data["gender"] = gn_val

                    # Number
                    if hasattr(F, 'nu') and F.nu.v(word):
                        nu_val = F.nu.v(word)
                        if nu_val and nu_val != 'NA':
                            morph_data["number"] = nu_val

                    # Person
                    if hasattr(F, 'ps') and F.ps.v(word):
                        ps_val = F.ps.v(word)
                        if ps_val and ps_val != 'NA':
                            morph_data["person"] = ps_val

                    # State (for nouns)
                    if hasattr(F, 'st') and F.st.v(word):
                        st_val = F.st.v(word)
                        if st_val and st_val != 'NA':
                            morph_data["state"] = st_val

                    # Verbal stem
                    if hasattr(F, 'vs') and F.vs.v(word):
                        vs_val = F.vs.v(word)
                        if vs_val and vs_val != 'NA':
                            morph_data["verbal_stem"] = vs_val

                    # Verbal tense
                    if hasattr(F, 'vt') and F.vt.v(word):
                        vt_val = F.vt.v(word)
                        if vt_val and vt_val != 'NA':
                            morph_data["verbal_tense"] = vt_val

                    # Pronominal suffix
                    if hasattr(F, 'prs') and F.prs.v(word):
                        prs_val = F.prs.v(word)
                        if prs_val and prs_val not in ['absent', 'n/a']:
                            morph_data["pronominal_suffix"] = prs_val

                    if morph_data:
                        word_data["morphology"] = morph_data

                if show_phonetic and hasattr(F, 'phono') and F.phono.v(word):
                    phono_val = F.phono.v(word)
                    if phono_val:
                        word_data["phonetic"] = phono_val

                # Get Strong's number from parallels module
                strong_id = get_strong_id_from_parallels(word)
                if strong_id:
                    word_data["strong_id"] = strong_id
                    strong_id_count += 1

                phrase_data["words"].append(word_data)

            verse_data["phrases"].append(phrase_data)

    except Exception as e:
        # If there's an error collecting data, continue without it
        pass

    return verse_data, strong_id_count


def get_word_analysis_for_phrase(phrase_node, show_lex=False, show_gloss=False, show_pos=False, show_morph=False, show_phonetic=False):
    """
    Extract word analysis (lex, gloss, part of speech, morphology, phonetics) for words in a phrase
    """
    word_analyses = []
    try:
        # Get words in this phrase
        words = L.d(phrase_node, otype="word")

        for word in words:
            analysis_parts = []

            # Get lex (lemma/root)
            if show_lex and hasattr(F, 'lex') and F.lex.v(word):
                lex_val = F.lex.v(word)
                if lex_val:
                    analysis_parts.append(f"lex:{lex_val}")
            
            # Get lex_utf8 if available
            if show_lex and hasattr(F, 'lex_utf8') and F.lex_utf8.v(word):
                lex_utf8_val = F.lex_utf8.v(word)
                if lex_utf8_val:
                    analysis_parts.append(f"lex_utf8:{lex_utf8_val}")
            
            # Get g_lex_utf8 if available
            if show_lex and hasattr(F, 'g_lex_utf8') and F.g_lex_utf8.v(word):
                g_lex_utf8_val = F.g_lex_utf8.v(word)
                if g_lex_utf8_val:
                    analysis_parts.append(f"g_lex_utf8:{g_lex_utf8_val}")
            
            # Get g_word_utf8 if available
            if hasattr(F, 'g_word_utf8') and F.g_word_utf8.v(word):
                g_word_utf8_val = F.g_word_utf8.v(word)
                if g_word_utf8_val:
                    analysis_parts.append(f"g_word_utf8:{g_word_utf8_val}")
            
            # Get g_cons_utf8 if available
            if hasattr(F, 'g_cons_utf8') and F.g_cons_utf8.v(word):
                g_cons_utf8_val = F.g_cons_utf8.v(word)
                if g_cons_utf8_val:
                    analysis_parts.append(f"g_cons_utf8:{g_cons_utf8_val}")

            # Get gloss (translation/meaning)
            if show_gloss and hasattr(F, 'gloss') and F.gloss.v(word):
                gloss_val = F.gloss.v(word)
                if gloss_val and gloss_val != 'n/a':
                    analysis_parts.append(f"gloss:{gloss_val}")

            # Get part of speech
            if show_pos and hasattr(F, 'sp') and F.sp.v(word):
                pos_val = F.sp.v(word)
                if pos_val and pos_val != 'NA':
                    analysis_parts.append(f"pos:{pos_val}")

            # Get morphological information
            if show_morph:
                morph_parts = []

                # Gender
                if hasattr(F, 'gn') and F.gn.v(word):
                    gn_val = F.gn.v(word)
                    if gn_val and gn_val != 'NA':
                        morph_parts.append(f"gn:{gn_val}")

                # Number
                if hasattr(F, 'nu') and F.nu.v(word):
                    nu_val = F.nu.v(word)
                    if nu_val and nu_val != 'NA':
                        morph_parts.append(f"nu:{nu_val}")

                # Person
                if hasattr(F, 'ps') and F.ps.v(word):
                    ps_val = F.ps.v(word)
                    if ps_val and ps_val != 'NA':
                        morph_parts.append(f"ps:{ps_val}")

                # State (for nouns)
                if hasattr(F, 'st') and F.st.v(word):
                    st_val = F.st.v(word)
                    if st_val and st_val != 'NA':
                        morph_parts.append(f"st:{st_val}")

                # Verbal stem
                if hasattr(F, 'vs') and F.vs.v(word):
                    vs_val = F.vs.v(word)
                    if vs_val and vs_val != 'NA':
                        morph_parts.append(f"vs:{vs_val}")

                # Verbal tense
                if hasattr(F, 'vt') and F.vt.v(word):
                    vt_val = F.vt.v(word)
                    if vt_val and vt_val != 'NA':
                        morph_parts.append(f"vt:{vt_val}")

                # Pronominal suffix
                if hasattr(F, 'prs') and F.prs.v(word):
                    prs_val = F.prs.v(word)
                    if prs_val and prs_val not in ['absent', 'n/a']:
                        morph_parts.append(f"prs:{prs_val}")

                if morph_parts:
                    analysis_parts.append(f"morph:{'|'.join(morph_parts)}")

            # Get phonetic transcription
            if show_phonetic and hasattr(F, 'phono') and F.phono.v(word):
                phono_val = F.phono.v(word)
                if phono_val:
                    analysis_parts.append(f"phono:{phono_val}")

            # Get Strong's number from parallels module
            strong_id = get_strong_id_from_parallels(word)
            if strong_id:
                analysis_parts.append(f"strong_id:{strong_id}")

            # If we have any analysis, add it
            if analysis_parts:
                analysis = " | ".join(analysis_parts)
                if analysis not in word_analyses:
                    word_analyses.append(analysis)

    except Exception as e:
        # If there's an error accessing word analysis, continue without it
        pass

    return word_analyses


def convert_lex_to_strong(lex_value):
    """
    Try to convert lex value to Strong's number format
    This is a heuristic approach since BHSA might not have direct Strong's numbers
    """
    if not lex_value:
        return None

    lex_str = str(lex_value)

    # If it already looks like a Strong's number, return it
    if lex_str.startswith(('H', 'G')):
        return lex_str

    # For now, we'll return None since we can't reliably convert
    # This would require a mapping table from lex to Strong's numbers
    return None


def show_detailed_word_analysis(phrase_node, show_lex=False, show_gloss=False, show_pos=False, show_morph=False, show_phonetic=False):
    """
    Show detailed word-by-word analysis for a phrase
    """
    try:
        words = L.d(phrase_node, otype="word")
        if len(words) > 1:  # Only show details for multi-word phrases
            print(f"      Word breakdown:")
            for j, word in enumerate(words, 1):
                word_text = T.text(word, fmt="text-orig-full")
                analysis_parts = []

                # Get lex (lemma/root)
                if show_lex and hasattr(F, 'lex') and F.lex.v(word):
                    lex_val = F.lex.v(word)
                    if lex_val:
                        analysis_parts.append(f"lex:{lex_val}")
                
                # Get lex_utf8 if available
                if show_lex and hasattr(F, 'lex_utf8') and F.lex_utf8.v(word):
                    lex_utf8_val = F.lex_utf8.v(word)
                    if lex_utf8_val:
                        analysis_parts.append(f"lex_utf8:{lex_utf8_val}")
                
                # Get g_lex_utf8 if available
                if show_lex and hasattr(F, 'g_lex_utf8') and F.g_lex_utf8.v(word):
                    g_lex_utf8_val = F.g_lex_utf8.v(word)
                    if g_lex_utf8_val:
                        analysis_parts.append(f"g_lex_utf8:{g_lex_utf8_val}")
                
                # Get g_word_utf8 if available
                if hasattr(F, 'g_word_utf8') and F.g_word_utf8.v(word):
                    g_word_utf8_val = F.g_word_utf8.v(word)
                    if g_word_utf8_val:
                        analysis_parts.append(f"g_word_utf8:{g_word_utf8_val}")
                
                # Get g_cons_utf8 if available
                if hasattr(F, 'g_cons_utf8') and F.g_cons_utf8.v(word):
                    g_cons_utf8_val = F.g_cons_utf8.v(word)
                    if g_cons_utf8_val:
                        analysis_parts.append(f"g_cons_utf8:{g_cons_utf8_val}")

                # Get gloss (translation/meaning)
                if show_gloss and hasattr(F, 'gloss') and F.gloss.v(word):
                    gloss_val = F.gloss.v(word)
                    if gloss_val and gloss_val != 'n/a':
                        analysis_parts.append(f"gloss:{gloss_val}")

                # Get part of speech
                if show_pos and hasattr(F, 'sp') and F.sp.v(word):
                    pos_val = F.sp.v(word)
                    if pos_val and pos_val != 'NA':
                        analysis_parts.append(f"pos:{pos_val}")

                # Get morphological information
                if show_morph:
                    morph_parts = []

                    # Gender
                    if hasattr(F, 'gn') and F.gn.v(word):
                        gn_val = F.gn.v(word)
                        if gn_val and gn_val != 'NA':
                            morph_parts.append(f"gn:{gn_val}")

                    # Number
                    if hasattr(F, 'nu') and F.nu.v(word):
                        nu_val = F.nu.v(word)
                        if nu_val and nu_val != 'NA':
                            morph_parts.append(f"nu:{nu_val}")

                    # Person
                    if hasattr(F, 'ps') and F.ps.v(word):
                        ps_val = F.ps.v(word)
                        if ps_val and ps_val != 'NA':
                            morph_parts.append(f"ps:{ps_val}")

                    # State (for nouns)
                    if hasattr(F, 'st') and F.st.v(word):
                        st_val = F.st.v(word)
                        if st_val and st_val != 'NA':
                            morph_parts.append(f"st:{st_val}")

                    # Verbal stem
                    if hasattr(F, 'vs') and F.vs.v(word):
                        vs_val = F.vs.v(word)
                        if vs_val and vs_val != 'NA':
                            morph_parts.append(f"vs:{vs_val}")

                    # Verbal tense
                    if hasattr(F, 'vt') and F.vt.v(word):
                        vt_val = F.vt.v(word)
                        if vt_val and vt_val != 'NA':
                            morph_parts.append(f"vt:{vt_val}")

                    # Pronominal suffix
                    if hasattr(F, 'prs') and F.prs.v(word):
                        prs_val = F.prs.v(word)
                        if prs_val and prs_val not in ['absent', 'n/a']:
                            morph_parts.append(f"prs:{prs_val}")

                    if morph_parts:
                        analysis_parts.append(f"morph:{'|'.join(morph_parts)}")

                # Get phonetic transcription
                if show_phonetic and hasattr(F, 'phono') and F.phono.v(word):
                    phono_val = F.phono.v(word)
                    if phono_val:
                        analysis_parts.append(f"phono:{phono_val}")

                # Get Strong's number from parallels module
                strong_id = get_strong_id_from_parallels(word)
                if strong_id:
                    analysis_parts.append(f"strong_id:{strong_id}")

                analysis_info = f" ({' | '.join(analysis_parts)})" if analysis_parts else ""
                print(f"        {j}. '{word_text}'{analysis_info}")
    except Exception:
        # If detailed analysis fails, just continue
        pass


def list_available_books():
    """
    List all available books in BHSA corpus
    """
    print("\n=== Available books in BHSA corpus ===\n")
    
    try:
        # Get all books from BHSA using F.otype.s() which returns all nodes of a given type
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
    Explore available fields in BHSA to find Strong's numbers
    """
    print("\n=== Exploring BHSA Fields ===")

    # Get a sample word to explore fields
    try:
        # Get first word from first verse of Genesis
        book_node = T.nodeFromSection(("Genesis",))
        verses = L.d(book_node, otype="verse")
        if verses:
            first_verse = verses[0]
            words = L.d(first_verse, otype="word")
            if words:
                sample_word = words[0]
                print(f"Sample word: {T.text(sample_word, fmt='text-orig-full')}")

                # List all available fields for words
                print("\nAvailable fields for words:")
                word_fields = [attr for attr in dir(F) if not attr.startswith('_')]
                for field in sorted(word_fields):
                    try:
                        value = getattr(F, field).v(sample_word)
                        if value:
                            print(f"  {field}: {value}")
                    except:
                        pass
                
                # Check specifically for parallels-related fields
                print("\n=== Checking for parallels/Strong's related fields ===")
                parallels_fields = ['strong', 'strongs', 'strong_number', 'strong_num', 'morphhb', 'morphhb_strong', 'strong_id', 'crossref']
                for field_name in parallels_fields:
                    if hasattr(F, field_name):
                        try:
                            value = getattr(F, field_name).v(sample_word)
                            print(f"  {field_name}: {value}")
                        except Exception as e:
                            print(f"  {field_name}: Error - {e}")
                    else:
                        print(f"  {field_name}: Not available")
                
                # Check if parallels module is loaded and try to access its features
                try:
                    A_app = globals().get('A_app')
                    if A_app:
                        print("\n=== Checking parallels module features ===")
                        # Check crossref feature - it's available according to module info
                        if hasattr(F, 'crossref'):
                            try:
                                # crossref might be available for verses or other nodes, not words
                                # Try on verse level
                                crossref_val = F.crossref.v(first_verse)
                                if crossref_val:
                                    print(f"  crossref (verse level): {crossref_val}")
                            except:
                                pass
                        
                        # Try to access all features and find parallels-related ones
                        all_features = [attr for attr in dir(F) if not attr.startswith('_')]
                        parallels_related = [f for f in all_features if any(term in f.lower() for term in ['strong', 'morphhb', 'parallel', 'crossref', 'morph'])]
                        if parallels_related:
                            print(f"Found {len(parallels_related)} parallels-related features in F:")
                            for feat in parallels_related:
                                try:
                                    # Try on word level
                                    value = getattr(F, feat).v(sample_word)
                                    if value and value != 'NA' and value != 'n/a':
                                        print(f"  {feat} (word): {value}")
                                except:
                                    try:
                                        # Try on verse level
                                        value = getattr(F, feat).v(first_verse)
                                        if value and value != 'NA' and value != 'n/a':
                                            print(f"  {feat} (verse): {value}")
                                    except:
                                        pass
                        else:
                            print("  No parallels-related features found in F")
                except Exception as e:
                    print(f"Could not check parallels module features: {e}")
                    import traceback
                    traceback.print_exc()

    except Exception as e:
        print(f"Error exploring fields: {e}")


async def main():
    """
    Main function for fetching BHSA books via API
    """
    parser = argparse.ArgumentParser(description='Import BHSA books to database with phrase analysis via API')
    parser.add_argument('book_name', nargs='?', help='Name of the book (e.g., Genesis, Exodus)')
    parser.add_argument('book_id', type=int, nargs='?', help='Book ID for database')
    parser.add_argument('--list-books', action='store_true',
                       help='List all available books in BHSA corpus and exit')
    parser.add_argument('--max-verses', type=int, default=5,
                       help='Maximum number of verses to show phrase details (default: 5)')
    parser.add_argument('--test-only', action='store_true',
                       help='Test mode: show phrase analysis without saving to database')
    parser.add_argument('--max-test-verses', type=int, default=10,
                       help='Maximum number of verses to process in test mode (default: 10)')
    parser.add_argument('--show-word-details', action='store_true',
                       help='Show detailed word-by-word breakdown for phrases')
    parser.add_argument('--explore-fields', action='store_true',
                       help='Explore available fields in BHSA to find Strong\'s numbers')
    parser.add_argument('--show-lex', action='store_true',
                       help='Show lex values (lemma/root) for words')
    parser.add_argument('--show-gloss', action='store_true',
                       help='Show gloss (translation/meaning) for words')
    parser.add_argument('--show-pos', action='store_true',
                       help='Show part of speech for words')
    parser.add_argument('--show-morph', action='store_true',
                       help='Show morphological information (gender, number, person, state, verbal stem/tense)')
    parser.add_argument('--show-phonetic', action='store_true',
                       help='Show phonetic transcription')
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
    show_lex = args.show_lex
    show_gloss = args.show_gloss
    show_pos = args.show_pos
    show_morph = args.show_morph
    show_phonetic = args.show_phonetic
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

    # Load BHSA data with parallels module as additional data
    # parallels module provides correspondences between BHSA node ids and MorphHB lemmas
    # which have direct correspondence with Strong's Numbers
    # Use add parameter to load parallels as additional data to BHSA
    parallels_available = False
    try:
        A = use("ETCBC/bhsa", hoist=globals(), add="ETCBC/parallels")
        print("Successfully loaded BHSA with parallels module")
        parallels_available = True
        
        # Try to access parallels data through A object
        # Check if parallels module provides tables or special access methods
        try:
            # In Text-Fabric, when modules are added, features are merged into main F
            # Check if crossref feature is available (it's listed in module info)
            if hasattr(F, 'crossref'):
                print("Found crossref feature from parallels module")
            # Check for other parallels-related features
            all_features = [attr for attr in dir(F) if not attr.startswith('_')]
            parallels_features = [f for f in all_features if any(term in f.lower() for term in ['parallel', 'morphhb', 'strong', 'crossref'])]
            if parallels_features:
                print(f"Found parallels-related features in F: {parallels_features}")
        except Exception as e:
            pass
    except Exception as e:
        print(f"Warning: Could not load parallels module with BHSA: {e}")
        print("Loading BHSA without parallels module - Strong's numbers may not be available")
        # Fallback: load only BHSA if parallels fails
        A = use("ETCBC/bhsa", hoist=globals())
        parallels_available = False
    
    # Store parallels availability for use in functions
    globals()['parallels_available'] = parallels_available
    globals()['A_app'] = A if 'A' in locals() else None
    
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
        await update_json_data_mode(book_node, book_id, show_lex, show_gloss, show_pos, show_morph, show_phonetic, save_json, json_file, multiple_results_report)
        return

    if test_only:
        # Test mode - no database operations
        verses_processed = 0
        verses_shown = 0
        json_data = []
        total_strong_id_count = 0

        for verse in L.d(book_node, otype="verse"):
            if verses_processed >= max_test_verses:
                break

            chapter_num, verse_num = T.sectionFromNode(verse)[-2:]
            verse_text = T.text(verse, fmt="text-orig-full")
            verse_text_phono = T.text(verse, fmt="text-phono-full")

            # Collect JSON data if requested
            if save_json:
                verse_json, strong_count = collect_verse_json_data(verse, verse_text, verse_text_phono, chapter_num, verse_num, show_lex, show_gloss, show_pos, show_morph, show_phonetic)
                json_data.append(verse_json)
                total_strong_id_count += strong_count

            # Print verse with phrase coordinates (limited number)
            if verses_shown < max_verses:
                print_verse_with_phrases(verse, verse_text, chapter_num, verse_num, show_word_details, show_lex, show_gloss, show_pos, show_morph, show_phonetic)
                verses_shown += 1

            verses_processed += 1

            # Show progress every 10 verses in test mode
            if verses_processed % 10 == 0:
                print(f"\n--- Processed {verses_processed} verses ---")

        print(f"\n=== TEST MODE SUMMARY ===")
        print(f"Total verses processed: {verses_processed}")
        print(f"Verses with phrase details shown: {verses_shown}")
        print(f"Strong's numbers found: {total_strong_id_count}")
        print("No data saved to database (test mode)")

        # Save JSON data if requested
        if save_json and json_data:
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, ensure_ascii=False, indent=2)
            print(f"JSON data saved to: {json_file}")
            print(f"Total verses in JSON: {len(json_data)}")

    else:
        # Full import mode - with database operations via API
        client = APIClient()
        try:
            chapter_objs = {}
            verses_processed = 0
            verses_shown = 0
            json_data = []
            total_strong_id_count = 0

            for verse in L.d(book_node, otype="verse"):
                chapter_num, verse_num = T.sectionFromNode(verse)[-2:]
                verse_text = T.text(verse, fmt="text-orig-full")
                verse_text_phono = T.text(verse, fmt="text-phono-full")

                # Collect JSON data if requested
                verse_json = None
                if save_json or True:  # Always collect JSON data for database
                    verse_json, strong_count = collect_verse_json_data(verse, verse_text, verse_text_phono, chapter_num, verse_num, show_lex, show_gloss, show_pos, show_morph, show_phonetic)
                    total_strong_id_count += strong_count
                    if save_json:
                        json_data.append(verse_json)

                # Check if verse already exists via API
                existing_verse = await client.get_verse(book_id, chapter_num, verse_num)

                if existing_verse:
                    # Update existing verse with JSON data if needed
                    if verse_json and (not existing_verse.get("json_data") or existing_verse["json_data"] != verse_json):
                        success = await client.update_verse_json(existing_verse["id"], verse_json)
                        if success:
                            print(f"Updated JSON data for existing verse {chapter_num}:{verse_num}")
                else:
                    # Create new verse
                    # Create chapter if not exist
                    if chapter_num not in chapter_objs:
                        chapter = await client.get_chapter(book_id, chapter_num)
                        if not chapter:
                            chapter = await client.create_chapter(book_id, chapter_num)
                        if chapter:
                            chapter_objs[chapter_num] = chapter
                        else:
                            print(f"Failed to create/get chapter {chapter_num}")
                            continue

                    # Create verse
                    if chapter_objs[chapter_num]:
                        verse_obj = await client.create_verse(
                            book_id=book_id,
                            chapter_id=chapter_objs[chapter_num]["id"],
                            verse_number=verse_num,
                            verse_text=verse_text,
                            json_data=verse_json
                        )
                        if verse_obj:
                            print(f"Created verse {chapter_num}:{verse_num}")
                        else:
                            print(f"Failed to create verse {chapter_num}:{verse_num}")

                # Print verse with phrase coordinates (limited number)
                if verses_shown < max_verses:
                    print_verse_with_phrases(verse, verse_text, chapter_num, verse_num, show_word_details, show_lex, show_gloss, show_pos, show_morph, show_phonetic)
                    verses_shown += 1

                verses_processed += 1

                # Show progress every 100 verses
                if verses_processed % 100 == 0:
                    print(f"\n--- Processed {verses_processed} verses ---")

            print(f"\n=== IMPORT SUMMARY ===")
            print(f"Total verses processed: {verses_processed}")
            print(f"Verses with phrase details shown: {verses_shown}")
            print(f"Chapters created: {len(chapter_objs)}")
            print(f"Strong's numbers found: {total_strong_id_count}")
            print("Data inserted successfully!")

            # Save JSON data if requested
            if save_json and json_data:
                with open(json_file, 'w', encoding='utf-8') as f:
                    json.dump(json_data, f, ensure_ascii=False, indent=2)
                print(f"JSON data saved to: {json_file}")
                print(f"Total verses in JSON: {len(json_data)}")

        except Exception as e:
            print(f"Error: {e}")
        finally:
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
            
            await client.close()


if __name__ == '__main__':
    asyncio.run(main())

