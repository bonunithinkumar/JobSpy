import os
import pytest
from src.services.extraction import extract_text_from_file

def test_extract_text_txt(tmp_path):
    txt_file = tmp_path / "resume.txt"
    txt_file.write_text("Hello, this is a test resume.")
    
    text = extract_text_from_file(str(txt_file))
    assert "Hello, this is a test resume." in text

def test_extract_text_unsupported():
    with pytest.raises(ValueError, match="Unsupported file format"):
        extract_text_from_file("resume.docx")
