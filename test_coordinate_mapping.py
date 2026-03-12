#!/usr/bin/env python3
"""
Test script for coordinate mapping functionality.
This script tests the new coordinate-only mapping approach.
"""

import os
import sys
import json
from pathlib import Path

# Add the server directory to Python path
server_dir = Path(__file__).parent / "server"
sys.path.insert(0, str(server_dir))

from server.core.celery.openai_mapping import create_simple_strongs_mapping

def test_simple_strongs_mapping():
    """Test the simple Strong's mapping functionality."""
    
    # Sample English target text
    target_text = "In the beginning God created the heavens and the earth"
    
    # Sample verse JSON data (similar to what we have in the database)
    verse_json_data = {
        "chapter": 1,
        "verse": 1,
        "text": "בְּרֵאשִׁית בָּרָא אֱלֹהִים אֵת הַשָּׁמַיִם וְאֵת הָאָרֶץ",
        "length": 66,
        "phrases": [
            {
                "phrase_number": 1,
                "text": "בְּרֵאשִׁית ",
                "start_position": 0,
                "end_position": 13,
                "words": [
                    {
                        "word_number": 1,
                        "text": "בְּ",
                        "lex": "B",
                        "gloss": "in",
                        "pos": "prep",
                        "strong_id": "H1004"
                    },
                    {
                        "word_number": 2,
                        "text": "רֵאשִׁית ",
                        "lex": "R>CJT/",
                        "gloss": "beginning",
                        "pos": "subs",
                        "morphology": {"gender": "f", "number": "sg", "state": "a"},
                        "strong_id": "H7225"
                    }
                ]
            },
            {
                "phrase_number": 2,
                "text": "בָּרָא ",
                "start_position": 13,
                "end_position": 21,
                "words": [
                    {
                        "word_number": 1,
                        "text": "בָּרָא ",
                        "lex": "BR>[",
                        "gloss": "create",
                        "pos": "verb",
                        "morphology": {"gender": "m", "number": "sg", "person": "p3", "verbal_stem": "qal", "verbal_tense": "perf"},
                        "strong_id": "H1254"
                    }
                ]
            },
            {
                "phrase_number": 3,
                "text": "אֱלֹהִים ",
                "start_position": 21,
                "end_position": 31,
                "words": [
                    {
                        "word_number": 1,
                        "text": "אֱלֹהִים ",
                        "lex": ">LHJM/",
                        "gloss": "god(s)",
                        "pos": "subs",
                        "morphology": {"gender": "m", "number": "pl", "state": "a"},
                        "strong_id": "H430"
                    }
                ]
            },
            {
                "phrase_number": 4,
                "text": "אֵת הַשָּׁמַיִם וְאֵת הָאָרֶץ",
                "start_position": 31,
                "end_position": 66,
                "words": [
                    {
                        "word_number": 1,
                        "text": "אֵת ",
                        "lex": ">T",
                        "gloss": "<object marker>",
                        "pos": "prep",
                        "strong_id": "H853"
                    },
                    {
                        "word_number": 2,
                        "text": "הַ",
                        "lex": "H",
                        "gloss": "the",
                        "pos": "art"
                    },
                    {
                        "word_number": 3,
                        "text": "שָּׁמַיִם ",
                        "lex": "CMJM/",
                        "gloss": "heavens",
                        "pos": "subs",
                        "morphology": {"gender": "m", "number": "pl", "state": "a"},
                        "strong_id": "H8064"
                    },
                    {
                        "word_number": 4,
                        "text": "וְ",
                        "lex": "W",
                        "gloss": "and",
                        "pos": "conj"
                    },
                    {
                        "word_number": 5,
                        "text": "אֵת ",
                        "lex": ">T",
                        "gloss": "<object marker>",
                        "pos": "prep",
                        "strong_id": "H853"
                    },
                    {
                        "word_number": 6,
                        "text": "הָ",
                        "lex": "H",
                        "gloss": "the",
                        "pos": "art"
                    },
                    {
                        "word_number": 7,
                        "text": "אָרֶץ",
                        "lex": ">RY/",
                        "gloss": "earth",
                        "pos": "subs",
                        "morphology": {"gender": "unknown", "number": "sg", "state": "a"},
                        "strong_id": "H776"
                    }
                ]
            }
        ]
    }
    
    print("Testing simple Strong's mapping functionality...")
    print(f"Target text: {target_text}")
    print(f"Verse data has {len(verse_json_data['phrases'])} phrases")
    
    # Extract Strong's numbers for display
    from server.core.celery.openai_mapping import extract_strongs_from_verse_data
    strongs_list = extract_strongs_from_verse_data(verse_json_data)
    print(f"Strong's numbers found: {strongs_list}")
    print()
    
    # Test the simple Strong's mapping
    error_msg, mapping_data = create_simple_strongs_mapping(verse_json_data, target_text)
    
    if error_msg:
        print(f"❌ Error: {error_msg}")
        return False
    
    if not mapping_data:
        print("❌ No mapping data returned")
        return False
    
    print("✅ Successfully created simple Strong's mapping!")
    print(f"Mapping contains {len(mapping_data)} Strong's number mappings")
    print()
    
    # Display the result
    print("Simple Strong's mapping result:")
    print(json.dumps(mapping_data, ensure_ascii=False, indent=2))
    
    # Show the mapped text segments
    print("\nMapped text segments:")
    for strong_id, position in mapping_data.items():
        start = position['start']
        end = position['end']
        text_segment = target_text[start:end]
        print(f"{strong_id}: '{text_segment}' (positions {start}-{end})")
    
    # Test completed successfully
    assert True

if __name__ == "__main__":
    # Check if OpenAI API key is available
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ OPENAI_API_KEY environment variable not set")
        print("Please set your OpenAI API key before running this test")
        sys.exit(1)
    
    success = test_simple_strongs_mapping()
    if success:
        print("\n🎉 Test completed successfully!")
    else:
        print("\n❌ Test failed!")
        sys.exit(1)
