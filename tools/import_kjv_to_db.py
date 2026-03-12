import json
import sys
from sqlalchemy import create_engine, Column, Integer, String, Text, ForeignKey
from sqlalchemy.orm import sessionmaker, declarative_base

# Path to your JSON file
JSON_PATH = '/tmp/en_kjv.json'
# Set your database URL here or use env/argparse if needed
DATABASE_URL = 'postgresql://user:password@localhost:5432/dbname'

# Minimal models for import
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

# SQLAlchemy engine/session
engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)

def import_kjv(book_id: int, book_abbrev: str):
    with open(JSON_PATH, encoding='utf-8-sig') as f:
        data = json.load(f)

    # Find the book by abbrev
    book_item = next((item for item in data if item.get('abbrev') == book_abbrev), None)
    if not book_item:
        print(f'Book with abbrev "{book_abbrev}" not found in JSON')
        return

    print(f"Book: {book_item.get('name')} (abbrev: {book_abbrev}), Chapters: {len(book_item['chapters'])}")

    session = Session()
    try:
        for ch_num, chapter in enumerate(book_item['chapters'], start=1):
            print(f"  Chapter: {ch_num}, Verses: {len(chapter)}")
            chapter_obj = Chapter(
                name=str(ch_num),
                order=ch_num,
                book_id=book_id
            )
            session.add(chapter_obj)
            session.flush()  # get chapter_obj.id

            for v_num, verse_text in enumerate(chapter, start=1):
                print(f"    {v_num}: {verse_text[:50]}")
                verse_obj = Verse(
                    name=str(v_num),
                    number=v_num,
                    order=v_num,
                    text=verse_text,
                    book_id=book_id,
                    chapter_id=chapter_obj.id
                )
                session.add(verse_obj)
        session.commit()
        print('Import finished!')
    except Exception as e:
        session.rollback()
        print(f'Error: {e}')
    finally:
        session.close()

if __name__ == '__main__':
    if len(sys.argv) != 3:
        print('Usage: python import_kjv_to_db.py <book_id> <book_abbrev>')
        sys.exit(1)
    book_id = int(sys.argv[1])
    book_abbrev = sys.argv[2]
    import_kjv(book_id, book_abbrev)


"""
JSON requirements for import:

- The file must be a JSON array of book objects.
- Each book object must have:
    - 'abbrev': string, unique abbreviation for the book (used for selection)
    - 'name': string, full name of the book (for info)
    - 'chapters': list of chapters
- Each 'chapters' item is a list of verses (strings):
    - chapters: [ [verse1, verse2, ...], [verse1, verse2, ...], ... ]
- Example structure:
[
  {
    "abbrev": "gen",
    "name": "Genesis",
    "chapters": [
      ["In the beginning God created the heaven and the earth.", ...],
      ["Thus the heavens and the earth were finished, ...", ...],
      ...
    ]
  },
  ...
]
- The script selects the book by 'abbrev' and imports all its chapters and verses.
- Each chapter is a list of verse strings (no verse numbers in JSON, order is preserved by list position).
"""
