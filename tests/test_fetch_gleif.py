"""Offline tests for fetch_gleif.py: GLEIF is simulated, no network needed."""
import io
import json
import os
import sys
from urllib.error import HTTPError, URLError

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import fetch_gleif  # noqa: E402

PARENT = {"meta": {"goldenCopy": {"publishDate": "2026-12-13T08:00:00Z"}},
          "data": {"id": "549300NUB6D2R1ITYR45"}}


def children_page(ids, page, last_page, total):
    return {"meta": {"goldenCopy": {"publishDate": "2026-12-13T08:00:00Z"},
                     "pagination": {"currentPage": page, "lastPage": last_page, "total": total}},
            "data": [{"id": i} for i in ids]}


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def fake_gleif(script):
    """script: list of payloads (dict) or exceptions, returned in call order."""
    calls = iter(script)

    def urlopen(request, timeout=None):
        item = next(calls)
        if isinstance(item, Exception):
            raise item
        return FakeResponse(json.dumps(item).encode())
    return urlopen


def http_error(code):
    return HTTPError("https://api.gleif.org", code, f"HTTP {code}", {}, None)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setattr(fetch_gleif, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(fetch_gleif, "DATA_FILE", str(tmp_path / "hasbro_gleif.json"))
    monkeypatch.setattr(fetch_gleif, "LOG_FILE", str(tmp_path / "run_log.json"))
    monkeypatch.setattr(fetch_gleif.time, "sleep", lambda s: None)
    return tmp_path


def read(path):
    return json.loads(path.read_text())


def test_success_writes_data_and_log(repo, monkeypatch):
    monkeypatch.setattr(fetch_gleif.urllib.request, "urlopen", fake_gleif([
        PARENT, children_page(["A", "B"], 1, 1, 2)]))
    assert fetch_gleif.main() == 0
    log = read(repo / "run_log.json")
    assert log["status"] == "success"
    assert log["api_calls"] == 2 and log["retries"] == 0
    assert log["records_fetched"] == 3
    assert len(read(repo / "hasbro_gleif.json")["children"]) == 2


def test_follows_every_page(repo, monkeypatch):
    monkeypatch.setattr(fetch_gleif.urllib.request, "urlopen", fake_gleif([
        PARENT, children_page(["A"], 1, 2, 2), children_page(["B"], 2, 2, 2)]))
    assert fetch_gleif.main() == 0
    assert [c["id"] for c in read(repo / "hasbro_gleif.json")["children"]] == ["A", "B"]


def test_temporary_error_is_retried(repo, monkeypatch):
    monkeypatch.setattr(fetch_gleif.urllib.request, "urlopen", fake_gleif([
        http_error(503), URLError("connection reset"), PARENT,
        children_page(["A"], 1, 1, 1)]))
    assert fetch_gleif.main() == 0
    log = read(repo / "run_log.json")
    assert log["retries"] == 2 and log["api_calls"] == 4


def test_404_fails_at_once_and_keeps_last_good_data(repo, monkeypatch):
    (repo / "hasbro_gleif.json").write_text('{"children": ["last good copy"]}')
    monkeypatch.setattr(fetch_gleif.urllib.request, "urlopen", fake_gleif([
        http_error(404)]))
    assert fetch_gleif.main() == 1
    log = read(repo / "run_log.json")
    assert log["status"] == "failure" and "404" in log["error"]
    assert log["api_calls"] == 1 and log["retries"] == 0  # no pointless retries
    assert read(repo / "hasbro_gleif.json") == {"children": ["last good copy"]}


def test_failure_on_second_call_keeps_last_good_data(repo, monkeypatch):
    (repo / "hasbro_gleif.json").write_text('{"children": ["last good copy"]}')
    monkeypatch.setattr(fetch_gleif.urllib.request, "urlopen", fake_gleif([
        PARENT, http_error(503), http_error(503), http_error(503)]))
    assert fetch_gleif.main() == 1
    log = read(repo / "run_log.json")
    assert log["status"] == "failure" and "gave up after 3 tries" in log["error"]
    assert read(repo / "hasbro_gleif.json") == {"children": ["last good copy"]}


def test_count_mismatch_is_a_failure(repo, monkeypatch):
    monkeypatch.setattr(fetch_gleif.urllib.request, "urlopen", fake_gleif([
        PARENT, children_page(["A"], 1, 1, 26)]))
    assert fetch_gleif.main() == 1
    assert "expected 26" in read(repo / "run_log.json")["error"]
