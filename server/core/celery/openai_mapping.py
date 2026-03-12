import os
import json
import logging
import time
from typing import Optional, Dict, Any, List
from openai import OpenAI
from server.config import settings
from server.core.celery.constants import OPENAI_MAPPING_CONTEXT

logger = logging.getLogger(__name__)

# Simplified context for Strong's to target text mapping
STRONGS_MAPPING_CONTEXT = """
You are tasked with mapping Strong's Concordance numbers to their corresponding positions in English target text.

You will receive:
1. A list of Strong's numbers (e.g., ["H7225", "H1254", "H430"])
2. English target text

Your task is to find where each Strong's number corresponds to in the English text and return ONLY the start and end positions.

### Instructions:
1. For each Strong's number, identify the corresponding English word/phrase
2. Find the exact start and end character positions in the target text
3. Return a simple mapping object
4. Be thorough - try to find as many mappings as possible
5. Consider that some Strong's numbers might correspond to multiple words or phrases
6. Some Strong's numbers might be implicit in the English translation (articles, prepositions, etc.)
7. Some Strong's numbers represent grammatical particles (like H853, H4480) that might not have direct English equivalents
8. Look for semantic equivalents even if the exact word structure differs

### Output Format:
Return ONLY a JSON object with Strong's numbers as keys and position objects as values:

{
  "H7225": {"start": 0, "end": 16},
  "H1254": {"start": 21, "end": 28},
  "H430": {"start": 17, "end": 20}
}

Note: The 'text' field will be automatically added by the system in post-processing based on the start/end positions.

### Important Rules:
- start and end are character positions in the target text (0-based)
- end position is exclusive (like Python slicing)
- If a Strong's number is not found in the target text, omit it from the result
- Focus ONLY on finding the English equivalent of each Strong's number
- Do not include any other data or metadata
- Try to map as many Strong's numbers as possible - be comprehensive

### Word Boundary Rules:
- Start position should be at the beginning of a word (after space or at text start)
- End position should be at the end of a word (before space, punctuation, or at text end)
- Do not cut words in the middle
- Include punctuation that belongs to the word (like apostrophes in contractions)
- Ensure complete words are captured, not partial fragments
"""


