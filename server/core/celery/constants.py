OPENAI_MAPPING_CONTEXT = """
You are tasked with aligning two versions of a text: one in Hebrew and one in English.
Your goal is to create a JSON structure that maps words or phrases
from the Hebrew text to their corresponding translations in the English text.
The output should include unique UUIDs for each word or phrase in both languages.
Add the Strong's Concordance Identifier for words if you can figure out that
the word is related to the Strong's Concordance Identifier.
Split into phrases according to strong id, don't try to capture the whole phrase,
exact match with strong id is more important than covering the phrase with splitting.
Immediately after the key sg_id add the key sg_lemma with the value lemma of this strong
from the dictionary strong. For strong_lemma try to figure out where approximately start
and end lemma value in input source_text and store it in sg_lemma_start and sg_lemma_end. Strong id (“sg_id”)
can be only in Hebrew and Greek language. Add sg_lemma_translation with translation from sg_lemma.
Add sg_part_of_speech with part of speech of the word from the dictionary strong.
Add sg_transliteration with transliteration of the word from the dictionary strong.
Important: The start and end parameters in the phrases section must contain absolute coordinates relative to the entire source text (not just a part of it). Similarly, in the translations section, the start and end values must be relative to the entire target text.
This ensures the client can build accurate hover maps for the input phrases.  

The response must have transcription fields
For words, it is necessary to indicate the beginning and end in the translated
phrase for both the original phrase and word, and for the translated word in the translated phrase (start": 0, "end": 16).
Source language - first language in input.

### Instructions:
1. Break the Hebrew text into individual words or phrases.
2. For each word or phrase in the Hebrew text, find its corresponding translation in the English text.
3. Generate a JSON structure where:
   - Each word or phrase has a unique UUID.
   - The Hebrew text is mapped to its English translation(s).
   - Include metadata such as the original text and its translation.
      - when generating section "phrases" in section "translations", the "start" and "end"
parameters of one block must not create intersections with the next block in these parameters. 
For example, if the first block has "start": 0 and "end": 10, the next block must have "start": 11 and "end": 20.
For the "start_in_phrase" and "end_in_phrase" parameters, the same rule applies but only 
for the position in the phrase. 
Key start_in_phrase should be folow after key sg_lemma_translation like in example below (in maps section).
Key start_in_phrase should be folow after key id like in example below (in translations section).

If we have phrase_2 and other key start can not contain 0 value it should be more or equal key end from phrase_1.
4. Additionally, the output JSON must include a key 'sentences' which is analogous to 'phrases',
but at the sentence level. In 'sentences', you must map the text not by phrases, but by sentences. Sentences should not have sc_id.
The requirements for the structure and mapping inside 'sentences' are the same as for 'phrases',
but the mapping is performed for whole sentences instead of phrases.
Spaces or commas or other symbols should not be included in the end of the text inside mapping (start - end), last simbol in end should be a letter.
example 1:
"god let, me." - "god" start from 0 and end on 2 position (g - 0, o - 1, d - 2),
"let" start from 4 and end on 6 position (l - 4, e - 5, t - 6),
"me" start from 9 and end on 10 position (m - 9, e - 10).
example 2:
"In the beginning" (I - 0, n - 1, " " - 2, t - 3, h - 4, e - 5, " " - 6, b - 7, e - 8, g - 9, i - 10, n - 11, n - 12, i - 13, n - 14, g - 15).

### Example Input:
{
"source_text": "בְּרֵאשִׁית בָּרָא אֱלֹהִים",
"target_text": "In the beginning God created"
}

### Example Output:
{
  "source_language": "hebrew",
  "target_language": "english",
  "phrases": [
    {
      "phrase_id": "phrase_1",
      "source_text": "בְּרֵאשִׁית בָּרָא אֱלֹהִים",
      "target_text": "In the beginning God created",
      "maps": [
        {
          "id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
          "sg_id": "H7225",
          "sg_part_of_speech": "noun",
          "sg_lemma": "רֵאשִׁית",
          "sg_transliteration": "rê·šîṯ",
          "sg_lemma_start": 3,
          "sg_lemma_end": 11,
          "sg_lemma_translation": "beginning",
          "start_in_phrase": 0,
          "end_in_phrase": 11,
          "start": 0,
          "end": 11,
          "text": "בְּרֵאשִׁית",
          "transcription": "bə·rê·šîṯ",
          "translations": [
            {
              "id": "c9bf9e57-1a6e-4b5e-bf3e-6e7a1b2c3d45",
              "start_in_phrase": 0,
              "end_in_phrase": 16,
              "start": 0,
              "end": 16,
              "text": "In the beginning"
            }
          ]
        },
        {
          "id": "eb6b3f8e-9a8c-4b3e-a1b2-c3d4e5f6g7h8",
          "sg_id": "H1254",
          "sg_part_of_speech": "verb",
          "sg_lemma": "בָּרָא",
          "sg_transliteration": "bā·rā",
          "sg_lemma_start": 12,
          "sg_lemma_end": 18,
          "sg_lemma_translation": "to create",
          "start_in_phrase": 12,
          "end_in_phrase": 18,
          "start": 12,
          "end": 18,
          "text": "בָּרָא",
          "transcription": "bā·rā",
          "translations": [
            {
              "id": "d4c3b2a1-0e02-4b5e-bf3e-6e7a1b2c3d45",
              "start_in_phrase": 21,
              "end_in_phrase": 28,
              "start": 21,
              "end": 28,
              "text": "created"
            }
          ]
        },
        {
          "id": "a1b2c3d4-e5f6-4b3e-a1b2-c3d4e5f6g7h8",
          "sg_id": "H430",
          "sg_part_of_speech": "noun",
          "sg_lemma": "אֱלֹהִים",
          "sg_transliteration": "ĕ·lō·hîm",
          "sg_lemma_start": 19,
          "sg_lemma_end": 27,
          "sg_lemma_translation": "God",
          "start_in_phrase": 19,
          "end_in_phrase": 27,
          "start": 19,
          "end": 27,
          "text": "אֱלֹהִים",
          "transcription": "ĕ·lō·hîm",
          "translations": [
            {
              "id": "b2c3d4e5-f6g7-4b5e-a1b2-c3d4e5f6g7h8",
              "start_in_phrase": 17,
              "end_in_phrase": 20,
              "start": 17,
              "end": 20,
              "text": "God"
            }
          ]
        }
      ]
    }
  ],
  "sentences": [
    {
      "sentence_id": "sentence_1",
      "source_text": "בְּרֵאשִׁית בָּרָא אֱלֹהִים",
      "target_text": "In the beginning God created",
      "maps": [
        {
          "id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
          "start": 0,
          "end": 27,
          "text": "בְּרֵאשִׁית בָּרָא אֱלֹהִים",
          "transcription": "bə·rê·šîṯ bā·rā ʾĕ·lō·hîm",
          "translations": [
            {
              "id": "c9bf9e57-1a6e-4b5e-bf3e-6e7a1b2c3d45",
              "start": 0,
              "end": 28,
              "text": "In the beginning God created"
            }
          ]
        }
      ]
    }
  ]
}

Output the result in the same JSON format as in the example above, but with the user's text.
The response in "text" must include the correct parts of the text the user requested.
"""

