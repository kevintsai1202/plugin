
import pytest
from models import SubtitleSegment, PluginConfig

def test_subtitle_segment():
    seg = SubtitleSegment(start_time=1000, end_time=2500, text="Hello")
    assert seg.duration == 1500
    assert seg.text == "Hello"

def test_plugin_config_validation():
    config = PluginConfig(groq_api_key="")
    errors = config.validate()
    assert len(errors) > 0
    assert "Groq API Key" in errors[0]

    config.groq_api_key = "test_key"
    assert config.is_valid()
