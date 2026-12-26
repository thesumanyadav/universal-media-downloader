import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import QUALITY_FORMATS, clean_name, is_torrent, valid_url


def test_valid_url():
    assert valid_url("https://www.youtube.com/watch?v=abc")
    assert valid_url("magnet:?xt=urn:btih:0123456789abcdef0123456789abcdef01234567")
    assert not valid_url("not a link")
    assert not valid_url("ftp://example.com/file")


def test_is_torrent():
    assert is_torrent("magnet:?xt=urn:btih:abc")
    assert is_torrent("https://example.com/ubuntu.torrent")
    assert not is_torrent("https://www.instagram.com/reel/abc/")


def test_all_resolutions_present():
    for quality in ("best", "2160", "1440", "1080", "720", "480", "360", "240", "144"):
        assert quality in QUALITY_FORMATS


def test_clean_name():
    assert clean_name("My Video: Part 1!") == "My-Video-Part-1"
    assert clean_name("") == "media"