def validate_strongs_mapping_structure(data: Dict[str, Any]) -> tuple[bool, List[str]]:
    """
    Validate the Strong's mapping JSON structure returned by AI.
    
    Args:
        data: JSON data to validate
        
    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    errors = []
    
    if not isinstance(data, dict):
        errors.append("Response must be a JSON object")
        return False, errors
    
    # Check that all values are objects with start and end
    for strong_id, position_data in data.items():
        if not isinstance(strong_id, str):
            errors.append(f"Strong's ID must be a string: {strong_id}")
            continue
            
        if not isinstance(position_data, dict):
            errors.append(f"Position data for {strong_id} must be an object")
            continue
            
        if "start" not in position_data:
            errors.append(f"Missing 'start' field for {strong_id}")
            
        if "end" not in position_data:
            errors.append(f"Missing 'end' field for {strong_id}")
            
        # Validate that start and end are integers
        if "start" in position_data and not isinstance(position_data["start"], int):
            errors.append(f"'start' for {strong_id} must be an integer")
            
        if "end" in position_data and not isinstance(position_data["end"], int):
            errors.append(f"'end' for {strong_id} must be an integer")
            
        # Validate that start < end
        if ("start" in position_data and "end" in position_data and 
            isinstance(position_data["start"], int) and isinstance(position_data["end"], int) and
            position_data["start"] >= position_data["end"]):
            errors.append(f"start must be less than end for {strong_id}")
            
        # Validate text field if present (for enriched mappings)
        if "text" in position_data and not isinstance(position_data["text"], str):
            errors.append(f"'text' field for {strong_id} must be a string")
    
    return len(errors) == 0, errors


def validate_coordinate_mapping_structure(data: Dict[str, Any]) -> tuple[bool, List[str]]:
    """
    Validate the coordinate mapping JSON structure returned by AI.
    
    Args:
        data: JSON data to validate
        
    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    errors = []
    
    # Check required top-level fields
    required_fields = ["source_language", "target_language", "phrases", "sentences"]
    for field in required_fields:
        if field not in data:
            errors.append(f"Missing required field: {field}")
    
    if errors:
        return False, errors
    
    # Validate phrases structure
    if not isinstance(data["phrases"], list):
        errors.append("'phrases' must be a list")
    else:
        for i, phrase in enumerate(data["phrases"]):
            if not isinstance(phrase, dict):
                errors.append(f"phrases[{i}] must be a dictionary")
                continue
                
            # Check required phrase fields
            phrase_required = ["phrase_id", "source_text", "target_text", "maps"]
            for field in phrase_required:
                if field not in phrase:
                    errors.append(f"phrases[{i}] missing required field: {field}")
            
            # Validate maps structure
            if "maps" in phrase and isinstance(phrase["maps"], list):
                for j, map_item in enumerate(phrase["maps"]):
                    if not isinstance(map_item, dict):
                        errors.append(f"phrases[{i}].maps[{j}] must be a dictionary")
                        continue
                    
                    # Check required map fields for coordinate mapping
                    map_required = ["id", "start", "end", "text", "start_in_phrase", "end_in_phrase", "translations"]
                    for field in map_required:
                        if field not in map_item:
                            errors.append(f"phrases[{i}].maps[{j}] missing required field: {field}")
                    
                    # Validate translations
                    if "translations" in map_item and isinstance(map_item["translations"], list):
                        for k, translation in enumerate(map_item["translations"]):
                            if not isinstance(translation, dict):
                                errors.append(f"phrases[{i}].maps[{j}].translations[{k}] must be a dictionary")
                                continue
                            
                            # Check required translation fields
                            trans_required = ["id", "start", "end", "text", "start_in_phrase", "end_in_phrase"]
                            for field in trans_required:
                                if field not in translation:
                                    errors.append(f"phrases[{i}].maps[{j}].translations[{k}] missing required field: {field}")
    
    # Validate sentences structure (similar to phrases)
    if not isinstance(data["sentences"], list):
        errors.append("'sentences' must be a list")
    else:
        for i, sentence in enumerate(data["sentences"]):
            if not isinstance(sentence, dict):
                errors.append(f"sentences[{i}] must be a dictionary")
                continue
                
            # Check required sentence fields
            sentence_required = ["sentence_id", "source_text", "target_text", "maps"]
            for field in sentence_required:
                if field not in sentence:
                    errors.append(f"sentences[{i}] missing required field: {field}")
    
    return len(errors) == 0, errors


def validate_json_structure(data: Dict[str, Any]) -> tuple[bool, List[str]]:
    """
    Validate the JSON structure returned by AI mapping (legacy function).
    
    Args:
        data: JSON data to validate
        
    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    errors = []
    
    # Check required top-level fields
    required_fields = ["source_language", "target_language", "phrases", "sentences"]
    for field in required_fields:
        if field not in data:
            errors.append(f"Missing required field: {field}")
    
    if errors:
        return False, errors
    
    # Validate phrases structure
    if not isinstance(data["phrases"], list):
        errors.append("'phrases' must be a list")
    else:
        for i, phrase in enumerate(data["phrases"]):
            if not isinstance(phrase, dict):
                errors.append(f"phrases[{i}] must be a dictionary")
                continue
                
            # Check required phrase fields
            phrase_required = ["phrase_id", "source_text", "target_text", "maps"]
            for field in phrase_required:
                if field not in phrase:
                    errors.append(f"phrases[{i}] missing required field: {field}")
            
            # Validate maps structure
            if "maps" in phrase and isinstance(phrase["maps"], list):
                for j, map_item in enumerate(phrase["maps"]):
                    if not isinstance(map_item, dict):
                        errors.append(f"phrases[{i}].maps[{j}] must be a dictionary")
                        continue
                    
                    # Check required map fields
                    map_required = ["id", "start", "end", "text", "translations"]
                    for field in map_required:
                        if field not in map_item:
                            errors.append(f"phrases[{i}].maps[{j}] missing required field: {field}")
                    
                    # Validate translations
                    if "translations" in map_item and isinstance(map_item["translations"], list):
                        for k, translation in enumerate(map_item["translations"]):
                            if not isinstance(translation, dict):
                                errors.append(f"phrases[{i}].maps[{j}].translations[{k}] must be a dictionary")
                                continue
                            
                            # Check required translation fields
                            trans_required = ["id", "start", "end", "text"]
                            for field in trans_required:
                                if field not in translation:
                                    errors.append(f"phrases[{i}].maps[{j}].translations[{k}] missing required field: {field}")
    
    # Validate sentences structure (similar to phrases but without sg_id)
    if not isinstance(data["sentences"], list):
        errors.append("'sentences' must be a list")
    else:
        for i, sentence in enumerate(data["sentences"]):
            if not isinstance(sentence, dict):
                errors.append(f"sentences[{i}] must be a dictionary")
                continue
                
            # Check required sentence fields
            sentence_required = ["sentence_id", "source_text", "target_text", "maps"]
            for field in sentence_required:
                if field not in sentence:
                    errors.append(f"sentences[{i}] missing required field: {field}")
    
    return len(errors) == 0, errors


client = OpenAI(
  api_key=settings.OPENAI_API_KEY
)
context = OPENAI_MAPPING_CONTEXT


def map_strongs_to_target_text(strongs_list: List[str], target_text: str) -> tuple[str, dict]:
    """
    Map Strong's numbers to their positions in target text using OpenAI API.
    
    Args:
        strongs_list: List of Strong's numbers (e.g., ["H7225", "H1254", "H430"])
        target_text: English target text
        
    Returns:
        Tuple of (error_message, mapping_data)
    """
    # Prepare the input for AI
    user_text = f"""
