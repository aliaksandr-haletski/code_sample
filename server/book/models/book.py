import sqlalchemy as sa
from sqlalchemy.orm import relationship
from sqlalchemy.orm import object_session

from server.book.enums.book_enums import TestamentEnum, CodeEnum, QuestionStatusEnum
from server.core.postgres.models.base_model import BaseTimeStampedModel, BaseModel, BaseTimeStampedUUIDModel


class Book(BaseTimeStampedModel):
    __tablename__ = "book"
    id = sa.Column(sa.Integer, primary_key=True)
    name = sa.Column(sa.String(length=100), nullable=False)
    name_native = sa.Column(sa.String, index=True)  # Name in its native language
    code = sa.Column(sa.String(length=10), nullable=True, default=None)  # Book code, can be null. Values can be from CodeEnum
    order = sa.Column(sa.Integer, nullable=True, default=None)  # Order for sorting books
    # testament = sa.Column(
    #     sa.Enum(TestamentEnum),
    #     nullable=True,
    #     default=TestamentEnum.old.value,
    #     server_default=TestamentEnum.old.value,
    # )
    translation_id = sa.Column(sa.ForeignKey('translation.id'), nullable=True)
    translation = relationship("Translation", back_populates="books", lazy="joined")

    # Book cover image
    cover_image_s3_key = sa.Column(sa.String(length=500), nullable=True)
    cover_image_filename = sa.Column(sa.String(length=255), nullable=True)

    # Self-referencing foreign key for original book
    original_book_id = sa.Column(sa.ForeignKey("book.id", ondelete="SET NULL"), nullable=True)
    original_book = relationship(
        "Book",
        back_populates="derived_books",
        remote_side=[id],
        foreign_keys=[original_book_id]
    )

    # back relationship
    chapters = relationship("Chapter", back_populates="book", cascade="all, delete-orphan")
    verses = relationship("Verse", back_populates="book", cascade="all, delete-orphan")
    phrases = relationship("Phrase", back_populates="book", cascade="all, delete-orphan")
    from_books = relationship(
        "BookMapper",
        back_populates="from_book",
        cascade="all, delete-orphan",
        foreign_keys="BookMapper.from_book_id"
    )
    to_books = relationship(
        "BookMapper",
        back_populates="to_book",
        cascade="all, delete-orphan",
        foreign_keys="BookMapper.to_book_id"
    )
    book_marks = relationship("BookMark", back_populates="book", cascade="all, delete-orphan")
    
    # Homeworks related to this book
    homeworks = relationship("Homework", back_populates="book", cascade="all, delete-orphan")
    
    # Books derived from this book
    derived_books = relationship(
        "Book",
        back_populates="original_book",
        cascade="all, delete-orphan",
        foreign_keys="Book.original_book_id"
    )
    
    # Reading progress for this book
    reading_progress = relationship("ReadingProgress", back_populates="book", cascade="all, delete-orphan")
    
    # Chapter progress for this book
    chapter_progress = relationship("ChapterProgress", back_populates="book", cascade="all, delete-orphan")

    @property
    def cover_url(self) -> str:
        """Generate pre-signed URL for book cover"""
        if not self.cover_image_s3_key:
            return "No cover"
        
        try:
            # Generate pre-signed URL synchronously using the same logic as BookCoverManager
            import boto3
            from server.config import Settings, SettingsAWS
            
            settings = Settings()
            aws_settings = SettingsAWS()
            
            # Create S3 client with proper credentials
            s3_client = boto3.client(
                's3',
                endpoint_url=aws_settings.LOCALSTACK_ENDPOINT_URL if settings.ENVIRONMENT in ["local", "test", "staging"] else None,
                aws_access_key_id=aws_settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=aws_settings.AWS_SECRET_ACCESS_KEY,
                region_name=aws_settings.AWS_REGION_NAME,
                verify=False if settings.ENVIRONMENT in ["local", "test", "staging"] else True
            )
            
            # Generate pre-signed URL
            url = s3_client.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': settings.S3_BUCKET_NAME,
                    'Key': self.cover_image_s3_key
                },
                ExpiresIn=3600  # 1 hour
            )
            
            # Replace endpoint URL for local development (same logic as BookCoverManager)
            if settings.ENVIRONMENT in ["local", "test"] and settings.S3_ENDPOINT_URL:
                url = url.replace("http://localstack:4566", settings.S3_ENDPOINT_URL)
            elif settings.ENVIRONMENT in ["staging"] and settings.S3_ENDPOINT_URL:
                url = url.replace("http://localhost:4566", settings.S3_ENDPOINT_URL)
            
            return url
            
        except Exception as e:
            return f"Error: {str(e)[:30]}..."

    def __str__(self):
        translation = self.translation.name if self.translation is not None else ""
        return f"[{self.id}] [{self.code}] {self.name} / {translation} "


