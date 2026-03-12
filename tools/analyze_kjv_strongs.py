#!/usr/bin/env python3
"""
Script to analyze KJV JSON file with Strong's codes.
Extracts verse text and creates mapping of Strong's codes with their positions.
"""

import json
import re
import argparse
from typing import Dict, List, Tuple, Optional
from pathlib import Path


def extract_strongs_mapping(text: str) -> Tuple[str, Dict[str, Dict[str, int]]]:
    """
    Extract Strong's codes from text and create mapping with positions.
    
    Args:
        text: Verse text with Strong's codes like "word{H1234}"
        
    Returns:
        Tuple of (clean_text, strongs_mapping)
    """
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
            # Use a simple approach: find the word in clean text
            clean_word_start = clean_text.find(clean_word)
            if clean_word_start != -1:
                clean_word_end = clean_word_start + len(clean_word)
                
                strongs_mapping[strongs_code] = {
                    'word': clean_word,
                    'start': clean_word_start,
                    'end': clean_word_end
                }
    
    return clean_text, strongs_mapping


def generate_json_data(verse_data: Dict, clean_text: str, strongs_mapping: Dict[str, Dict[str, int]]) -> Dict:
    """
    Generate JSON data structure similar to import_tf_to_db.py for json_data field.
    
    Args:
        verse_data: Original verse data from KJV JSON
        clean_text: Clean text without Strong's codes
        strongs_mapping: Mapping of Strong's codes to word positions
        
    Returns:
        Dictionary in the format expected for json_data field
    """
    book_name = verse_data.get('book_name', 'Unknown')
    book = verse_data.get('book', 0)
    chapter = verse_data.get('chapter', 0)
    verse = verse_data.get('verse', 0)
    text = verse_data.get('text', '')
    
    # Create base verse data structure
    json_data = {
        "chapter": chapter,
        "verse": verse,
        "text": clean_text,
        "length": len(clean_text),
        "phrases": []
    }
    
    # Split text into phrases (simple approach - split by punctuation)
    # This is a simplified approach; in real implementation you might want more sophisticated phrase detection
    import re
    
    # Split by common punctuation marks but keep them
    phrase_texts = re.split(r'([.!?;:,])', clean_text)
    phrases = []
    current_phrase = ""
    
    for part in phrase_texts:
        if part.strip():
            if part in '.!?;:,':
                if current_phrase.strip():
                    phrases.append(current_phrase.strip() + part)
                    current_phrase = ""
            else:
                current_phrase += part
    
    # Add remaining text as phrase if any
    if current_phrase.strip():
        phrases.append(current_phrase.strip())
    
    # Process each phrase
    current_pos = 0
    for i, phrase_text in enumerate(phrases, 1):
        if not phrase_text.strip():
            continue
            
        # Find phrase position in clean text
        start_pos = clean_text.find(phrase_text, current_pos)
        if start_pos == -1:
            # Try to find with some tolerance
            phrase_clean = phrase_text.strip()
            start_pos = clean_text.find(phrase_clean, current_pos)
        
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
            
            # Split phrase into words
            words = phrase_text.split()
            for j, word_text in enumerate(words, 1):
                word_data = {
                    "word_number": j,
                    "text": word_text
                }
                
                # Find Strong's code for this word
                word_start_in_phrase = phrase_text.find(word_text)
                word_start_in_verse = start_pos + word_start_in_phrase
                word_end_in_verse = word_start_in_verse + len(word_text)
                
                # Look for Strong's code that matches this word position
                # We need to find the best match based on word text and position
                best_match = None
                best_distance = float('inf')
                
                for strongs_code, mapping in strongs_mapping.items():
                    # Check if the Strong's word matches our word text
                    if mapping['word'].lower() == word_text.lower().rstrip('.,;:!?'):
                        # Calculate distance between word position and Strong's position
                        # We want the Strong's code that is closest to our word
                        distance = abs(word_start_in_verse - mapping['start'])
                        
                        if distance < best_distance:
                            best_distance = distance
                            best_match = strongs_code
                
                if best_match:
                    word_data["strong_id"] = best_match
                
                phrase_data["words"].append(word_data)
            
            json_data["phrases"].append(phrase_data)
    
    return json_data


