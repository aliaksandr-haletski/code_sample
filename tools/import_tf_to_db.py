"""
BHSA Import Script with Phrase Analysis

This script imports BHSA (Biblia Hebraica Stuttgartensia Amstelodamensis) books
to database and provides phrase-by-phrase analysis with coordinates.

Usage Examples:
    # Test mode - show phrase analysis for first 10 verses without saving to DB
    python import_tf_to_db.py Genesis 1 --test-only --max-test-verses 10 --max-verses 3

    # Test mode with lex (lemma/root) and detailed word breakdown
    python import_tf_to_db.py Genesis 1 --test-only --max-test-verses 5 --max-verses 3 --show-lex --show-word-details

    # Test mode with gloss (translation/meaning) for words
    python import_tf_to_db.py Genesis 1 --test-only --max-test-verses 5 --max-verses 3 --show-gloss

    # Test mode with part of speech analysis
    python import_tf_to_db.py Genesis 1 --test-only --max-test-verses 5 --max-verses 3 --show-pos

    # Test mode with morphological analysis
    python import_tf_to_db.py Genesis 1 --test-only --max-test-verses 5 --max-verses 3 --show-morph

    # Test mode with phonetic transcription
    python import_tf_to_db.py Genesis 1 --test-only --max-test-verses 5 --max-verses 3 --show-phonetic

    # Test mode with all analysis options and JSON export
    python import_tf_to_db.py Genesis 1 --test-only --max-test-verses 5 --max-verses 3 --show-lex --show-gloss --show-pos --show-morph --show-phonetic --show-word-details --save-json

    # Test mode with custom JSON filename
    python import_tf_to_db.py Genesis 1 --test-only --max-test-verses 10 --save-json --json-file genesis_analysis.json

    # Full import with JSON export
    python import_tf_to_db.py Genesis 1 --save-json --json-file genesis_full_analysis.json

    # Update JSON data for existing verses only
    python import_tf_to_db.py Genesis 1 --update-json-only --show-lex --show-gloss --show-pos --show-morph

    # Update JSON data with custom analysis options
    python import_tf_to_db.py Genesis 1 --update-json-only --show-lex --show-gloss --save-json --json-file updated_analysis.json

    # Use custom database URL
    python import_tf_to_db.py Genesis 1 --database-url "postgresql://user:pass@localhost:5432/mydb" --test-only

    # Explore available fields in BHSA
    python import_tf_to_db.py Genesis 1 --explore-fields

    # Full import with phrase analysis for first 5 verses
    python import_tf_to_db.py Genesis 1 --max-verses 5

    # Test mode with more detailed output
    python import_tf_to_db.py Exodus 2 --test-only --max-test-verses 20 --max-verses 10
"""

import sys
import argparse
import json
import os
from tf.app import use
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import Column, Integer, String, Text, ForeignKey, JSON
from sqlalchemy.orm import declarative_base

# --- DB connection ---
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

# --- Minimal models for import ---
Base = declarative_base()

class Chapter(Base):
    __tablename__ = "chapter"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    order = Column(Integer, nullable=False)
    book_id = Column(Integer, nullable=False)

class Verse(Base):
    __tablename__ = "verse"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    number = Column(Integer, nullable=True)
    order = Column(Integer, nullable=False)
    book_id = Column(Integer, nullable=False)
    chapter_id = Column(Integer, ForeignKey("chapter.id"), nullable=False)
    text = Column(Text, nullable=False)
    json_data = Column(JSON, nullable=True)

# --- SQLAlchemy engine/session ---
engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)