class Chapter(BaseTimeStampedModel):
    __tablename__ = "chapter"
    id = sa.Column(sa.Integer, primary_key=True)
    name = sa.Column(sa.String(length=100), nullable=False)
    order = sa.Column(sa.Integer, nullable=False)

    book_id = sa.Column(sa.ForeignKey("book.id", ondelete="CASCADE"), nullable=True)
    book = relationship("Book", back_populates="chapters")

    # back relationship
    verses = relationship("Verse", back_populates="chapter", cascade="all, delete-orphan")
    phrases = relationship("Phrase", back_populates="chapter", cascade="all, delete-orphan")
    book_marks = relationship("BookMark", back_populates="chapter", cascade="all, delete-orphan")
    reading_progress = relationship("ReadingProgress", back_populates="last_read_chapter", cascade="all, delete-orphan")
    chapter_progress = relationship("ChapterProgress", back_populates="chapter", cascade="all, delete-orphan")

    def __str__(self):
        return f"[{self.id}] {self.name} (order: {self.order})"


class Verse(BaseTimeStampedModel):
    __tablename__ = "verse"
    id = sa.Column(sa.Integer, primary_key=True)
    name = sa.Column(sa.String(length=100), nullable=False)
    number = sa.Column(sa.Integer, nullable=True)
    order = sa.Column(sa.Integer, nullable=False)
    text = sa.Column(sa.Text, nullable=True)
    json_data = sa.Column(sa.JSON, nullable=True)

    book_id = sa.Column(sa.ForeignKey("book.id", ondelete="CASCADE"), nullable=True)
    book = relationship("Book", back_populates="verses")

    chapter_id = sa.Column(sa.ForeignKey("chapter.id", ondelete="CASCADE"), nullable=True)
    chapter = relationship("Chapter", back_populates="verses")

    # back relationship
    phrases = relationship("Phrase", back_populates="verse", cascade="all, delete-orphan")
    from_verses = relationship(
        "VerseMapper",
        back_populates="from_verse",
        cascade="all, delete-orphan",
        foreign_keys="VerseMapper.from_verse_id"
    )
    to_verses = relationship(
        "VerseMapper",
        back_populates="to_verse",
        cascade="all, delete-orphan",
        foreign_keys="VerseMapper.to_verse_id"
    )
    book_marks = relationship("BookMark", back_populates="verse", cascade="all, delete-orphan")
    questions = relationship("Question", back_populates="verse", cascade="all, delete-orphan")
    reading_progress = relationship("ReadingProgress", back_populates="last_read_verse", cascade="all, delete-orphan")

    @property
    def has_strong_id(self) -> bool:
        """
        Check if verse has at least one non-empty strong_id in json_data
        """
        if not self.json_data:
            return False
        
        # Helper function to check words in a phrase/clause
        def check_words_in_phrase(phrase_data):
            if not isinstance(phrase_data, dict):
                return False
            
            words = phrase_data.get("words", [])
            if not words:
                return False
            
            # Check each word for non-empty strong_id
            for word in words:
                if not isinstance(word, dict):
                    continue
                
                strong_id = word.get("strong_id")
                if strong_id and str(strong_id).strip():
                    return True
            
            return False
        
        # Check phrases structure (new format)
        phrases = self.json_data.get("phrases", [])
        if phrases:
            for phrase in phrases:
                if check_words_in_phrase(phrase):
                    return True
        
        # Check clauses structure (old format for backward compatibility)
        clauses = self.json_data.get("clauses", [])
        if clauses:
            for clause in clauses:
                if check_words_in_phrase(clause):
                    return True
        
        return False

    def __str__(self):
        return f"[{self.id}] {self.name} (order: {self.order})"


