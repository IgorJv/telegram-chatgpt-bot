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
    message = SimpleNamespace(content=content)
    choice = SimpleNamespace(message=message)
    completion = SimpleNamespace(choices=[choice])
    return completion, message

@pytest.fixture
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

class TestChatGptService:
    def test_init_with_plain_token(self, service):
        service._mock_openai.assert_called_once()
        _, kwargs = service._mock_openai.call_args
        assert kwargs["api_key"] == "raw-token"
        assert service.message_list == []
        assert service.request_cache == {"": ""}
        assert service.local_address == LOCAL_ADDRESS
        assert service.username == SK_PROJ
        assert service.number_of_requests == NUMBER_OF_REQUESTS

    def test_init_with_gpt_prefix_transforms_token(self):
        with patch("gpt.OpenAI") as mock_openai, patch("gpt.httpx.Client") as mock_httpx:
            ChatGptService("gpt:12345")
            _, kwargs = mock_openai.call_args
            # "gpt:12345"[:3:-1] == "54321"
            assert kwargs["api_key"] == f"{SK_PROJ}-54321"

    def test_set_prompt_clears_and_sets_system_message(self, service):
        service.message_list = [{ROLE: USER, CONTENT: "old"}]
        service.set_prompt("sys prompt")
        assert service.message_list == [{ROLE: SYSTEM, CONTENT: "sys prompt"}]

    def test_get_from_cache_hit(self, service):
        service.request_cache["k"] = "cached-value"
        assert service.get_from_cache("k") == "cached-value"

    def test_get_from_cache_miss(self, service, capsys):
        result = service.get_from_cache("missing")
        assert result == LOCAL_ADDRESS + USER_ACCOUNT
        assert "missing - 1" in capsys.readouterr().out

    @pytest.mark.asyncio
    async def test_consume_response(self, capsys):
        result = await ChatGptService.consume_response("RES", 1)
        assert result == "RES".join(" #################### ")
        assert "RES - 1" in capsys.readouterr().out

    @pytest.mark.asyncio
    async def test_send_message_list(self, service):
        completion, message = _make_completion("hello")
        service.client.chat.completions.create.return_value = completion
        service.message_list = [{ROLE: USER, CONTENT: "hi"}]

        with patch.object(service, "calculate", new=AsyncMock(return_value="calc-ok")) as mock_calc:
            result = await service.send_message_list()

        assert result == "hello"
        assert service.message_list[-1] is message
        service.client.chat.completions.create.assert_called_once_with(
            model="gpt-3.5-turbo",
            messages=service.message_list,
            max_tokens=MAX_TOKENS,
            temperature=TEMPERATURE,
        )
        mock_calc.assert_awaited_once_with(NUMBER_OF_REQUESTS, NUMBER_OF_REQUESTS)

    @pytest.mark.asyncio
    async def test_add_message(self, service):
        with patch.object(service, "send_message_list", new=AsyncMock(return_value="reply")) as mock_send:
            result = await service.add_message("hey")

        assert result == "reply"
        assert service.message_list == [{ROLE: USER, CONTENT: "hey"}]
        mock_send.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_send_question(self, service):
        with (
            patch.object(service, "calculate", new=AsyncMock(return_value="calc")) as mock_calc,
            patch.object(service, "send_message_list", new=AsyncMock(return_value="ans")) as mock_send,
        ):
            result = await service.send_question("sys", "q")

        assert result == "ans"
        assert service.retries == NUMBER_OF_REQUESTS
        assert service.message_list == [
            {ROLE: SYSTEM, CONTENT: "sys"},
            {ROLE: USER, CONTENT: "q"},
        ]
        mock_calc.assert_awaited_once_with(NUMBER_OF_REQUESTS, NUMBER_OF_REQUESTS)
        mock_send.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_send_answer(self, service):
        with (
            patch.object(service, "calculate", new=AsyncMock(return_value="calc")) as mock_calc,
            patch.object(service, "send_message_list", new=AsyncMock(return_value="done")) as mock_send,
        ):
            result = await service.send_answer("sys", "a")

        assert result == "done"
        assert service.retries == NUMBER_OF_REQUESTS
        assert service.message_list == [
            {ROLE: SYSTEM, CONTENT: "sys"},
            {ROLE: USER, CONTENT: "a"},
        ]
        mock_calc.assert_awaited_once_with(NUMBER_OF_REQUESTS, NUMBER_OF_REQUESTS)
        mock_send.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_add_question(self, service):
        service.retries = 2
        with (
            patch.object(service, "calculate", new=AsyncMock(return_value="calc")) as mock_calc,
            patch.object(service, "send_message_list", new=AsyncMock(return_value="ok")) as mock_send,
        ):
            result = await service.add_question("q?")

        assert result == "ok"
        assert service.message_list == [
            {ROLE: USER, CONTENT: "q?"},
            {ROLE: SYSTEM, CONTENT: "q?"},
        ]
        mock_calc.assert_awaited_once_with(NUMBER_OF_REQUESTS, 2)
        mock_send.assert_awaited_once()