Strong's Numbers to map: {json.dumps(strongs_list)}
Target Text: "{target_text}"

Please carefully analyze the target text and map each Strong's number to its corresponding position.
Remember:
- Some Strong's numbers might correspond to multiple words
- Some might be implicit in the translation (articles, prepositions, etc.)
- Try to find as many mappings as possible
- Be thorough in your analysis

Return ONLY the mapping object with start and end positions. Do not include any text content - the system will extract text fragments automatically in post-processing.
"""
    
    try:
        logger.info(f"Starting Strong's mapping for {len(strongs_list)} Strong's numbers in target text: '{target_text[:50]}...'")
        
        model_4_mini = "gpt-4o-mini"
        model_5_mini = "gpt-5-mini"
        model_5 = "gpt-5"
        model = model_5

        start_time = time.monotonic()
        completion = client.chat.completions.create(
          model=model,
          store=True,
          messages=[
            {"role": "system", "content": STRONGS_MAPPING_CONTEXT},
            {"role": "user", "content": user_text}
          ],
          response_format={"type": "json_object"}
        )
        elapsed_ms = int((time.monotonic() - start_time) * 1000)

        usage = getattr(completion, "usage", None) or {}
        prompt_tokens = getattr(usage, "prompt_tokens", None) if hasattr(usage, "prompt_tokens") else usage.get("prompt_tokens") if isinstance(usage, dict) else None
        completion_tokens = getattr(usage, "completion_tokens", None) if hasattr(usage, "completion_tokens") else usage.get("completion_tokens") if isinstance(usage, dict) else None
        total_tokens = getattr(usage, "total_tokens", None) if hasattr(usage, "total_tokens") else usage.get("total_tokens") if isinstance(usage, dict) else None

        logger.info(
            f"LLM call finished: model={model}, latency_ms={elapsed_ms}, "
            f"prompt_tokens={prompt_tokens}, completion_tokens={completion_tokens}, total_tokens={total_tokens}"
        )
        content = completion.choices[0].message.content
        error_msg = None

        if content:
            try:
                result = json.loads(content)
                if isinstance(result, dict):
                    # Validate Strong's mapping structure
                    is_valid, validation_errors = validate_strongs_mapping_structure(result)
                    
                    if not is_valid:
                        error_msg = f"Strong's mapping validation failed: {validation_errors}"
                        logger.error(error_msg)
                        logger.error(f"Invalid Strong's mapping content: {content}")
                        
                        return error_msg, {}
                    
                    # Enrich mapping with text fragments in post-processing
                    enriched_result = enrich_mapping_with_text(result, target_text)
                    
                    logger.info(f"Successfully created Strong's mapping with {len(enriched_result)} mappings out of {len(strongs_list)} requested")
                    logger.info("Text fragments added in post-processing")
                    if len(enriched_result) < len(strongs_list):
                        mapped_strongs = set(enriched_result.keys())
                        requested_strongs = set(strongs_list)
                        unmapped = requested_strongs - mapped_strongs
                        logger.warning(f"Unmapped Strong's numbers: {sorted(unmapped)}")
                    return None, enriched_result
                else:
                    error_msg = f"OpenAI returned non-dict result: {type(result)}, content: {content}"
                    logger.error(error_msg)
                    return error_msg, {}
            except json.JSONDecodeError as e:
                error_msg = f"JSON decode error: {e}, content type: {type(content)}, content: {content}"
                logger.error(error_msg)
                return error_msg, {}
            except Exception as e:
                error_msg = f"Unexpected error parsing OpenAI response: {e}, content: {content}"
                logger.error(error_msg)   
                return error_msg, {}
        else:
            error_msg = "OpenAI returned empty content"
            logger.error(error_msg)
            return error_msg, {}
            
    except Exception as e:
        error_msg = f"Error calling OpenAI API: {e}"
        logger.error(error_msg)
        return error_msg, {}


def _is_valid_word_boundary(text: str, start: int, end: int) -> bool:
    """
    Check if the given start/end positions represent valid word boundaries.
    
    Args:
        text: The target text
        start: Start position
        end: End position
        
    Returns:
        True if the boundary is valid, False otherwise
    """
    if start >= end or start < 0 or end > len(text):
        return False
    
    # Check if start is at word boundary (after space or at beginning)
    if start > 0 and text[start-1] not in ' \t\n':
        return False
    
    # Check if end is at word boundary (before space, punctuation, or at end)
    if end < len(text) and text[end] not in ' \t\n.,!?;:':
        return False
    
    return True


def _fix_word_boundary(text: str, start: int, end: int) -> tuple[int, int]:
    """
    Try to fix word boundary by finding the closest complete word.
    
    Args:
        text: The target text
        start: Start position
        end: End position
        
    Returns:
        Tuple of (fixed_start, fixed_end)
    """
    # Find all word boundaries in the text
    words = []
    word_start = 0
    
    for i, char in enumerate(text):
        if char in ' \t\n.,!?;:':
            if word_start < i:
                words.append((word_start, i))
            word_start = i + 1
    
    # Add the last word if it doesn't end with punctuation
    if word_start < len(text):
        words.append((word_start, len(text)))
    
    # Find the word that has the most overlap with the original range
    best_word = None
    best_overlap = -1
    
    for word_start, word_end in words:
        # Calculate overlap
        overlap_start = max(start, word_start)
        overlap_end = min(end, word_end)
        overlap = max(0, overlap_end - overlap_start)
        
        if overlap > best_overlap:
            best_overlap = overlap
            best_word = (word_start, word_end)
    
    # If no word has overlap, find the closest word
    if best_word is None:
        # Find the word with the minimum distance to the original range
        min_distance = float('inf')
        for word_start, word_end in words:
            # Calculate distance from range center to word center
            range_center = (start + end) / 2
            word_center = (word_start + word_end) / 2
            distance = abs(range_center - word_center)
            
            if distance < min_distance:
                min_distance = distance
                best_word = (word_start, word_end)
    
    return best_word if best_word else (start, end)


def enrich_mapping_with_text(mapping: Dict[str, Any], target_text: str) -> Dict[str, Any]:
    """
    Post-processing function to enrich Strong's mapping with text fragments.
    This function extracts text fragments from target text based on start/end positions
    provided by AI mapping, without requiring AI to include text content.
    
    Args:
        mapping: Dictionary with Strong's numbers as keys and position data as values
        target_text: The target text to extract fragments from
        
    Returns:
        Enriched mapping with 'text' field added to each entry
    """
    enriched_mapping = {}
    
    for strong_id, position_data in mapping.items():
        start = position_data.get('start', 0)
        end = position_data.get('end', 0)
        
        # Extract text fragment
        try:
            text_fragment = target_text[start:end]
            
            # Validate word boundaries
            if text_fragment and not _is_valid_word_boundary(target_text, start, end):
                logger.warning(f"Invalid word boundary for {strong_id}: '{text_fragment}' at {start}-{end}")
                # Try to fix the boundary
                start, end = _fix_word_boundary(target_text, start, end)
                text_fragment = target_text[start:end]
                logger.info(f"Fixed boundary for {strong_id}: '{text_fragment}' at {start}-{end}")
                
        except (IndexError, TypeError):
            logger.warning(f"Invalid position data for {strong_id}: start={start}, end={end}")
            text_fragment = ""
        
        # Create enriched entry
        enriched_entry = {
            'start': start,
            'end': end,
            'text': text_fragment
        }
        
        enriched_mapping[strong_id] = enriched_entry
        
        logger.debug(f"Enriched {strong_id}: '{text_fragment}' at positions {start}-{end}")
    
    return enriched_mapping


def extract_strongs_from_verse_data(verse_json_data: Dict[str, Any]) -> List[str]:
    """
    Extract all Strong's numbers from verse JSON data.
    
    Args:
        verse_json_data: Verse data containing phrases and words with Strong's numbers
        
    Returns:
        List of unique Strong's numbers found in the verse
    """
    strongs_set = set()
    
    for phrase in verse_json_data.get('phrases', []):
        for word in phrase.get('words', []):
            strong_id = word.get('strong_id')
            if strong_id:
                strongs_set.add(strong_id)
    
    strongs_list = sorted(list(strongs_set))
    logger.info(f"Extracted {len(strongs_list)} Strong's numbers from verse data: {strongs_list}")
    return strongs_list


def create_simple_strongs_mapping(verse_json_data: Dict[str, Any], target_text: str) -> tuple[str, dict]:
    """
    Create simple Strong's to target text mapping.
    
    Args:
        verse_json_data: Verse data containing Strong's numbers
        target_text: English target text
        
    Returns:
        Tuple of (error_message, mapping_data)
    """
    try:
        logger.info(f"Creating simple Strong's mapping for target text: '{target_text[:50]}...'")
        
        # Step 1: Extract Strong's numbers from verse data
        strongs_list = extract_strongs_from_verse_data(verse_json_data)
        
        if not strongs_list:
            error_msg = "No Strong's numbers found in verse data"
            logger.warning(error_msg)
            return error_msg, {}
        
        # Step 2: Map Strong's numbers to target text positions
        error_msg, mapping_data = map_strongs_to_target_text(strongs_list, target_text)
        
        if error_msg:
            logger.error(f"Failed to create Strong's mapping: {error_msg}")
            return error_msg, {}
        
        logger.info(f"Successfully created simple Strong's mapping with {len(mapping_data)} mappings")
        return None, mapping_data
        
    except Exception as e:
        error_msg = f"Error creating simple Strong's mapping: {e}"
        logger.error(error_msg, exc_info=True)
        return error_msg, {}


def map_texts_with_coordinates(hebrew_text: str, english_text: str, verse_json_data: Dict[str, Any]) -> tuple[str, dict]:
    """
    Map Hebrew and English texts using OpenAI API to get ONLY coordinate mappings.
    All other data (morphology, Strong's numbers, etc.) comes from existing verse_json_data.
    
    Args:
        hebrew_text: Hebrew source text
        english_text: English target text
        verse_json_data: Existing verse data with morphology, positions, and Strong's numbers
        
    Returns:
        Tuple of (error_message, coordinate_mapping_data)
    """
    # Prepare the input for AI with existing verse data
    user_text = f"""
Hebrew Text: '{hebrew_text}'
English Text: '{english_text}'

Existing Hebrew Verse Data (for reference - do not include this data in your response):
{json.dumps(verse_json_data, ensure_ascii=False, indent=2)}

Your task: Provide ONLY coordinate mappings between Hebrew and English texts.
Use the existing verse data as reference for word boundaries and structure, but return only coordinates.
"""
    
    try:
        logger.info(f"Starting coordinate mapping for Hebrew: '{hebrew_text[:50]}...' and English: '{english_text[:50]}...'")
        
        completion = client.chat.completions.create(
          model="gpt-4o-mini",
          store=True,
          messages=[
            {"role": "system", "content": STRONGS_MAPPING_CONTEXT},
            {"role": "user", "content": user_text}
          ],
          response_format={"type": "json_object"}
        )
        content = completion.choices[0].message.content
        error_msg = None

        if content:
            try:
                result = json.loads(content)
                if isinstance(result, dict):
                    # Validate coordinate mapping structure
                    is_valid, validation_errors = validate_coordinate_mapping_structure(result)
                    
                    if not is_valid:
                        error_msg = f"Coordinate mapping validation failed: {validation_errors}"
                        logger.error(error_msg)
                        logger.error(f"Invalid coordinate mapping content: {content}")
                        
                        return error_msg, {}
                    
                    logger.info(f"Successfully created coordinate mapping with {len(result.get('phrases', []))} phrases and {len(result.get('sentences', []))} sentences")
                    return None, result
                else:
                    error_msg = f"OpenAI returned non-dict result: {type(result)}, content: {content}"
                    logger.error(error_msg)
                    return error_msg, {}
            except json.JSONDecodeError as e:
                error_msg = f"JSON decode error: {e}, content type: {type(content)}, content: {content}"
                logger.error(error_msg)
                return error_msg, {}
            except Exception as e:
                error_msg = f"Unexpected error parsing OpenAI response: {e}, content: {content}"
                logger.error(error_msg)   
                return error_msg, {}
        else:
            error_msg = "OpenAI returned empty content"
            logger.error(error_msg)
            return error_msg, {}
            
    except Exception as e:
        error_msg = f"Error calling OpenAI API: {e}"
        logger.error(error_msg)
        return error_msg, {}


def merge_coordinates_with_verse_data(coordinate_mapping: Dict[str, Any], verse_json_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Merge coordinate mapping data with existing verse data to create complete mapping.
    
    Args:
        coordinate_mapping: AI-generated coordinate mapping data
        verse_json_data: Existing verse data with morphology, positions, and Strong's numbers
        
    Returns:
        Complete mapping data with coordinates and existing verse data
    """
    if not coordinate_mapping or not verse_json_data:
        return coordinate_mapping or {}
    
    # Create a copy of the coordinate mapping to avoid modifying the original
    merged_data = json.loads(json.dumps(coordinate_mapping))
    
    # Get existing phrases from verse data
    existing_phrases = verse_json_data.get('phrases', [])
    
    # Create a mapping of phrase positions to existing phrase data
    phrase_data_map = {}
    for phrase in existing_phrases:
        phrase_number = phrase.get('phrase_number')
        if phrase_number is not None:
            phrase_data_map[phrase_number] = phrase
    
    # Merge coordinate data with existing phrase data
    for phrase in merged_data.get('phrases', []):
        phrase_id = phrase.get('phrase_id', '')
        
        # Try to extract phrase number from phrase_id (e.g., "phrase_1" -> 1)
        try:
            phrase_number = int(phrase_id.split('_')[-1]) if '_' in phrase_id else None
        except (ValueError, IndexError):
            phrase_number = None
        
        # Get existing phrase data if available
        existing_phrase = phrase_data_map.get(phrase_number) if phrase_number is not None else None
        
        if existing_phrase:
            # Add existing phrase data to coordinate mapping
            phrase.update({
                'phrase_number': phrase_number,
                'start_position': existing_phrase.get('start_position'),
                'end_position': existing_phrase.get('end_position'),
                'words': existing_phrase.get('words', [])
            })
            
            # Merge word data with coordinate data
            for map_item in phrase.get('maps', []):
                # Try to match map item with existing word data
                map_text = map_item.get('text', '').strip()
                
                # Find matching word in existing phrase data
                for word in existing_phrase.get('words', []):
                    word_text = word.get('text', '').strip()
                    if word_text == map_text:
                        # Add existing word data to map item
                        map_item.update({
                            'word_number': word.get('word_number'),
                            'lex': word.get('lex'),
                            'gloss': word.get('gloss'),
                            'pos': word.get('pos'),
                            'morphology': word.get('morphology'),
                            'strong_id': word.get('strong_id')
                        })
                        break
    
    # Add verse metadata
    merged_data.update({
        'chapter': verse_json_data.get('chapter'),
        'verse': verse_json_data.get('verse'),
        'text': verse_json_data.get('text'),
        'length': verse_json_data.get('length')
    })
    
    logger.info(f"Successfully merged coordinate mapping with existing verse data")
    return merged_data


def create_complete_mapping(hebrew_text: str, english_text: str, verse_json_data: Dict[str, Any]) -> tuple[str, dict]:
    """
    Create complete mapping by combining AI-generated coordinates with existing verse data.
    
    Args:
        hebrew_text: Hebrew source text
        english_text: English target text
        verse_json_data: Existing verse data with morphology, positions, and Strong's numbers
        
    Returns:
        Tuple of (error_message, complete_mapping_data)
    """
    try:
        logger.info(f"Creating complete mapping for Hebrew: '{hebrew_text[:50]}...' and English: '{english_text[:50]}...'")
        
        # Step 1: Get coordinate mapping from AI
        error_msg, coordinate_mapping = map_texts_with_coordinates(hebrew_text, english_text, verse_json_data)
        
        if error_msg:
            logger.error(f"Failed to get coordinate mapping: {error_msg}")
            return error_msg, {}
        
        if not coordinate_mapping:
            error_msg = "No coordinate mapping data received from AI"
            logger.error(error_msg)
            return error_msg, {}
        
        # Step 2: Merge coordinates with existing verse data
        complete_mapping = merge_coordinates_with_verse_data(coordinate_mapping, verse_json_data)
        
        logger.info(f"Successfully created complete mapping with {len(complete_mapping.get('phrases', []))} phrases")
        return None, complete_mapping
        
    except Exception as e:
        error_msg = f"Error creating complete mapping: {e}"
        logger.error(error_msg, exc_info=True)
        return error_msg, {}


def map_texts(hebrew_text: str, english_text: str) -> tuple[str, dict]:
    """
    Map Hebrew and English texts using OpenAI API with comprehensive validation and logging.
    
    Args:
        hebrew_text: Hebrew source text
        english_text: English target text
        
    Returns:
        Dict with mapping data or empty dict on error
    """
    user_text = f"Hebrew Text: '{hebrew_text}'; English Text: '{english_text}' "
    
    try:
        logger.info(f"Starting text mapping for Hebrew: '{hebrew_text[:50]}...' and English: '{english_text[:50]}...'")
        
        completion = client.chat.completions.create(
          model="gpt-4o-mini",
          store=True,
          messages=[
            {"role": "system", "content": context},
            { "role": "user", "content": user_text}
          ],
          response_format={"type": "json_object"}
        )
        content = completion.choices[0].message.content
        error_msg = None

        if content:
            try:
                result = json.loads(content)
                if isinstance(result, dict):
                    # Validate JSON structure
                    is_valid, validation_errors = validate_json_structure(result)
                    
                    if not is_valid:
                        error_msg = f"JSON structure validation failed: {validation_errors}"
                        logger.error(error_msg)
                        logger.error(f"Invalid JSON content: {content}")
                        
                        return error_msg, {}
                    
                    logger.info(f"Successfully mapped texts with {len(result.get('phrases', []))} phrases and {len(result.get('sentences', []))} sentences")
                    return None, result
                else:
                    error_msg = f"OpenAI returned non-dict result: {type(result)}, content: {content}"
                    logger.error(error_msg)
                    return error_msg, {}
            except json.JSONDecodeError as e:
                error_msg = f"JSON decode error: {e}, content type: {type(content)}, content: {content}"
                logger.error(error_msg)
                return error_msg, {}
            except Exception as e:
                error_msg = f"Unexpected error parsing OpenAI response: {e}, content: {content}"
                logger.error(error_msg)   
                return error_msg, {}
        else:
            error_msg = "OpenAI returned empty content"
            logger.error(error_msg)
            return error_msg, {}
            
    except Exception as e:
        error_msg = f"Error calling OpenAI API: {e}"
        logger.error(error_msg)
        return error_msg, {}