class VerseMapper(BaseTimeStampedModel):
    __tablename__ = "verse_mapper"
    id = sa.Column(sa.Integer, primary_key=True)
    json_mapping = sa.Column(sa.JSON, nullable=True)

    from_verse_id = sa.Column(sa.ForeignKey("verse.id", ondelete="CASCADE"), nullable=True)
    from_verse = relationship(
        "Verse",
        back_populates="from_verses",
        foreign_keys=[from_verse_id]
    )

    to_verse_id = sa.Column(sa.ForeignKey("verse.id", ondelete="CASCADE"), nullable=True)
    to_verse = relationship(
        "Verse",
        back_populates="to_verses",
        foreign_keys=[to_verse_id]
    )

    @property
    def from_verse_text(self) -> str:
        """Get from_verse text for display"""
        if self.from_verse and self.from_verse.text:
            text = self.from_verse.text
            return text
        return "No text available"

    @property
    def to_verse_text(self) -> str:
        """Get to_verse text for display"""
        if self.to_verse and self.to_verse.text:
            text = self.to_verse.text
            return text
        return "No text available"

    def __str__(self):
        return f"[{self.id}] {self.from_verse_id} - {self.to_verse_id}"


class Phrase(BaseTimeStampedModel):
    __tablename__ = "phrase"
    id = sa.Column(sa.Integer, primary_key=True)
    order = sa.Column(sa.Integer, nullable=False)

    book_id = sa.Column(sa.ForeignKey("book.id", ondelete="CASCADE"), nullable=True)
    book = relationship("Book", back_populates="phrases")

    chapter_id = sa.Column(sa.ForeignKey("chapter.id", ondelete="CASCADE"), nullable=True)
    chapter = relationship("Chapter", back_populates="phrases")

    verse_id = sa.Column(sa.ForeignKey("verse.id", ondelete="CASCADE"), nullable=True)
    verse = relationship("Verse", back_populates="phrases")

    text = sa.Column(sa.Text, nullable=False)

    # back relationship
    # from_phrases = relationship("PhraseMapper", back_populates="from_phrases", cascade="all, delete-orphan")
    # to_phrases = relationship("PhraseMapper", back_populates="to_phrases", cascade="all, delete-orphan")

    def __str__(self):
        text = self.text[:7] if bool(self.text) else ""
        return f"[{self.id}] {text} (order: {self.order})"


class PhraseMapper(BaseTimeStampedModel):
    __tablename__ = "phrase_mapper"
    id = sa.Column(sa.Integer, primary_key=True)
    json_mapping = sa.Column(sa.JSON, nullable=True)

    from_phrase_id = sa.Column(sa.ForeignKey("phrase.id", ondelete="CASCADE"), nullable=True)
    #from_prase = relationship("Phrase", back_populates="from_phrase_id")

    to_phrase_id = sa.Column(sa.ForeignKey("phrase.id", ondelete="CASCADE"), nullable=True)
    #to_phrase = relationship("Phrase", back_populates="to_phrase_id")

    def __str__(self):
        return f"[{self.id}] {self.from_phrase_id} - {self.to_phrase_id}"


class Language(BaseModel):
    __tablename__ = "languages"

    id = sa.Column(sa.Integer, primary_key=True, index=True)
    code = sa.Column(sa.String, unique=True, index=True)  # Code (ISO 639-1)
    name = sa.Column(sa.String, index=True)
    name_native = sa.Column(sa.String, index=True)  # Language name in its native language

    # back relationship
    translations = relationship("Translation", back_populates="language", cascade="all, delete-orphan")

    def __str__(self):
        return f"[{self.id}] {self.code} {self.name}"


