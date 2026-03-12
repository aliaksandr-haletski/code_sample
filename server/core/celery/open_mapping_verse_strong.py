import json
import logging
import time
from typing import Optional, Dict, Any
from openai import OpenAI
from server.config import settings
from server.core.celery.constants import OPENAI_MAPPING_CONTEXT_WITH_STRONG_NUMBERS

logger = logging.getLogger(__name__)

client = OpenAI(
  api_key=settings.OPENAI_API_KEY
)
context = OPENAI_MAPPING_CONTEXT_WITH_STRONG_NUMBERS


def validate_ai_response(ai_response: Dict[str, Any]) -> bool:
    """
    Validate AI response format for Strong's numbers enhancement
    """
    if not isinstance(ai_response, dict):
        logger.error("AI response is not a dictionary")
        return False
    
    if 'phrases' not in ai_response:
        logger.error("AI response missing 'phrases' key")
        return False
    
    if not isinstance(ai_response['phrases'], list):
        logger.error("AI response 'phrases' is not a list")
        return False
    
    for phrase in ai_response['phrases']:
        if not isinstance(phrase, dict):
            logger.error("AI response phrase is not a dictionary")
            return False
        
        if 'words' not in phrase:
            logger.error("AI response phrase missing 'words' key")
            return False
        
        if not isinstance(phrase['words'], list):
            logger.error("AI response phrase 'words' is not a list")
            return False
        
        for word in phrase['words']:
            if not isinstance(word, dict):
                logger.error("AI response word is not a dictionary")
                return False
            
            if 'word_number' not in word:
                logger.error("AI response word missing 'word_number' key")
                return False
            
            # strong_id is optional - only for words that have Strong's numbers
            if 'strong_id' in word:
                strong_id = word['strong_id']
                if not isinstance(strong_id, str):
                    logger.error("AI response strong_id is not a string")
                    return False
                
                # Check if strong_id follows the format H#### or G####
                if not (strong_id.startswith("H") or strong_id.startswith("G")):
                    logger.error(f"AI response strong_id '{strong_id}' does not start with H or G")
                    return False
                
                try:
                    int(strong_id[1:])
                except ValueError:
                    logger.error(f"AI response strong_id '{strong_id}' has invalid number format")
                    return False
    
    return True


def enhance_word_with_strongs(word_data: Dict[str, Any], strong_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Enhance a single word with Strong's number information
    """
    if not isinstance(word_data, dict):
        return word_data
    
    # Check if word already has Strong's information
    if 'strong_id' in word_data and word_data['strong_id']:
        return word_data
    
    # Add Strong's ID if provided
    if strong_id:
        word_data['strong_id'] = strong_id
        logger.info(f"Added Strong's ID '{strong_id}' for word '{word_data.get('text', '')}'")
    
    return word_data


def enhance_phrase_with_strongs(phrase_data: Dict[str, Any], ai_phrase_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Enhance a phrase with Strong's numbers for its words using AI response
    """
    if 'words' not in phrase_data:
        return phrase_data
    
    # If we have AI response data, use it to enhance words
    if ai_phrase_data and 'words' in ai_phrase_data:
        ai_words = {word.get('word_number'): word.get('strong_id') for word in ai_phrase_data['words']}
        
        for word in phrase_data['words']:
            word_number = word.get('word_number')
            strong_id = ai_words.get(word_number) if word_number else None
            enhance_word_with_strongs(word, strong_id)
    
    return phrase_data


def enhance_verse_json_data(json_data: Dict[str, Any], ai_response: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Enhance verse JSON data with Strong's numbers using AI response
    """
    if not json_data or 'phrases' not in json_data:
        return json_data
    
    logger.info(f"Starting enhancement of {len(json_data['phrases'])} phrases")
    
    # If we have AI response, use it to enhance phrases
    if ai_response and 'phrases' in ai_response:
        ai_phrases = {phrase.get('phrase_number'): phrase for phrase in ai_response['phrases']}
        
        for phrase in json_data['phrases']:
            phrase_number = phrase.get('phrase_number')
            ai_phrase_data = ai_phrases.get(phrase_number) if phrase_number else None
            enhance_phrase_with_strongs(phrase, ai_phrase_data)
    
    logger.info(f"Enhancement completed, checking for strong_id fields")
    # Count words with strong_id
    words_with_strongs = 0
    for phrase in json_data['phrases']:
        for word in phrase.get('words', []):
            if 'strong_id' in word:
                words_with_strongs += 1
    
    logger.info(f"Found {words_with_strongs} words with strong_id after enhancement")
    return json_data


def enhance_verse_with_strongs(verse_json_data: Dict[str, Any], original_json_data: Optional[Dict[str, Any]] = None) -> tuple[Optional[str], Optional[Dict[str, Any]]]:
    """
    Enhance verse JSON data with Strong's numbers using OpenAI API for BHSA translation only
    
    Args:
        verse_json_data: Verse JSON data to enhance
        original_json_data: Original verse JSON data
    Returns:
        Tuple of (error_message, enhanced_json_data)
    """
    if not verse_json_data:
        return "No verse JSON data provided", None
    
    try:
        logger.info(f"Starting Strong's numbers enhancement for verse with {len(verse_json_data.get('phrases', []))} phrases")
        
        # Prepare the user text with verse data
        user_text = f"Verse JSON data: {json.dumps(verse_json_data, ensure_ascii=False)}"
        
        model = "gpt-4o-mini"
        model_4_mini = "gpt-4o-mini"
        model_5_mini = "gpt-5-mini"
        model_5 = "gpt-5"
        model = model_5
        start_time = time.monotonic()
        completion = client.chat.completions.create(
            model=model,
            store=True,
            messages=[
                {"role": "system", "content": context},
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
            f"EV LLM call finished: model={model}, latency_ms={elapsed_ms}, "
            f"prompt_tokens={prompt_tokens}, completion_tokens={completion_tokens}, total_tokens={total_tokens}"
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
                ai_response = json.loads(json_content)
                
                # Validate the response format
                if validate_ai_response(ai_response):
                    logger.info("AI response validation passed")
                    
                    # Enhance the original JSON data with Strong's numbers
                    enhanced_json = enhance_verse_json_data(original_json_data, ai_response)
                    
                    # Count words with Strong's numbers
                    words_with_strongs = 0
                    for phrase in enhanced_json.get('phrases', []):
                        for word in phrase.get('words', []):
                            if 'strong_id' in word:
                                words_with_strongs += 1
                    
                    logger.info(f"Successfully enhanced verse with Strong's numbers for {words_with_strongs} words")
                    return None, enhanced_json
                else:
                    error_msg = "AI response validation failed"
                    logger.error(error_msg)
                    return error_msg, None
                    
            except json.JSONDecodeError as e:
                error_msg = f"Failed to parse AI response as JSON: {e}"
                logger.error(error_msg)
                logger.error(f"Extracted JSON content: {json_content[:200]}...")
                return error_msg, None
        else:
            error_msg = "OpenAI returned empty content"
            logger.error(error_msg)
            return error_msg, None
            
    except Exception as e:
        error_msg = f"Error calling OpenAI API: {e}"
        logger.error(error_msg)
        return error_msg, None
