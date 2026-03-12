import pytest
from server.admin.admin_models.chapter_progress_admin import ChapterProgressAdmin
from server.book.models.book import ChapterProgress


class TestChapterProgressAdmin:
    """Test ChapterProgressAdmin configuration"""
    
    def test_admin_model_import(self):
        """Test that ChapterProgressAdmin can be imported"""
        assert ChapterProgressAdmin is not None
        assert ChapterProgressAdmin.model == ChapterProgress
    
    def test_admin_configuration(self):
        """Test admin configuration"""
        assert ChapterProgressAdmin.name == "Chapter Progress"
        assert ChapterProgressAdmin.name_plural == "Chapter Progress"
        assert ChapterProgressAdmin.icon == "fa-solid fa-book-open"
        
        # Test permissions (these are methods, not attributes)
        assert callable(ChapterProgressAdmin.can_create)
        assert callable(ChapterProgressAdmin.can_edit)
        assert callable(ChapterProgressAdmin.can_delete)
    
    def test_column_configuration(self):
        """Test column configuration"""
        # Test column list
        expected_columns = [
            ChapterProgress.id,
            "user",
            "book", 
            "chapter",
            ChapterProgress.is_read,
            ChapterProgress.read_at,
            ChapterProgress.created_at,
            ChapterProgress.updated_on,
        ]
        assert ChapterProgressAdmin.column_list == expected_columns
        
        # Test searchable columns
        assert "user.email" in ChapterProgressAdmin.column_searchable_list
        assert "book.name" in ChapterProgressAdmin.column_searchable_list
        assert "chapter.name" in ChapterProgressAdmin.column_searchable_list
        assert ChapterProgress.is_read in ChapterProgressAdmin.column_searchable_list
    
    def test_filters_configuration(self):
        """Test filters configuration"""
        assert len(ChapterProgressAdmin.column_filters) > 0
        # Check that BooleanFilter for is_read is present
        filter_types = [type(f).__name__ for f in ChapterProgressAdmin.column_filters]
        assert "BooleanFilter" in filter_types
    
    def test_pagination_configuration(self):
        """Test pagination configuration"""
        assert ChapterProgressAdmin.page_size == 50
        assert 25 in ChapterProgressAdmin.page_size_options
        assert 50 in ChapterProgressAdmin.page_size_options
        assert 100 in ChapterProgressAdmin.page_size_options
        assert 200 in ChapterProgressAdmin.page_size_options
    
    def test_export_configuration(self):
        """Test export configuration"""
        assert ChapterProgressAdmin.can_export is True
        assert ChapterProgressAdmin.export_max_rows == 1000
    
    def test_form_configuration(self):
        """Test form configuration"""
        form_columns = ChapterProgressAdmin.form_columns
        assert "user" in form_columns
        assert "book" in form_columns
        assert "chapter" in form_columns
        assert ChapterProgress.is_read in form_columns
        assert ChapterProgress.read_at in form_columns
    
    def test_column_labels(self):
        """Test column labels"""
        labels = ChapterProgressAdmin.column_labels
        assert labels[ChapterProgress.id] == "ID"
        assert labels["user"] == "User"
        assert labels["book"] == "Book"
        assert labels["chapter"] == "Chapter"
        assert labels[ChapterProgress.is_read] == "Is Read"
        assert labels[ChapterProgress.read_at] == "Read At"
        assert labels[ChapterProgress.created_at] == "Created At"
        assert labels[ChapterProgress.updated_on] == "Updated On"