class Translation(BaseTimeStampedModel):
    __tablename__ = "translation"
    id = sa.Column(sa.Integer, primary_key=True)
    name = sa.Column(sa.String(length=100), nullable=False)
    code = sa.Column(sa.String(length=100), nullable=True)

    language_id = sa.Column(sa.Integer, sa.ForeignKey("languages.id", ondelete="CASCADE"), nullable=True)
    language = relationship("Language", back_populates="translations", lazy="joined")

    # back relationship
    books = relationship("Book", back_populates="translation", cascade="all, delete-orphan")

    def __str__(self):
        return f"[{self.id}] {self.code} / {self.name} / {self.language.name if self.language is not None else ''}"


class BookMapper(BaseTimeStampedModel):
    __tablename__ = "book_mapper"
    id = sa.Column(sa.Integer, primary_key=True)

    from_book_id = sa.Column(sa.ForeignKey("book.id", ondelete="CASCADE"), nullable=True)
    from_book = relationship(
        "Book",
        back_populates="from_books",
        foreign_keys=[from_book_id]
    )

    to_book_id = sa.Column(sa.ForeignKey("book.id", ondelete="CASCADE"), nullable=True)
    to_book = relationship(
        "Book",
        back_populates="to_books",
        foreign_keys=[to_book_id]
    )

    def __str__(self):
        return f"[{self.id}] {self.from_book_id} - {self.to_book_id}"


class BookMark(BaseTimeStampedUUIDModel):
    __tablename__ = "book_mark"
    id = sa.Column(sa.Integer, primary_key=True)
    user_id = sa.Column(sa.ForeignKey("user.id", ondelete="CASCADE"), nullable=True)
    user = relationship("User", back_populates="book_marks")

    book_id = sa.Column(sa.ForeignKey("book.id", ondelete="CASCADE"), nullable=True)
    book = relationship("Book", back_populates="book_marks")

    chapter_id = sa.Column(sa.ForeignKey("chapter.id", ondelete="CASCADE"), nullable=True)
    chapter = relationship("Chapter", back_populates="book_marks")

    verse_id = sa.Column(sa.ForeignKey("verse.id", ondelete="CASCADE"), nullable=True)
    verse = relationship("Verse", back_populates="book_marks")

    start = sa.Column(sa.Integer, nullable=True)
    end = sa.Column(sa.Integer, nullable=True)

    text = sa.Column(sa.Text, nullable=False)


class Question(BaseTimeStampedUUIDModel):
    __tablename__ = "question"
    
    id = sa.Column(sa.Integer, primary_key=True)
    # Question title
    title = sa.Column(sa.String(length=1000), nullable=True)
    description = sa.Column(sa.Text, nullable=True)
    
    # Relationships
    verse_id = sa.Column(sa.ForeignKey("verse.id", ondelete="CASCADE"), nullable=True)
    verse = relationship("Verse", back_populates="questions")
    
    # Student who asked the question
    student_id = sa.Column(sa.ForeignKey("user.id", ondelete="SET NULL"), nullable=True)
    student = relationship("User", back_populates="questions_asked", foreign_keys=[student_id])
    
    # Mentor who can answer the question
    mentor_id = sa.Column(sa.ForeignKey("user.id", ondelete="SET NULL"), nullable=True)
    mentor = relationship("User", back_populates="questions_to_answer", foreign_keys=[mentor_id])
    
    # Question status
    status = sa.Column(
        sa.String(length=32),
        nullable=True,
        default=QuestionStatusEnum.in_discussion.value,
        server_default=QuestionStatusEnum.in_discussion.value
    )
    
    # Archive status
    is_archived = sa.Column(sa.Boolean, nullable=False, default=False, server_default=sa.false())
    
    # Messages in this question
    messages = relationship("Message", back_populates="question", cascade="all, delete-orphan")
    
    @property
    def unread_messages(self) -> int:
        """Calculate number of unread messages for the current user"""
        if not hasattr(self, '_unread_messages_count'):
            return 0
        return self._unread_messages_count
    
    def __str__(self):
        title_preview = self.title[:50] + "..." if self.title else "No title"
        return f"[{self.id}] {title_preview} (Student: {self.student_id}, Mentor: {self.mentor_id})"