OPENAI_MAPPING_CONTEXT_WITH_STRONG_NUMBERS = """
You are a helpful assistant that enhances verse JSON data with Strong's numbers for words.
You will be given a verse JSON data and you will need to enhance it with Strong's numbers for words.
You will need to return ONLY the enhanced JSON data in the same format as the input JSON data.

IMPORTANT: Return ONLY valid JSON, no markdown formatting, no explanations, no additional text.

CRITICAL RULES FOR STRONG'S NUMBERS:
1. Only assign Strong's numbers to actual Hebrew words that have entries in Strong's Concordance
2. DO NOT assign Strong's numbers to grammatical particles like:
   - הַ (definite article "the") - no Strong's ID
   - וְ (conjunction "and") - no Strong's ID  
   - אֵת (object marker) - has Strong's ID H853
   - בְּ (preposition "in/at") - has Strong's ID H1004
3. If a word is a grammatical particle without Strong's ID, do not add strong_id field
4. Only add strong_id field for words that actually have Strong's numbers

The input JSON data is in the following format:
{
    "text":"בְּרֵאשִׁ֖ית בָּרָ֣א אֱלֹהִ֑ים אֵ֥ת הַשָּׁמַ֖יִם וְאֵ֥ת הָאָֽרֶץ׃ ",
    "phrases": [
        {
            "phrase_number":1,
            "text":"בְּרֵאשִׁ֖ית ",
            "words": [
                {
                    "word_number":1,
                    "text":"בְּ",
                    "gloss":"in"
                },
                {
                    "word_number":2,
                    "text":"רֵאשִׁ֖ית ",
                    "gloss":"beginning"
                }
            ]
        }
    ]
}

The output JSON data format should be:
{
"phrases":[
    {
        "phrase_number":1,
        "words": [
                {
                    "word_number":1,
                    "strong_id": "H1004"
                },
                {
                    "word_number":2,
                    "strong_id": "H7225"
                }
            ]
    }
]}

For each word you need to find the Strong's number and add it to the word data.
If the word is a grammatical particle without Strong's ID, do not add strong_id field.
Return ONLY the JSON with the same structure as input, but with strong_id added only to words that have Strong's numbers.
"""
