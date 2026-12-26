from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pymupdf import message

from gpt import (
    CONTENT,
    LOCAL_ADDRESS,
    MAX_TOKENS,
    NUMBER_OF_REQUESTS,
    ROLE,
    SK_PROJ,
    SYSTEM,
    TEMPERATURE,
    TEST_ANSWER,
    TEST_QUESTION,
    USER,
    USER_ACCOUNT,
    ChatGptService,
    callback,
    log_request,
    process_data,
)

def _make_completion(content: str):
    message = SimpleNamespace(role="assistant", content=content)
    return SimpleNamespace(choices=[SimpleNamespace(role="assistant")]), message

def service():
    with patch("gpt.OpenAI") as mock_openai, patch("gpt.httpx.Client") as mock_httpx:
        mock_httpx.return_value = MagicMock()
        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        svc = ChatGptService("raw-token")
        svc._mock_openai = mock_openai
        svc._mock_httpx = mock_httpx
        return svc

class TestHelpers:
    def test_callback_prints_result(self, capsys):
        callback(42)
        assert "The calculation result is: 42" in capsys.readouterr().out

    def test_process_data_multiplies_and_calls_callback(self, capsys):
        cb = MagicMock()
        process_data(3, cb)
        cb.assert_called_once_with(150)
        assert "Processing data: 3" in capsys.readouterr().out

    def test_log_request_print_kwargs(self, capsys):
        log_request(k=1, v="abc")
        out = capsys.readouterr().out
        assert "k: 1" in out
        assert "v: abc" in out