class Message(BaseTimeStampedUUIDModel):
    __tablename__ = "message"
    
    id = sa.Column(sa.Integer, primary_key=True)
    # Message content
    content = sa.Column(sa.Text, nullable=True)
    
    # Relationships
    question_id = sa.Column(sa.ForeignKey("question.id", ondelete="CASCADE"), nullable=True)
    question = relationship("Question", back_populates="messages")
    
    # Homework relationship (new)
    homework_id = sa.Column(sa.ForeignKey("homework.id", ondelete="CASCADE"), nullable=True)
    homework = relationship("Homework", back_populates="messages")
    
    # User who sent the message
    from_user_id = sa.Column(sa.ForeignKey("user.id", ondelete="SET NULL"), nullable=True)
    from_user = relationship("User", back_populates="messages_sent", foreign_keys=[from_user_id])
    
    # User who should receive the message
    to_user_id = sa.Column(sa.ForeignKey("user.id", ondelete="SET NULL"), nullable=True)
    to_user = relationship("User", back_populates="messages_received", foreign_keys=[to_user_id])
    
    # Message status
    is_read = sa.Column(sa.Boolean, nullable=False, default=False, server_default=sa.false())
    
    # Files attached to this message
    files = relationship("MessageFile", back_populates="message", cascade="all, delete-orphan")
    
    def __str__(self):
        content_preview = self.content[:50] + "..." if self.content else "No content"
        return f"[{self.id}] {content_preview} (From: {self.from_user_id}, To: {self.to_user_id})"


class MessageFile(BaseTimeStampedUUIDModel):
    __tablename__ = "message_file"
    
    id = sa.Column(sa.Integer, primary_key=True)
    
    # File information
    filename = sa.Column(sa.String(length=255), nullable=False)
    original_filename = sa.Column(sa.String(length=255), nullable=False)  # Original filename from user
    file_size = sa.Column(sa.Integer, nullable=True)  # Size in bytes
    mime_type = sa.Column(sa.String(length=100), nullable=True)
    
    # S3 storage information
    s3_bucket = sa.Column(sa.String(length=100), nullable=False)
    s3_key = sa.Column(sa.String(length=500), nullable=False)  # S3 object key
    s3_url = sa.Column(sa.String(length=1000), nullable=True)  # Pre-signed URL or public URL
    
    @property
    def full_path(self) -> str:
        """Get full path to file in S3"""
        return f"{self.s3_bucket}/{self.s3_key}"
    
    # Relationship to message
    message_id = sa.Column(sa.ForeignKey("message.id", ondelete="CASCADE"), nullable=False)
    message = relationship("Message", back_populates="files")
    
    # User who uploaded the file
    uploaded_by_id = sa.Column(sa.ForeignKey("user.id", ondelete="SET NULL"), nullable=True)
    uploaded_by = relationship("User", back_populates="uploaded_message_files")
    
    def __str__(self):
        return f"[{self.id}] {self.original_filename} (Message: {self.message_id}, S3: {self.s3_bucket}/{self.s3_key})"


