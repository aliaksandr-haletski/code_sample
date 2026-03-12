# JSON Data Structures Comparison

## Side-by-Side Comparison

| Field | BHSA Script | KJV Script | Description |
|-------|-------------|------------|-------------|
| **Language** | Hebrew | English | Source language of the text |
| **Text Content** | `בְּרֵאשִׁ֖ית בָּרָ֣א אֱלֹהִ֑ים...` | `In the beginning God created...` | Full verse text |
| **Analysis Type** | Morphological | Lexical | Type of linguistic analysis |
| **Word Data** | Detailed morphology | Strong's codes | Information attached to words |

## Word-Level Comparison

### BHSA Word Object
```json
{
  "word_number": 1,
  "text": "בְּרֵאשִׁ֖ית",
  "lex": "R>CJT/",
  "gloss": "beginning",
  "pos": "subs",
  "morphology": {
    "gender": "f",
    "number": "sg",
    "state": "a"
  },
  "phonetic": "bərēšîṯ"
}
```

### KJV Word Object
```json
{
  "word_number": 3,
  "text": "beginning",
  "strong_id": "H7225"
}
```

## Phrase Structure Comparison

### BHSA Phrase (Linguistic Boundaries)
- **Phrase 1**: `בְּרֵאשִׁ֖ית בָּרָ֣א אֱלֹהִ֑ים` (3 words)
- **Phrase 2**: `אֵ֥ת הַשָּׁמַ֖יִם וְאֵ֥ת הָאָֽרֶץ׃` (4 words)

### KJV Phrase (Punctuation-Based)
- **Phrase 1**: `In the beginning God created the heaven and the earth.` (10 words)

## Data Completeness

| Feature | BHSA | KJV |
|---------|------|-----|
| **Morphological Analysis** | ✅ Full | ❌ None |
| **Lexical Information** | ✅ Lemma/Root | ❌ None |
| **Part of Speech** | ✅ Detailed | ❌ None |
| **Phonetic Transcription** | ✅ Available | ❌ None |
| **Strong's Codes** | ❌ None | ✅ Available |
| **Cross-Reference** | ❌ None | ✅ Hebrew/Greek |
| **Precise Boundaries** | ✅ BHSA-based | ⚠️ Approximate |

## Use Case Scenarios

### When to Use BHSA Data
- **Academic Research**: Detailed Hebrew linguistic analysis
- **Textual Criticism**: Precise phrase and word boundaries
- **Morphological Studies**: Gender, number, person, tense analysis
- **Interlinear Display**: Hebrew with detailed annotations

### When to Use KJV Data
- **Study**: Strong's dictionary integration
- **Cross-Reference**: English to Hebrew/Greek mapping
- **Translation Work**: Word correspondence analysis
- **Popular Study**: Accessible English text with codes

## Integration Examples

### Interlinear Display (BHSA)
```
בְּרֵאשִׁ֖ית    בָּרָ֣א      אֱלֹהִ֑ים
beginning    create      god(s)
f.sg.a       m.sg.p3     m.pl.a
qal.perf     subs        subs
```

### Interlinear Display (KJV)
```
In    the    beginning    God    created
      H7225  H430         H1254
```

## Database Queries

### Find verses with specific morphological features (BHSA)
```sql
SELECT * FROM verse 
WHERE json_data->'phrases' @> '[{"words": [{"morphology": {"gender": "f"}}]}]';
```

### Find verses with specific Strong's codes (KJV)
```sql
SELECT * FROM verse 
WHERE json_data->'phrases' @> '[{"words": [{"strong_id": "H430"}]}]';
```

### Count words with Strong's codes
```sql
SELECT 
  COUNT(*) as total_words,
  COUNT(CASE WHEN json_data->'phrases'->0->'words'->0->>'strong_id' IS NOT NULL THEN 1 END) as words_with_strongs
FROM verse;
```

## Performance Considerations

| Aspect | BHSA | KJV |
|--------|------|-----|
| **JSON Size** | Larger (more fields) | Smaller (fewer fields) |
| **Query Performance** | Slower (complex queries) | Faster (simple queries) |
| **Storage** | More disk space | Less disk space |
| **Indexing** | Complex (multiple fields) | Simple (strong_id only) |

## Migration Between Formats

### BHSA to KJV-like
```python
def convert_bhsa_to_kjv_format(bhsa_data):
    kjv_data = {
        "chapter": bhsa_data["chapter"],
        "verse": bhsa_data["verse"],
        "text": bhsa_data["text"],
        "length": bhsa_data["length"],
        "phrases": []
    }
    
    for phrase in bhsa_data["phrases"]:
        kjv_phrase = {
            "phrase_number": phrase["phrase_number"],
            "text": phrase["text"],
            "start_position": phrase["start_position"],
            "end_position": phrase["end_position"],
            "words": []
        }
        
        for word in phrase["words"]:
            kjv_word = {
                "word_number": word["word_number"],
                "text": word["text"]
            }
            # Add strong_id if available from lex field
            if "lex" in word:
                kjv_word["strong_id"] = convert_lex_to_strong(word["lex"])
            
            kjv_phrase["words"].append(kjv_word)
        
        kjv_data["phrases"].append(kjv_phrase)
    
    return kjv_data
```

### KJV to BHSA-like
```python
def convert_kjv_to_bhsa_format(kjv_data):
    bhsa_data = {
        "chapter": kjv_data["chapter"],
        "verse": kjv_data["verse"],
        "text": kjv_data["text"],
        "length": kjv_data["length"],
        "phrases": []
    }
    
    for phrase in kjv_data["phrases"]:
        bhsa_phrase = {
            "phrase_number": phrase["phrase_number"],
            "text": phrase["text"],
            "start_position": phrase["start_position"],
            "end_position": phrase["end_position"],
            "words": []
        }
        
        for word in phrase["words"]:
            bhsa_word = {
                "word_number": word["word_number"],
                "text": word["text"]
            }
            # Add strong_id as lex field
            if "strong_id" in word:
                bhsa_word["lex"] = word["strong_id"]
            
            bhsa_phrase["words"].append(bhsa_word)
        
        bhsa_data["phrases"].append(bhsa_phrase)
    
    return bhsa_data
```
