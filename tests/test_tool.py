import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest
from fastapi.responses import HTMLResponse

from backend.build import TOOL_FILE, TOOL_OUTPUT, build

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def tool_class():
    """Build once and load the generated Tools class."""

    build(TOOL_FILE, TOOL_OUTPUT)

    assert TOOL_OUTPUT.exists(), f"Build did not produce {TOOL_OUTPUT}"

    spec = importlib.util.spec_from_file_location(
        "built_tool_function",
        TOOL_OUTPUT,
    )
    assert spec is not None
    assert spec.loader is not None

    module = importlib.util.module_from_spec(spec)
    sys.modules["built_tool_function"] = module
    spec.loader.exec_module(module)

    return module.Tools


@pytest.fixture
def quiz_tool(tool_class):
    return tool_class()


@pytest.mark.asyncio
async def test_generate_quiz_success(quiz_tool):
    """Test that a valid MCQ quiz generates an HTMLResponse with the correct title."""
    title = "Test Quiz"
    questions = [{"question": "What is 2+2?", "answer": "4", "distractors": ["3", "5"]}]
    quiz_tool.valves.quiz_mode = "multiple-choice questions"

    response = await quiz_tool.generate_quiz(title, questions)

    assert isinstance(response, HTMLResponse)
    assert title in response.body.decode("utf-8")


@pytest.mark.asyncio
async def test_generate_quiz_rejects_object_title(quiz_tool):
    questions = [{"question": "What is 2+2?", "answer": "4", "distractors": ["3"]}]

    response = await quiz_tool.generate_quiz({"name": "Math"}, questions)

    assert isinstance(response, str)
    assert "title must be a string" in response


@pytest.mark.asyncio
async def test_generate_quiz_flashcard(quiz_tool):
    """Test that a valid flashcard quiz generates an HTMLResponse without distractors."""
    title = "Test Flashcards"
    questions = [{"question": "What is 2+2?", "answer": "4"}]
    quiz_tool.valves.quiz_mode = "flashcards"

    response = await quiz_tool.generate_quiz(title, questions)

    assert isinstance(response, HTMLResponse)

    body = response.body.decode("utf-8")
    assert title in body

    match = re.search(
        r'<script id="app-data" type="application/json">(.*?)</script>',
        body,
        re.DOTALL,
    )
    assert match is not None

    app_data = json.loads(match.group(1))

    assert app_data["mode"] == "flashcard"
    assert app_data["enhancedCodeBlocks"] is False
    assert app_data["maxAttempts"] == 0
    assert app_data["quiz"]["questions"][0]["options"] == ["<p>4</p>"]
    assert app_data["quiz"]["questions"][0]["question"] == "<p>What is 2+2?</p>"
    assert app_data["quiz"]["questions"][0]["correct_index"] == 0


@pytest.mark.asyncio
async def test_generate_quiz_invalid_type(quiz_tool):
    """Test that providing a non-list for questions returns an error message."""
    title = "Bad Type Quiz"
    questions = "not a list"

    response = await quiz_tool.generate_quiz(title, questions)

    assert isinstance(response, str)
    assert "must be a list of question objects" in response


@pytest.mark.asyncio
async def test_generate_quiz_missing_keys(quiz_tool):
    """Test that providing questions with missing keys returns an error message."""
    title = "Missing Keys Quiz"
    questions = [{"question": "Where is the answer?"}]
    quiz_tool.valves.quiz_mode = "multiple-choice questions"

    response = await quiz_tool.generate_quiz(title, questions)

    assert isinstance(response, str)
    assert "no valid questions could be recovered" in response


@pytest.mark.asyncio
async def test_generate_quiz_theme_light(quiz_tool):
    """Test that setting dark_mode to light applies the light theme CSS."""
    title = "Light Mode Quiz"
    questions = [{"question": "Is it light?", "answer": "Yes", "distractors": ["No"]}]
    quiz_tool.valves.quiz_mode = "multiple-choice questions"
    quiz_tool.valves.theme_mode = "light"

    response = await quiz_tool.generate_quiz(title, questions)

    assert isinstance(response, HTMLResponse)

    body = response.body.decode("utf-8")

    assert "--bg: oklch(100% 0 0);" in body
    assert "--bg: oklch(20% 0 0);" not in body


@pytest.mark.asyncio
async def test_generate_quiz_theme_dark(quiz_tool):
    """Test that setting dark_mode to dark applies the dark theme CSS."""
    title = "Dark Mode Quiz"
    questions = [{"question": "Is it dark?", "answer": "Yes", "distractors": ["No"]}]
    quiz_tool.valves.quiz_mode = "multiple-choice questions"
    quiz_tool.valves.theme_mode = "dark"

    response = await quiz_tool.generate_quiz(title, questions)

    assert isinstance(response, HTMLResponse)

    body = response.body.decode("utf-8")

    assert "--bg: oklch(20% 0 0);" in body
    assert "--bg: oklch(100% 0 0);" not in body


@pytest.mark.asyncio
async def test_generate_mathjax(quiz_tool):
    """Test enabling MathJax."""
    title = "Math Quiz"
    questions = [
        {"question": "What is $x$?", "answer": "Variable", "distractors": ["Number"]}
    ]
    quiz_tool.valves.quiz_mode = "multiple-choice questions"
    quiz_tool.valves.render_latex = True

    response = await quiz_tool.generate_quiz(title, questions)

    assert isinstance(response, HTMLResponse)

    body = response.body.decode("utf-8")

    assert "https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js" in body


@pytest.mark.asyncio
async def test_generate_code_blocks_valve(quiz_tool):
    title = "Code Blocks Quiz"
    questions = [{"question": "What is 2+2?", "answer": "4", "distractors": ["3"]}]
    quiz_tool.valves.quiz_mode = "multiple-choice questions"
    quiz_tool.valves.enhanced_code_blocks = False

    response = await quiz_tool.generate_quiz(title, questions)

    assert isinstance(response, HTMLResponse)

    body = response.body.decode("utf-8")
    match = re.search(
        r'<script id="app-data" type="application/json">(.*?)</script>',
        body,
        re.DOTALL,
    )

    assert match is not None
    assert json.loads(match.group(1))["enhancedCodeBlocks"] is False


@pytest.mark.asyncio
async def test_generate_max_attempts_valve(quiz_tool):
    title = "Max Attempts Quiz"
    questions = [{"question": "What is 2+2?", "answer": "4", "distractors": ["3"]}]
    quiz_tool.valves.max_attempts = 1

    response = await quiz_tool.generate_quiz(title, questions)

    assert isinstance(response, HTMLResponse)

    body = response.body.decode("utf-8")
    match = re.search(
        r'<script id="app-data" type="application/json">(.*?)</script>',
        body,
        re.DOTALL,
    )

    assert match is not None
    assert json.loads(match.group(1))["maxAttempts"] == 1
