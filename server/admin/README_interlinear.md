# Interlinear Verse Mapping Page

## Overview
This feature provides an interlinear display of verse mappings in the admin panel, showing the relationship between source and target verses with detailed word-by-word analysis.

## Files Created

### 1. HTML Template
- **File**: `server/templates/interlinear_verse.html`
- **Purpose**: Renders the interlinear verse mapping page
- **Features**:
  - Side-by-side display of source and target verses
  - Phrase-by-phrase breakdown with word analysis
  - Strong's numbers, glosses, and morphological information
  - Mapping statistics and coverage

### 2. API Endpoint
- **File**: `server/admin/endpoints/interlinear_verse.py`
- **Route**: `/api/admin/interlinear/{verse_mapper_id}`
- **Purpose**: Serves the interlinear page with processed data
- **Features**:
  - Loads VerseMapper with related verses
  - Processes JSON mapping data
  - Calculates mapping statistics
  - Provides template context

### 3. Admin Integration
- **File**: `server/admin/admin_models/verse_mapper_admin.py`
- **Changes**:
  - Added `interlinear_link()` method
  - Added "Interlinear View" column to detail view
  - Creates clickable link to interlinear page

### 4. Main App Integration
- **File**: `server/main.py`
- **Changes**:
  - Registered interlinear endpoint in admin API router

## Usage

### Accessing the Interlinear View
1. Go to Admin Panel → VerseMappers
2. Click on a VerseMapper to view details
3. Click "View Interlinear" button in the detail view
4. The interlinear page opens in a new tab

### What You'll See
- **Header**: VerseMapper ID and navigation
- **Verse Information**: Source and target verses side by side
- **Interlinear Display**: 
  - Phrases broken down with original text
  - Words with Strong's numbers, glosses, and morphology
  - Mapping information showing coordinate relationships
- **Statistics**: Total phrases, words, mapped words, and coverage percentage

### Data Structure Expected
The interlinear view expects `json_mapping` to contain:
```json
{
  "phrases": [
    {
      "text": "phrase text",
      "words": [
        {
          "text": "word text",
          "strong_id": "H1234",
          "gloss": "translation",
          "morphology": {
            "gender": "m",
            "number": "sg",
            "person": "p3"
          }
        }
      ],
      "mapping": {
        "H1234": {"start": 10, "end": 15}
      }
    }
  ]
}
```

## Features

### Visual Design
- **Traditional Interlinear Layout**: RTL (right-to-left) direction for Hebrew text
- **Hebrew Font Support**: SBL BibLit font for proper Hebrew display
- **Multi-line Structure**: 
  - Original Hebrew/Greek text (large, RTL)
  - Transliteration (italic)
  - Strong's numbers (monospace, blue)
  - Glosses/translations (bold)
  - Morphology (small, gray)
- **Responsive Design**: Mobile-friendly with adaptive sizing
- **Clean Typography**: Easy-to-read with proper spacing

### Data Display
- Original Hebrew/Greek text
- Strong's numbers in blue
- Glosses in smaller text
- Morphological information
- Mapping coordinates

### Statistics
- Total phrases count
- Total words count
- Mapped words count
- Mapping coverage percentage

## Technical Details

### Dependencies
- FastAPI for routing
- Jinja2Templates for rendering
- SQLAlchemy for database queries
- AsyncSession for database operations

### Database Queries
- Loads VerseMapper with related verses
- Includes book and chapter information
- Uses selectinload for efficient loading

### Error Handling
- 404 error if VerseMapper not found
- Graceful handling of missing mapping data
- Fallback display for incomplete data

## Demo
A demo HTML file is available at `tools/interlinear_demo.html` showing the expected visual layout and styling.

## Future Enhancements
- Export functionality
- Print-friendly version
- Interactive word highlighting
- Comparison with other translations
- Search and filter capabilities
- Automatic transliteration generation