def analyze_verse(verse_data: Dict) -> None:
    """
    Analyze a single verse and print results.
    
    Args:
        verse_data: Dictionary containing verse information
    """
    book_name = verse_data.get('book_name', 'Unknown')
    book = verse_data.get('book', 0)
    chapter = verse_data.get('chapter', 0)
    verse = verse_data.get('verse', 0)
    text = verse_data.get('text', '')
    
    print(f"\n{'='*80}")
    print(f"Book: {book_name} ({book})")
    print(f"Chapter: {chapter}, Verse: {verse}")
    print(f"{'='*80}")
    
    # Extract Strong's mapping
    clean_text, strongs_mapping = extract_strongs_mapping(text)
    
    # Print clean text
    print(f"\nCLEAN TEXT:")
    print(f"'{clean_text}'")
    
    # Print Strong's mapping
    if strongs_mapping:
        print(f"\nSTRONG'S MAPPING:")
        for strongs_code, mapping in strongs_mapping.items():
            print(f"  {strongs_code}: '{mapping['word']}' at position {mapping['start']}-{mapping['end']}")
    else:
        print(f"\nNO STRONG'S CODES FOUND")
    
    # Print original text for reference
    print(f"\nORIGINAL TEXT:")
    print(f"'{text}'")
    
    # Generate JSON data structure similar to import_tf_to_db.py
    json_data = generate_json_data(verse_data, clean_text, strongs_mapping)
    
    # Print JSON data
    print(f"\nJSON DATA (for json_data field):")
    print(json.dumps(json_data, indent=2, ensure_ascii=False))


def analyze_kjv_file(file_path: str, limit: Optional[int] = None, save_json: bool = False, json_file: str = 'kjv_analysis.json') -> None:
    """
    Analyze KJV JSON file.
    
    Args:
        file_path: Path to the JSON file
        limit: Maximum number of verses to process (None for all)
        save_json: Whether to save JSON data to file
        json_file: Output JSON file path
    """
    file_path = Path(file_path)
    
    if not file_path.exists():
        print(f"Error: File {file_path} does not exist")
        return
    
    print(f"Analyzing KJV file: {file_path}")
    print(f"Limit: {'All verses' if limit is None else f'{limit} verses'}")
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Extract metadata
        metadata = data.get('metadata', {})
        print(f"\nMETADATA:")
        print(f"  Name: {metadata.get('name', 'Unknown')}")
        print(f"  Short Name: {metadata.get('shortname', 'Unknown')}")
        print(f"  Module: {metadata.get('module', 'Unknown')}")
        print(f"  Year: {metadata.get('year', 'Unknown')}")
        print(f"  Language: {metadata.get('lang', 'Unknown')}")
        
        # Extract verses
        verses = data.get('verses', [])
        print(f"\nTotal verses in file: {len(verses)}")
        
        if limit:
            verses = verses[:limit]
            print(f"Processing first {len(verses)} verses")
        
        # Collect all JSON data if saving
        all_json_data = []
        
        # Process each verse
        for i, verse_data in enumerate(verses, 1):
            print(f"\n[{i}/{len(verses)}] Processing verse...")
            
            # Extract Strong's mapping for JSON generation
            text = verse_data.get('text', '')
            clean_text, strongs_mapping = extract_strongs_mapping(text)
            json_data = generate_json_data(verse_data, clean_text, strongs_mapping)
            
            # Add to collection if saving
            if save_json:
                all_json_data.append(json_data)
            
            # Analyze and display verse
            analyze_verse(verse_data)
            
            # Add pause for readability (only if not in automated mode)
            if i < len(verses) and limit is None:
                input("\nPress Enter to continue to next verse...")
        
        # Save JSON data if requested
        if save_json and all_json_data:
            output_data = {
                "metadata": metadata,
                "verses": all_json_data
            }
            
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, indent=2, ensure_ascii=False)
            
            print(f"\n{'='*80}")
            print(f"JSON data saved to: {json_file}")
            print(f"Total verses in JSON: {len(all_json_data)}")
        
        print(f"\n{'='*80}")
        print(f"Analysis complete! Processed {len(verses)} verses.")
        
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON file - {e}")
    except Exception as e:
        print(f"Error: {e}")


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description="Analyze KJV JSON file with Strong's codes",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python analyze_kjv_strongs.py kjv_strongs.json
  python analyze_kjv_strongs.py kjv_strongs.json --limit 5
  python analyze_kjv_strongs.py kjv_strongs.json --limit 10
  python analyze_kjv_strongs.py kjv_strongs.json --save-json --json-file analysis.json
  python analyze_kjv_strongs.py kjv_strongs.json --limit 3 --save-json
        """
    )
    
    parser.add_argument(
        'file_path',
        help='Path to the KJV JSON file'
    )
    
    parser.add_argument(
        '--limit',
        type=int,
        help='Maximum number of verses to process (default: all)'
    )
    
    parser.add_argument(
        '--save-json',
        action='store_true',
        help='Save JSON data to file'
    )
    
    parser.add_argument(
        '--json-file',
        type=str,
        default='kjv_analysis.json',
        help='Output JSON file path (default: kjv_analysis.json)'
    )
    
    args = parser.parse_args()
    
    analyze_kjv_file(args.file_path, args.limit, args.save_json, args.json_file)


if __name__ == "__main__":
    main()