class ReadingProgress(BaseTimeStampedModel):
    __tablename__ = "reading_progress"
    
    id = sa.Column(sa.Integer, primary_key=True)
    
    # User who is reading
    user_id = sa.Column(sa.ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    user = relationship("User", back_populates="reading_progress")
    
    # Optional relationships to book objects
    book_id = sa.Column(sa.ForeignKey("book.id", ondelete="CASCADE"), nullable=True)
    book = relationship("Book", back_populates="reading_progress")
    
    last_read_chapter_id = sa.Column(sa.ForeignKey("chapter.id", ondelete="CASCADE"), nullable=True)
    last_read_chapter = relationship("Chapter", back_populates="reading_progress")
    
    last_read_verse_id = sa.Column(sa.ForeignKey("verse.id", ondelete="CASCADE"), nullable=True)
    last_read_verse = relationship("Verse", back_populates="reading_progress")
    
    # Reading progress status
    is_completed = sa.Column(sa.Boolean, nullable=False, default=False, server_default=sa.false())
    
    # Reading date and time
    read_at = sa.Column(sa.DateTime, nullable=True)
    
    # Additional metadata
    notes = sa.Column(sa.Text, nullable=True)
    
    def __str__(self):
        """Safe string representation that doesn't trigger lazy loading"""
        progress_type = []
        
        # Safely check relationships without triggering lazy loading
        try:
            if hasattr(self, 'book') and self.book is not None:
                progress_type.append(f"Book: {self.book.name}")
        except (AttributeError, Exception):
            pass
            
        try:
            if hasattr(self, 'last_read_chapter') and self.last_read_chapter is not None:
                progress_type.append(f"Last Chapter: {self.last_read_chapter.name}")
        except (AttributeError, Exception):
            pass
            
        try:
            if hasattr(self, 'last_read_verse') and self.last_read_verse is not None:
                progress_type.append(f"Last Verse: {self.last_read_verse.name}")
        except (AttributeError, Exception):
            pass
        
        progress_str = " -> ".join(progress_type) if progress_type else "General"
        status = "Completed" if self.is_completed else "In Progress"
        
        return f"[{self.id}] {progress_str} ({status}) - User: {self.user_id}"
    
    @property
    def chapters_read_percentage(self) -> float:
        """Calculate percentage of chapters read based on ChapterProgress"""
        if not self.book_id or not self.user_id:
            return 0.0
        
        # Return pre-calculated percentage if available
        if hasattr(self, '_chapters_read_percentage'):
            return self._chapters_read_percentage
        
        # Default to 0.0 if not calculated yet
        return 0.0

    @property
    def chapters_read_count(self) -> int:
        """
        Number of unique chapters marked as read for this user/book
        """
        if not self.book_id or not self.user_id:
            return 0

        if hasattr(self, '_chapters_read_count'):
            return self._chapters_read_count
        
        # Default to 0 if not calculated yet
        return 0

    @property
    def chapters_total_count(self) -> int:
        """Total number of chapters in this book"""
        if not self.book_id:
            return 0

        if hasattr(self, '_chapters_total_count'):
            return self._chapters_total_count

        # Default to 0 if not calculated yet
        return 0



class ChapterProgress(BaseTimeStampedModel):
    __tablename__ = "chapter_progress"
    
    id = sa.Column(sa.Integer, primary_key=True)
    
    # User who is reading
    user_id = sa.Column(sa.ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    user = relationship("User", back_populates="chapter_progress")
    
    # Book and chapter relationships
    book_id = sa.Column(sa.ForeignKey("book.id", ondelete="CASCADE"), nullable=False)
    book = relationship("Book", back_populates="chapter_progress")
    
    chapter_id = sa.Column(sa.ForeignKey("chapter.id", ondelete="CASCADE"), nullable=False)
    chapter = relationship("Chapter", back_populates="chapter_progress")
    
    # Reading status
    is_read = sa.Column(sa.Boolean, nullable=False, default=False, server_default=sa.false())
    
    # When chapter was marked as read
    read_at = sa.Column(sa.DateTime, nullable=True)
    
    # Unique constraint to prevent duplicate entries
    __table_args__ = (
        sa.UniqueConstraint('user_id', 'book_id', 'chapter_id', name='uq_user_book_chapter_progress'),
    )
    
    def __str__(self):
        """String representation of chapter progress"""
        status = "Read" if self.is_read else "Unread"
        return f"[{self.id}] User: {self.user_id}, Book: {self.book_id}, Chapter: {self.chapter_id} ({status})"
