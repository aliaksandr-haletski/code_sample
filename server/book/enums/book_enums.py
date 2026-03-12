from enum import auto

from server.core.enums.base_enum import BaseEnum


class TestamentEnum(BaseEnum):
    old = auto()
    new = auto()

book_codes = {
    "Genesis": "Gen",
    "Exodus": "Exo",
    "Leviticus": "Lev",
    "Numbers": "Num",
    "Deuteronomy": "Deu",
    "Joshua": "Jos",
    "Judges": "Jdg",
    "Ruth": "Rut",
    "1 Samuel": "1Sa",
    "2 Samuel": "2Sa",
    "1 Kings": "1Ki",
    "2 Kings": "2Ki",
    "1 Chronicles": "1Ch",
    "2 Chronicles": "2Ch",
    "Ezra": "Ezr",
    "Nehemiah": "Neh",
    "Esther": "Est",
    "Job": "Job",
    "Psalms": "Psa",
    "Proverbs": "Pro",
    "Ecclesiastes": "Ecc",
    "Song of Songs": "Son",
    "Isaiah": "Isa",
    "Jeremiah": "Jer",
    "Lamentations": "Lam",
    "Ezekiel": "Eze",
    "Daniel": "Dan",
    "Hosea": "Hos",
    "Joel": "Joe",
    "Amos": "Amo",
    "Obadiah": "Oba",
    "Jonah": "Jon",
    "Micah": "Mic",
    "Nahum": "Nah",
    "Habakkuk": "Hab",
    "Zephaniah": "Zep",
    "Haggai": "Hag",
    "Zechariah": "Zec",
    "Malachi": "Mal",
    "Matthew": "Mat",
    "Mark": "Mar",
    "Luke": "Luk",
    "John": "Joh",
    "Acts": "Act",
    "Romans": "Rom",
    "1 Corinthians": "1Co",
    "2 Corinthians": "2Co",
    "Galatians": "Gal",
    "Ephesians": "Eph",
    "Philippians": "Phi",
    "Colossians": "Col",
    "1 Thessalonians": "1Th",
    "2 Thessalonians": "2Th",
    "1 Timothy": "1Ti",
    "2 Timothy": "2Ti",
    "Titus": "Tit",
    "Philemon": "Phm",
    "Hebrews": "Heb",
    "James": "Jam",
    "1 Peter": "1Pe",
    "2 Peter": "2Pe",
    "1 John": "1Jo",
    "2 John": "2Jo",
    "3 John": "3Jo",
    "Jude": "Jud",
    "Revelation": "Rev"
}


class CodeEnum(BaseEnum):
    """Enum for book codes (e.g. gen, exo, 1sa, etc). Value is the code as in book_codes, lowercase."""
    Gen = "gen"  # Genesis
    Exo = "exo"  # Exodus
    Lev = "lev"  # Leviticus
    Num = "num"  # Numbers
    Deu = "deu"  # Deuteronomy
    Jos = "jos"  # Joshua
    Jdg = "jdg"  # Judges
    Rut = "rut"  # Ruth
    Sa1 = "1sa"  # 1 Samuel
    Sa2 = "2sa"  # 2 Samuel
    Ki1 = "1ki"  # 1 Kings
    Ki2 = "2ki"  # 2 Kings
    Ch1 = "1ch"  # 1 Chronicles
    Ch2 = "2ch"  # 2 Chronicles
    Ezr = "ezr"  # Ezra
    Neh = "neh"  # Nehemiah
    Est = "est"  # Esther
    Job = "job"  # Job
    Psa = "psa"  # Psalms
    Pro = "pro"  # Proverbs
    Ecc = "ecc"  # Ecclesiastes
    Son = "son"  # Song of Songs
    Sng = "sng"  # Song of Songs (alternative code)
    Isa = "isa"  # Isaiah
    Jer = "jer"  # Jeremiah
    Lam = "lam"  # Lamentations
    Eze = "eze"  # Ezekiel
    Ezk = "ezk"  # Ezekiel (alternative code)
    Dan = "dan"  # Daniel
    Hos = "hos"  # Hosea
    Joe = "joe"  # Joel
    Jol = "jol"  # Joel (alternative code)
    Amo = "amo"  # Amos
    Oba = "oba"  # Obadiah
    Jon = "jon"  # Jonah
    Mic = "mic"  # Micah
    Nah = "nah"  # Nahum
    Nam = "nam"  # Nahum (alternative code)
    Hab = "hab"  # Habakkuk
    Zep = "zep"  # Zephaniah
    Hag = "hag"  # Haggai
    Zec = "zec"  # Zechariah
    Mal = "mal"  # Malachi
    Mat = "mat"  # Matthew
    Mar = "mar"  # Mark
    Mrk = "mrk"  # Mark (alternative code)
    Luk = "luk"  # Luke
    Joh = "joh"  # John
    Jhn = "jhn"  # John (alternative code)
    Act = "act"  # Acts
    Rom = "rom"  # Romans
    Co1 = "1co"  # 1 Corinthians
    Co2 = "2co"  # 2 Corinthians
    Gal = "gal"  # Galatians
    Eph = "eph"  # Ephesians
    Phi = "phi"  # Philippians
    Php = "php"  # Philippians (alternative code)
    Col = "col"  # Colossians
    Th1 = "1th"  # 1 Thessalonians
    Th2 = "2th"  # 2 Thessalonians
    Ti1 = "1ti"  # 1 Timothy
    Ti2 = "2ti"  # 2 Timothy
    Tit = "tit"  # Titus
    Phm = "phm"  # Philemon
    Heb = "heb"  # Hebrews
    Jam = "jam"  # James
    Pe1 = "1pe"  # 1 Peter
    Pe2 = "2pe"  # 2 Peter
    Jo1 = "1jn"  # 1 John
    Jo2 = "2jn"  # 2 John
    Jo3 = "3jn"  # 3 John
    Jud = "jud"  # Jude
    Rev = "rev"  # Revelation


class QuestionStatusEnum(BaseEnum):
    """Enum for question statuses"""
    in_discussion = auto()
    done = auto()


class HomeworkStatusEnum(BaseEnum):
    """Enum for homework statuses"""
    assigned = auto()
    in_progress = auto()
    submitted = auto()
    reviewed = auto()
    completed = auto()
