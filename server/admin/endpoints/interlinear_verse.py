from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select

from server.core.postgres.setup_db import get_session
from server.book.models.book import VerseMapper, Verse
from server.book.services.verse_service import VerseMapperService

router = APIRouter()
templates = Jinja2Templates(directory="server/templates")


@router.get("/interlinear/{verse_mapper_id}", response_class=HTMLResponse)
async def interlinear_verse(
    request: Request,
    verse_mapper_id: int,
    db: AsyncSession = Depends(get_session)
):
    """
    Display interlinear verse mapping page
    """
    # Get VerseMapper with related verses
    verse_mapper = await db.execute(
        select(VerseMapper)
        .where(VerseMapper.id == verse_mapper_id)
        .options(
            selectinload(VerseMapper.from_verse).selectinload(Verse.book),
            selectinload(VerseMapper.from_verse).selectinload(Verse.chapter),
            selectinload(VerseMapper.to_verse).selectinload(Verse.book),
            selectinload(VerseMapper.to_verse).selectinload(Verse.chapter)
        )
    )
    verse_mapper = verse_mapper.scalars().first()
    
    if not verse_mapper:
        raise HTTPException(status_code=404, detail="VerseMapper not found")
    
    # Prepare data for template
    json_mapping = verse_mapper.json_mapping or {}
    from_verse = verse_mapper.from_verse
    to_verse = verse_mapper.to_verse
    
    # Process data based on new structure
    phrases = []
    total_phrases = 0
    total_words = 0
    mapped_words = 0
    
    # Check if we have the new morphological mapping structure
    if json_mapping and any(key.startswith(('H', 'G')) for key in json_mapping.keys()):
        # New structure: {H7225: {from_word: {...}, to_word: {...}, translation: "..."}}
        mapped_words = len(json_mapping)
        
        # Group mappings by phrase for display
        from_phrases = []
        to_phrases = []
        
        # Get words from from_verse.json_data (support both structures)
        from_words = []
        if from_verse and from_verse.json_data:
            if 'phrases' in from_verse.json_data:
                # BHSA structure with phrases
                from_phrases = from_verse.json_data.get('phrases', [])
                total_phrases = len(from_phrases)
                for phrase in from_phrases:
                    from_words.extend(phrase.get('words', []))
            else:
                # KJV structure with direct words
                from_words = from_verse.json_data.get('words', [])
                total_phrases = 1  # Single "phrase" for KJV
            total_words = len(from_words)
        
        # Get words from to_verse.json_data (support both structures)
        to_words = []
        if to_verse and to_verse.json_data:
            if 'phrases' in to_verse.json_data:
                # BHSA structure with phrases
                to_phrases = to_verse.json_data.get('phrases', [])
                for phrase in to_phrases:
                    to_words.extend(phrase.get('words', []))
            else:
                # KJV structure with direct words
                to_words = to_verse.json_data.get('words', [])
        
        # Create interlinear display data
        if from_words and to_words:
            # Process words with mapping information
            processed_words = []
            for j, from_word in enumerate(from_words):
                word_data = {
                    'from_word': from_word,
                    'to_word': to_words[j] if j < len(to_words) else {},
                    'mapping': None,
                    'translation': None
                }
                
                # Find mapping for this word
                strong_id = from_word.get('strong_id')
                if strong_id and strong_id in json_mapping:
                    mapping_data = json_mapping[strong_id]
                    word_data['mapping'] = mapping_data
                    word_data['translation'] = mapping_data.get('translation', '')
                
                processed_words.append(word_data)
            
            # Create single phrase for display
            phrases.append({
                'from_phrase': {'text': from_verse.text if from_verse else '', 'words': from_words},
                'to_phrase': {'text': to_verse.text if to_verse else '', 'words': to_words},
                'words': processed_words,
                'from_text': from_verse.text if from_verse else '',
                'to_text': to_verse.text if to_verse else '',
                'text': from_verse.text if from_verse else ''  # Add text field for legacy compatibility
            })
    
    else:
        # Legacy structure: {phrases: [...]}
        if json_mapping and 'phrases' in json_mapping:
            phrases_data = json_mapping['phrases']
            total_phrases = len(phrases_data)
            
            for phrase_data in phrases_data:
                words = phrase_data.get('words', [])
                total_words += len(words)
                
                # Count mapped words (words with strong_id)
                phrase_mapped_words = sum(1 for word in words if word.get('strong_id'))
                mapped_words += phrase_mapped_words
                
                # Create mapping info
                mapping_info = None
                if 'mapping' in phrase_data:
                    mapping = phrase_data['mapping']
                    if isinstance(mapping, dict):
                        mapping_parts = []
                        for strong_id, coords in mapping.items():
                            if isinstance(coords, dict) and 'start' in coords and 'end' in coords:
                                mapping_parts.append(f"{strong_id}: {coords['start']}-{coords['end']}")
                        if mapping_parts:
                            mapping_info = "; ".join(mapping_parts)
                
                # Process words to add transliteration if available
                processed_words = []
                for word in words:
                    processed_word = word.copy()
                    
                    # Add transliteration if available
                    if 'translit' not in processed_word:
                        processed_word['translit'] = None
                    
                    processed_words.append(processed_word)
                
                phrases.append({
                    'text': phrase_data.get('text', ''),
                    'words': processed_words,
                    'mapping_info': mapping_info
                })
    
    # Calculate mapping percentage
    mapping_percentage = round((mapped_words / total_words * 100) if total_words > 0 else 0, 1)
    
    # Generate back URL
    back_url = request.url_for("admin:details", identity="verse-mapper", pk=verse_mapper_id)
    
    return templates.TemplateResponse(
        "interlinear_verse.html",
        {
            "request": request,
            "verse_mapper": verse_mapper,
            "from_verse": from_verse,
            "to_verse": to_verse,
            "json_mapping": json_mapping,
            "phrases": phrases,
            "total_phrases": total_phrases,
            "total_words": total_words,
            "mapped_words": mapped_words,
            "mapping_percentage": mapping_percentage,
            "back_url": back_url
        }
    )