def print_verse_with_phrases(verse_node, verse_text, chapter_num, verse_num, show_word_details=False, show_lex=False, show_gloss=False, show_pos=False, show_morph=False, show_phonetic=False):
    """
    Print verse with phrase-by-phrase breakdown and coordinates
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

    current_pos = 0
    for i, phrase in enumerate(phrases, 1):
        # Get phrase text
        phrase_text = T.text(phrase, fmt="text-orig-full")

        # Get word analysis for words in this phrase
        word_analyses = get_word_analysis_for_phrase(phrase, show_lex, show_gloss, show_pos, show_morph, show_phonetic)

        # Find phrase position in verse text
        start_pos = verse_text.find(phrase_text, current_pos)
        if start_pos == -1:
            # Try to find with some tolerance for whitespace differences
            phrase_clean = phrase_text.strip()
            verse_clean = verse_text.replace(' ', '').replace('\n', '')
            phrase_clean_no_spaces = phrase_clean.replace(' ', '').replace('\n', '')

            start_pos = verse_clean.find(phrase_clean_no_spaces, current_pos)
            if start_pos != -1:
                # Adjust for original text spacing
                start_pos = verse_text.find(phrase_clean, current_pos)

        if start_pos != -1:
            end_pos = start_pos + len(phrase_text)
            current_pos = end_pos

            # Format word analysis
            analysis_info = ""
            if word_analyses:
                analysis_info = f" | Analysis: {', '.join(word_analyses)}"

            print(f"  {i:2d}. [{start_pos:3d}:{end_pos:3d}] '{phrase_text}'{analysis_info}")

            # Show phrase in context
            context_start = max(0, start_pos - 10)
            context_end = min(len(verse_text), end_pos + 10)
            context = verse_text[context_start:context_end]

            # Mark phrase boundaries in context
            if context_start < start_pos:
                context = context[:start_pos-context_start] + "[" + context[start_pos-context_start:]
            if context_end > end_pos:
                context = context[:end_pos-context_start+1] + "]" + context[end_pos-context_start+1:]
            else:
                context = context + "]"

            print(f"      Context: '{context}'")

            # Show detailed word analysis if requested
            if word_analyses and show_word_details:
                show_detailed_word_analysis(phrase, show_lex, show_gloss, show_pos, show_morph, show_phonetic)
        else:
            print(f"  {i:2d}. [NOT FOUND] '{phrase_text}'")
            print(f"      Could not locate phrase in verse text")


def update_json_data_mode(book_node, book_id, show_lex, show_gloss, show_pos, show_morph, show_phonetic, save_json, json_file):
    """
    Update JSON data for existing verses in database
    """
    session = Session()
    json_data = []
    verses_processed = 0
    verses_updated = 0
    verses_already_exist = 0
    verses_not_found = 0

    try:
        print(f"-- Mode: UPDATE JSON DATA ONLY")
        print(f"-- Processing all verses in {book_node}...")

        for verse in L.d(book_node, otype="verse"):
            chapter_num, verse_num = T.sectionFromNode(verse)[-2:]
            verse_text = T.text(verse, fmt="text-orig-full")
            verse_text_phono = T.text(verse, fmt="text-phono-full")

            # Collect JSON data for this verse
            verse_json = collect_verse_json_data(verse, verse_text, verse_text_phono, chapter_num, verse_num, show_lex, show_gloss, show_pos, show_morph, show_phonetic)

            # Check and update in database
            exists, status = check_and_update_verse_json_data(session, book_id, chapter_num, verse_num, verse_json)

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

        # Save JSON data if requested
        if save_json and json_data:
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, ensure_ascii=False, indent=2)
            print(f"JSON data saved to: {json_file}")
            print(f"Total verses in JSON: {len(json_data)}")

    except Exception as e:
        print(f"Error in update mode: {e}")
    finally:
        session.close()


def check_and_update_verse_json_data(session, book_id, chapter_num, verse_num, verse_json_data):
    """
    Check if verse exists in database and update json_data if missing or different
    """
    try:
        # Find existing verse
        existing_verse = session.query(Verse).filter(
            Verse.book_id == book_id,
            Verse.number == verse_num
        ).join(Chapter).filter(
            Chapter.order == chapter_num
        ).first()

        if existing_verse:
            # Check if json_data is missing or different
            if not existing_verse.json_data or existing_verse.json_data != verse_json_data:
                existing_verse.json_data = verse_json_data
                session.commit()
                return True, "updated"
            else:
                return True, "already_exists"
        else:
            return False, "not_found"

    except Exception as e:
        session.rollback()
        print(f"Error checking/updating verse {chapter_num}:{verse_num}: {e}")
        return False, "error"


def collect_verse_json_data(verse_node, verse_text, verse_text_phono, chapter_num, verse_num, show_lex=False, show_gloss=False, show_pos=False, show_morph=False, show_phonetic=False):
    """
    Collect JSON data for a verse with all phrase and word analysis
    """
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

        current_pos = 0
        for i, phrase in enumerate(phrases, 1):
            phrase_text = T.text(phrase, fmt="text-orig-full")

            # Find phrase position in verse text
            start_pos = verse_text.find(phrase_text, current_pos)
            if start_pos == -1:
                # Try to find with some tolerance for whitespace differences
                phrase_clean = phrase_text.strip()
                verse_clean = verse_text.replace(' ', '').replace('\n', '')
                phrase_clean_no_spaces = phrase_clean.replace(' ', '').replace('\n', '')

                start_pos = verse_clean.find(phrase_clean_no_spaces, current_pos)
                if start_pos != -1:
                    # Adjust for original text spacing
                    start_pos = verse_text.find(phrase_clean, current_pos)

            if start_pos != -1:
                end_pos = start_pos + len(phrase_text)
                current_pos = end_pos

                phrase_data = {
                    "phrase_number": i,
                    "text": phrase_text,
                    "start_position": start_pos,
                    "end_position": end_pos,
                    "words": []
                }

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

                    phrase_data["words"].append(word_data)

                verse_data["phrases"].append(phrase_data)

    except Exception as e:
        # If there's an error collecting data, continue without it
        pass

    return verse_data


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

                analysis_info = f" ({' | '.join(analysis_parts)})" if analysis_parts else ""
                print(f"        {j}. '{word_text}'{analysis_info}")
    except Exception:
        # If detailed analysis fails, just continue
        pass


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

    except Exception as e:
        print(f"Error exploring fields: {e}")


def main():
    """
    script for fetching BHSA books
    """
    parser = argparse.ArgumentParser(description='Import BHSA books to database with phrase analysis')
    parser.add_argument('book_name', help='Name of the book (e.g., Genesis, Exodus)')
    parser.add_argument('book_id', type=int, help='Book ID for database')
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
    parser.add_argument('--database-url', type=str,
                       help='Custom database URL (overrides environment variables)')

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
    custom_database_url = args.database_url

    # Override DATABASE_URL if custom URL provided
    if custom_database_url:
        global DATABASE_URL
        DATABASE_URL = custom_database_url
        # Recreate engine with new URL
        global engine, Session
        engine = create_engine(DATABASE_URL)
        Session = sessionmaker(bind=engine)

    # Load BHSA data - this hoists L, T, F, etc. into global namespace
    A = use("ETCBC/bhsa", hoist=globals())
    book_node = T.nodeFromSection((book_name,))
    print(f"-- Book: {book_name}, book_id: {book_id}")
    print(f"-- Data version: {A.version}")
    print(f"-- Database: {DATABASE_URL.split('@')[1] if '@' in DATABASE_URL else DATABASE_URL}")
    print(f"-- Mode: {'TEST ONLY (no database save)' if test_only else 'FULL IMPORT'}")
    if test_only:
        print(f"-- Max test verses: {max_test_verses}")

    # Explore fields if requested
    if explore_fields:
        explore_available_fields()
        return

    # Update JSON only mode
    if update_json_only:
        update_json_data_mode(book_node, book_id, show_lex, show_gloss, show_pos, show_morph, show_phonetic, save_json, json_file)
        return

    if test_only:
        # Test mode - no database operations
        verses_processed = 0
        verses_shown = 0
        json_data = []

        for verse in L.d(book_node, otype="verse"):
            if verses_processed >= max_test_verses:
                break

            chapter_num, verse_num = T.sectionFromNode(verse)[-2:]
            verse_text = T.text(verse, fmt="text-orig-full")
            verse_text_phono = T.text(verse, fmt="text-phono-full")

            # Collect JSON data if requested
            if save_json:
                verse_json = collect_verse_json_data(verse, verse_text, verse_text_phono, chapter_num, verse_num, show_lex, show_gloss, show_pos, show_morph, show_phonetic)
                json_data.append(verse_json)

            # Print verse with phrase coordinates (limited number)
            if verses_shown < max_verses:
                print_verse_with_phrases(verse, verse_text, verse_text_phono, chapter_num, verse_num, show_word_details, show_lex, show_gloss, show_pos, show_morph, show_phonetic)
                verses_shown += 1

            verses_processed += 1

            # Show progress every 10 verses in test mode
            if verses_processed % 10 == 0:
                print(f"\n--- Processed {verses_processed} verses ---")

        print(f"\n=== TEST MODE SUMMARY ===")
        print(f"Total verses processed: {verses_processed}")
        print(f"Verses with phrase details shown: {verses_shown}")
        print("No data saved to database (test mode)")

        # Save JSON data if requested
        if save_json and json_data:
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, ensure_ascii=False, indent=2)
            print(f"JSON data saved to: {json_file}")
            print(f"Total verses in JSON: {len(json_data)}")

    else:
        # Full import mode - with database operations
        session = Session()
        try:
            chapter_objs = {}
            verses_processed = 0
            verses_shown = 0
            json_data = []

            for verse in L.d(book_node, otype="verse"):
                chapter_num, verse_num = T.sectionFromNode(verse)[-2:]
                verse_text = T.text(verse, fmt="text-orig-full")
                verse_text_phono = T.text(verse, fmt="text-phono-full")

                # Collect JSON data if requested
                verse_json = None
                if save_json or True:  # Always collect JSON data for database
                    verse_json = collect_verse_json_data(verse, verse_text, verse_text_phono, chapter_num, verse_num, show_lex, show_gloss, show_pos, show_morph, show_phonetic)
                    if save_json:
                        json_data.append(verse_json)

                # Check if verse already exists
                existing_verse = session.query(Verse).filter(
                    Verse.book_id == book_id,
                    Verse.number == verse_num
                ).join(Chapter).filter(
                    Chapter.order == chapter_num
                ).first()

                if existing_verse:
                    # Update existing verse with JSON data if needed
                    if verse_json and (not existing_verse.json_data or existing_verse.json_data != verse_json):
                        existing_verse.json_data = verse_json
                        print(f"Updated JSON data for existing verse {chapter_num}:{verse_num}")
                else:
                    # Create new verse
                    # Create chapter if not exist
                    if chapter_num not in chapter_objs:
                        chapter = Chapter(
                            name=str(chapter_num),
                            order=chapter_num,
                            book_id=book_id
                        )
                        session.add(chapter)
                        session.flush()  # get chapter id
                        chapter_objs[chapter_num] = chapter

                    # create Verse
                    verse_obj = Verse(
                        name=str(verse_num),
                        number=verse_num,
                        order=verse_num,
                        book_id=book_id,
                        chapter_id=chapter_objs[chapter_num].id,
                        text=verse_text,
                        json_data=verse_json
                    )
                    session.add(verse_obj)

                # Print verse with phrase coordinates (limited number)
                if verses_shown < max_verses:
                    print_verse_with_phrases(verse, verse_text, verse_text_phono, chapter_num, verse_num, show_word_details, show_lex, show_gloss, show_pos, show_morph, show_phonetic)
                    verses_shown += 1

                verses_processed += 1

                # Show progress every 100 verses
                if verses_processed % 100 == 0:
                    print(f"\n--- Processed {verses_processed} verses ---")

            session.commit()
            print(f"\n=== IMPORT SUMMARY ===")
            print(f"Total verses processed: {verses_processed}")
            print(f"Verses with phrase details shown: {verses_shown}")
            print(f"Chapters created: {len(chapter_objs)}")
            print("Data inserted successfully!")

            # Save JSON data if requested
            if save_json and json_data:
                with open(json_file, 'w', encoding='utf-8') as f:
                    json.dump(json_data, f, ensure_ascii=False, indent=2)
                print(f"JSON data saved to: {json_file}")
                print(f"Total verses in JSON: {len(json_data)}")

        except Exception as e:
            session.rollback()
            print(f"Error: {e}")
        finally:
            session.close()

# for item in data:
#     print(f"{item.get('abbrev')} {len(item['chapters'])}")
# gn 50
# ex 40
# lv 27
# nm 36
# dt 34
# js 24
# jud 21
# rt 4
# 1sm 31
# 2sm 24
# 1kgs 22
# 2kgs 25
# 1ch 29
# 2ch 36
# ezr 10
# ne 13
# et 10
# job 42
# ps 150
# prv 31
# ec 12
# so 8
# is 66
# jr 52
# lm 5
# ez 48
# dn 12
# ho 14
# jl 3
# am 9
# ob 1
# jn 4
# mi 7
# na 3
# hk 3
# zp 3
# hg 2
# zc 14
# ml 4
# mt 28
# mk 16
# lk 24
# jo 21
# act 28
# rm 16
# 1co 16
# 2co 13
# gl 6
# eph 6
# ph 4
# cl 4
# 1ts 5
# 2ts 3
# 1tm 6
# 2tm 4
# tt 3
# phm 1
# hb 13
# jm 5
# 1pe 5
# 2pe 3
# 1jo 5
# 2jo 1
# 3jo 1
# jd 1
# re 22

if __name__ == '__main__':
    main()
