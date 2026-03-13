from scanner.cost import estimate_call_cost_usd
from scanner.models import DetectedCall
from scanner.patterns import detect_anthropic_calls


def test_detect_anthropic_python_line():
    text = "client.messages.create(model='claude-3-opus', max_tokens=4096, messages=[...])"
    calls = detect_anthropic_calls("service.py", text)
    assert len(calls) == 1
    assert calls[0].model == "claude-3-opus"
    assert calls[0].max_tokens == 4096


def test_detect_ignores_non_invocation_mentions():
    text = """
    import anthropic
    # call Claude here later
    api_key = os.getenv(\"CLAUDE_API_KEY\")
    """
    calls = detect_anthropic_calls("service.py", text)
    assert calls == []


def test_detect_ignores_comment_and_doc_lines_with_invocation_text():
    text = """
    # response = client.messages.create(model='claude-3-opus')
    // response = client.messages.create({ model: 'claude-3-opus' })
    * response = client.messages.create({ model: 'claude-3-opus' })
    "response = client.messages.create(model='claude-3-opus')"
    """
    calls = detect_anthropic_calls("service.py", text)
    assert calls == []


def test_detect_keeps_real_invocation_when_mixed_with_comment_noise():
    text = """
    # response = client.messages.create(model='claude-3-opus')
    response = client.messages.create(model='claude-3-opus', max_tokens=512)
    """
    calls = detect_anthropic_calls("service.py", text)
    assert len(calls) == 1
    assert calls[0].model == "claude-3-opus"
    assert calls[0].max_tokens == 512


def test_cost_higher_for_large_max_tokens():
    small = DetectedCall(
        file_path="a.py",
        language="python",
        model="claude-3-5-sonnet",
        max_tokens=256,
        input_chars=200,
        raw_line="x",
    )
    large = DetectedCall(
        file_path="b.py",
        language="python",
        model="claude-3-5-sonnet",
        max_tokens=4096,
        input_chars=200,
        raw_line="x",
    )
    assert estimate_call_cost_usd(large) > estimate_call_cost_usd(small)
