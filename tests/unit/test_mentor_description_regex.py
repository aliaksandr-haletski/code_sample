"""
Test the regular expression used for mentor request description validation
"""
import re
import pytest


class TestMentorDescriptionRegex:
    """Test the regular expression pattern for mentor request description validation"""

    def setup_method(self):
        """Setup the regex pattern used in validation"""
        # More strict pattern that only allows ASCII English letters, numbers, and specific punctuation
        self.pattern = r"^[A-Za-z0-9\s.,!?;:'\"()\-_@#$%&*+=<>/\\[\]{}|~`]*$"
        self.regex = re.compile(self.pattern, re.ASCII)

    def test_english_letters_only(self):
        """Test regex matches English letters only"""
        valid_strings = [
            "Hello",
            "World",
            "Test",
            "Description",
            "Mentor",
            "Request",
            "Spiritual",
            "Growth",
            "Bible",
            "Study"
        ]
        
        for string in valid_strings:
            assert self.regex.match(string), f"Should match: {string}"

    def test_english_letters_with_spaces(self):
        """Test regex matches English letters with spaces"""
        valid_strings = [
            "Hello World",
            "Test Description",
            "Mentor Request",
            "Spiritual Growth",
            "Study",
            "I need help",
            "Looking for guidance",
            "Need mentorship",
            "Help with understanding",
            "Seeking spiritual direction"
        ]
        
        for string in valid_strings:
            assert self.regex.match(string), f"Should match: {string}"

    def test_numbers_only(self):
        """Test regex matches numbers only"""
        valid_strings = [
            "123",
            "456789",
            "0",
            "999",
            "2024",
            "30",
            "6",
            "1",
            "100",
            "50"
        ]
        
        for string in valid_strings:
            assert self.regex.match(string), f"Should match: {string}"

    def test_letters_and_numbers(self):
        """Test regex matches letters and numbers together"""
        valid_strings = [
            "Hello123",
            "Test456",
            "Mentor2024",
            "Spiritual30",
            "Bible6",
            "Study1",
            "Help100",
            "Guidance50",
            "Growth2024",
            "Request123"
        ]
        
        for string in valid_strings:
            assert self.regex.match(string), f"Should match: {string}"

    def test_allowed_punctuation_marks(self):
        """Test regex matches all allowed punctuation marks"""
        punctuation_marks = [
            ".", ",", "!", "?", ";", ":", "'", "\"", "(", ")", "-", "_",
            "@", "#", "$", "%", "&", "*", "+", "=", "<", ">", "/", "\\",
            "[", "]", "{", "}", "|", "~", "`"
        ]
        
        for mark in punctuation_marks:
            assert self.regex.match(mark), f"Should match punctuation: {repr(mark)}"

    def test_combined_valid_content(self):
        """Test regex matches combined valid content"""
        valid_strings = [
            "Hello, World!",
            "Test: Description?",
            "Mentor-Request",
            "Spiritual_Growth",
            "Bible@Study",
            "Help#Me",
            "Guidance$100",
            "Growth%2024",
            "Request&Response",
            "Study*2",
            "Help+Me",
            "Guidance=Wisdom",
            "Growth<2024",
            "Request>Response",
            "Study/Guide",
            "Help\\Me",
            "Guidance[1]",
            "Growth{2}",
            "Request|Response",
            "Study~Guide",
            "Help`Me"
        ]
        
        for string in valid_strings:
            assert self.regex.match(string), f"Should match: {string}"

    def test_empty_string(self):
        """Test regex matches empty string"""
        assert self.regex.match(""), "Should match empty string"

    def test_whitespace_only(self):
        """Test regex matches whitespace only"""
        valid_strings = [
            " ",
            "  ",
            "   ",
            "\t",
            "\n",
            "\r",
            " \t\n\r "
        ]
        
        for string in valid_strings:
            assert self.regex.match(string), f"Should match whitespace: {repr(string)}"

    def test_rejects_non_english_letters(self):
        """Test regex rejects non-English letters"""
        invalid_strings = [
            "Привет",           # Russian
            "שלום",             # Hebrew
            "你好",              # Chinese
            "こんにちは",        # Japanese
            "مرحبا",            # Arabic
            "नमस्ते",           # Hindi
            "안녕하세요",       # Korean
            "สวัสดี",           # Thai
            "Γεια σας",        # Greek
            "Café",             # French (with accent)
            "Müller",           # German (with umlaut)
            "José",             # Portuguese (with accent)
            "François",         # French (with accent)
            "García",           # Spanish (with accent)
            "O'Connor",         # Irish (with apostrophe - this should be valid)
            "Mary-Jane",        # English (with hyphen - this should be valid)
            "Jean Luc"          # English (with space - this should be valid)
        ]
        
        for string in invalid_strings:
            # Note: Some of these should actually be valid (O'Connor, Mary-Jane, Jean Luc)
            # Let's test them separately
            if string in ["O'Connor", "Mary-Jane", "Jean Luc"]:
                assert self.regex.match(string), f"Should match: {string}"
            else:
                assert not self.regex.match(string), f"Should reject: {string}"

    def test_rejects_unicode_symbols(self):
        """Test regex rejects Unicode symbols and emojis"""
        invalid_strings = [
            "Hello★",           # Star symbol
            "World→",           # Arrow symbol
            "Test♥",            # Heart symbol
            "Description✨",     # Sparkles emoji
            "Mentor🎯",         # Target emoji
            "Request🌟",        # Star emoji
            "Spiritual💪",      # Muscle emoji
            "Growth🚀",         # Rocket emoji
            "Bible📖",          # Book emoji
            "Study🌱"           # Seedling emoji
        ]
        
        for string in invalid_strings:
            assert not self.regex.match(string), f"Should reject: {string}"

    def test_rejects_special_unicode_characters(self):
        """Test regex rejects special Unicode characters"""
        invalid_strings = [
            "Hello\u00A0",       # Non-breaking space
            "World\u2000",      # En quad
            "Test\u2001",       # Em quad
            "Description\u2002", # En space
            "Mentor\u2003",     # Em space
            "Request\u2004",    # Three-per-em space
            "Spiritual\u2005",   # Four-per-em space
            "Growth\u2006",     # Six-per-em space
            "Bible\u2007",      # Figure space
            "Study\u2008"       # Punctuation space
        ]
        
        for string in invalid_strings:
            assert not self.regex.match(string), f"Should reject: {string}"

    def test_rejects_control_characters(self):
        """Test regex rejects control characters"""
        invalid_strings = [
            "Hello\x00",        # Null character
            "World\x01",        # Start of heading
            "Test\x02",         # Start of text
            "Description\x03",   # End of text
            "Mentor\x04",       # End of transmission
            "Request\x05",      # Enquiry
            "Spiritual\x06",    # Acknowledge
            "Growth\x07",       # Bell
            "Bible\x08",        # Backspace
            "Study\x09"         # Tab (this should be valid)
        ]
        
        for string in invalid_strings:
            if string == "Study\x09":  # Tab character
                assert self.regex.match(string), f"Should match: {repr(string)}"
            else:
                assert not self.regex.match(string), f"Should reject: {repr(string)}"

    def test_complex_valid_strings(self):
        """Test regex matches complex valid strings"""
        valid_strings = [
            "I need help with my spiritual growth!",
            "Looking for guidance in Bible study?",
            "Need mentorship for prayer life...",
            "Help with understanding God's word.",
            "Seeking spiritual direction and wisdom;",
            "I want to grow closer to God:",
            "Need support in my faith journey,",
            "Looking for a mentor to guide me -",
            "Help with understanding the Bible (and more)",
            "Seeking spiritual growth and development [urgent]",
            "Need help with: prayer, Bible study, and worship",
            "Looking for a mentor who can help me grow in faith",
            "I'm seeking guidance in my spiritual journey",
            "Need support with: 1) Prayer, 2) Bible study, 3) Worship",
            "Looking for a mentor - preferably someone experienced",
            "I need help with my spiritual growth for 3 months",
            "Looking for guidance in Bible study 2 times per week",
            "Need mentorship for prayer life - 1 hour daily",
            "Help with understanding God's word in 2024",
            "Seeking spiritual direction for the next 6 months"
        ]
        
        for string in valid_strings:
            assert self.regex.match(string), f"Should match: {string}"

    def test_regex_performance(self):
        """Test regex performance with long strings"""
        # Test with very long valid string
        long_valid_string = "I need help with my spiritual growth " * 1000
        assert self.regex.match(long_valid_string), "Should match long valid string"
        
        # Test with very long invalid string
        long_invalid_string = "I need help with my spiritual growth (русский текст) " * 1000
        assert not self.regex.match(long_invalid_string), "Should reject long invalid string"

    def test_edge_cases(self):
        """Test regex edge cases"""
        edge_cases = [
            "",                 # Empty string
            " ",                # Single space
            "a",                # Single character
            "A",                # Single uppercase
            "1",                # Single digit
            ".",                # Single punctuation
            "a1",               # Letter and digit
            "1a",               # Digit and letter
            "a.",               # Letter and punctuation
            ".a",               # Punctuation and letter
            "a b",              # Letter, space, letter
            "a.b",              # Letter, punctuation, letter
            "a1b",              # Letter, digit, letter
            "a 1 b",            # Letter, space, digit, space, letter
            "a.1.b",            # Letter, punctuation, digit, punctuation, letter
        ]
        
        for case in edge_cases:
            assert self.regex.match(case), f"Should match edge case: {repr(case)}"

    def test_regex_compilation(self):
        """Test that regex compiles correctly"""
        # Test that the pattern compiles without errors
        compiled_regex = re.compile(self.pattern)
        assert compiled_regex is not None, "Regex should compile successfully"
        
        # Test that the compiled regex works
        assert compiled_regex.match("Hello World"), "Compiled regex should work"
        assert not compiled_regex.match("Привет Мир"), "Compiled regex should reject non-English"

