import difflib
import json
import os

import pytest

from backend import quiz_function, quiz_tool
from backend.quiz_function import clean_message, clean_text, parse_quiz

TEST_DIR = "tests/test_files"


@pytest.mark.parametrize(
    "text, expected",
    [
        ("See pages 5–7", "See pages 5–7"),
        ("*See pages 5–7.*", "See pages 5–7."),
        ("**Explanation**", "Explanation"),
        ("*Explanation", "Explanation"),
        (r"\*Explanation", r"\*Explanation"),
        ("* Explanation", "* Explanation"),
        ("See *page 5*", "See *page 5*"),
        ("*First* and *second*", "*First* and *second*"),
        ("**First** and **second**", "**First** and **second**"),
        (r"*Escaped closer\*", r"Escaped closer\*"),
        ("*First\nSecond*", "First\nSecond*"),
        ("**First\nSecond**", "**First\nSecond**"),
        ("*First\r\n*Second*", "First\r\n*Second*"),
        ("*First*\nSecond", "*First*\nSecond"),
        ("    ", ""),
        ("B) Sputnik 1", "B) Sputnik 1"),
        ("a -> b. :)", "a -> b. :)"),
        (":(", ":("),
        ("(See page 5.)", "(See page 5.)"),
        ("Heading\n---", "Heading\n---"),
        ("$$\nx = 2\n$$", "$$\nx = 2\n$$"),
        ("See pages 5–7.\n\n---", "See pages 5–7."),
        ("— See pages 5–7.", "— See pages 5–7."),
    ],
)
def test_clean_text_preserves_content(text, expected):
    assert clean_text(text) == expected


@pytest.mark.parametrize("separator", [",", "|"])
def test_answer_key_separators_do_not_become_explanations(separator):
    message = f"1. First?\nA) One\nB) Two\n\n2. Second?\nA) Three\nB) Four\n\n1.B {separator} 2.A"
    _, questions = parse_quiz(message, True)
    assert [question["correct_index"] for question in questions] == [1, 0]
    assert all("explanation" not in question for question in questions)


@pytest.mark.parametrize(
    "answer, expected",
    [
        ("1. B — Explanation", "<p>Explanation</p>"),
        ("Answer: B — Explanation", "<p>Explanation</p>"),
        ("Answer: B\n— Explanation", "<p>— Explanation</p>"),
        (
            "1. **B** An **important** detail",
            "<p>An <strong>important</strong> detail</p>",
        ),
        ("1. B) a -> b. :)", "<p>a -&gt; b. :)</p>"),
    ],
)
def test_answer_key_em_dash_separator(answer, expected):
    _, questions = parse_quiz(f"1. Which?\nA) One\nB) Two\n\n{answer}", True)
    assert questions[0]["explanation"] == expected


def test_last_answer_keeps_multiple_paragraphs():
    message = """1. First?
A) One
B) Two
Answer: A

First explanation paragraph.

Second explanation paragraph.

2. Second?
A) Three
B) Four
Answer: A

Third explanation paragraph.

Fourth explanation paragraph.
"""
    _, questions = parse_quiz(message, True)
    assert questions[1]["explanation"] == (
        "<p>Third explanation paragraph.</p>\n<p>Fourth explanation paragraph.</p>"
    )


def test_answer_key_headings_with_lettered_explanation_lists():
    message = """### Question 1: Which choice?
A. First
B. Second

### 1. B — Second choice

A. A detail
B. Another detail
"""
    _, questions = parse_quiz(message, True)
    assert len(questions) == 1
    assert questions[0]["correct_index"] == 1
    assert (
        questions[0]["explanation"]
        == "<p>Second choice</p>\n<p>A. A detail\nB. Another detail</p>"
    )


@pytest.mark.parametrize("backend", [quiz_function, quiz_tool])
def test_escaped_asterisks_survive_markdown_conversion(backend):
    text = r"Here is a literal \*asterisk\* and *real emphasis*."
    assert backend._markdown_to_html(text) == (
        "<p>Here is a literal &#42;asterisk&#42; and <em>real emphasis</em>.</p>"
    )


@pytest.mark.parametrize("backend", [quiz_function, quiz_tool])
def test_backslash_math_delimiters(backend):
    inline = r"\(x < y\)"
    display = "\\[\nx > y\n\\]"
    text = f"{inline}\n\n{display}"
    assert clean_message(text, True, True) == text
    assert backend._markdown_to_html(text) == f"<p>{inline}</p>\n<p>{display}</p>"


@pytest.mark.parametrize("backend", [quiz_function, quiz_tool])
def test_markdown_conversion_preserves_math_verbatim(backend):
    text = "$x > y$ and $x < y$ and $x &lt; y$\n\n$$\na & b\n$$"
    assert backend._markdown_to_html(text) == (
        "<p>$x > y$ and $x < y$ and $x &lt; y$</p>\n<p>$$\na & b\n$$</p>"
    )


@pytest.mark.parametrize("backend", [quiz_function, quiz_tool])
def test_inline_math_does_not_span_blockquotes(backend):
    text = "$5\n\n> quote\n\n$3"
    assert "<blockquote>" in backend._markdown_to_html(text)


@pytest.mark.parametrize("backend", [quiz_function, quiz_tool])
@pytest.mark.parametrize("delimiter", ["$", "$$"])
def test_markdown_conversion_preserves_latex_escapes(backend, delimiter):
    text = delimiter + r"\text{a\_b} + \{x\}" + delimiter
    assert backend._markdown_to_html(text) == f"<p>{text}</p>"


def minimal_body(content: str):
    return {"messages": [{"role": "user", "content": content}]}


@pytest.mark.parametrize(
    "file", [f for f in os.listdir(TEST_DIR) if f.endswith(".json")]
)
def test_each_case(file):

    path = os.path.join(TEST_DIR, file)

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert "content" in data, (
        f"The test file, {file}, is missing 'content': {data.keys()}"
    )

    assert "expected" in data, (
        f"The test file, {file}, is missing 'expected' field: {data.keys()}"
    )

    content: str = data["content"]
    expected: list[str | list[dict]] = data["expected"]

    output: tuple[str, list[dict]] = parse_quiz(
        clean_message(content, True, True), True
    )

    os.makedirs("tmp", exist_ok=True)
    with open(f"tmp/{file.replace('.json', '.out')}", "w") as f:
        f.write(json.dumps({"expected": output}))

    assert output[0] == expected[0], (
        f"Different title received in {file}. "
        f"This may not be a bad thing: verify the title."
    )

    assert_json_equal(expected[1], output[1], file)


def test_markdown_table():
    content = """## Question #1

Which planet has the largest diameter?

| Planet | Approx. diameter |
|---|---|
| Earth | 12,742 km |
| Mars | 6,779 km |
| Jupiter | 139,820 km |
| Neptune | 49,244 km |

A. Earth
B. Mars
C. Jupiter
D. Neptune

**Answer:** C. Jupiter — 139,820 km
"""

    output = parse_quiz(
        clean_message(content, True, True),
        True,
    )

    question = output[1][0]

    assert "<table>" in question["question"]
    assert "<th>Planet</th>" in question["question"]
    assert "<td>Jupiter</td>" in question["question"]
    assert "<td>139,820 km</td>" in question["question"]

    assert question["options"] == [
        "<p>Earth</p>",
        "<p>Mars</p>",
        "<p>Jupiter</p>",
        "<p>Neptune</p>",
    ]

    assert question["correct_index"] == 2


def assert_json_equal(expected, actual, file):
    expected_json = json.dumps(
        expected, ensure_ascii=False, indent=2, sort_keys=True
    ).splitlines()
    actual_json = json.dumps(
        actual, ensure_ascii=False, indent=2, sort_keys=True
    ).splitlines()

    diff = "\n".join(
        difflib.unified_diff(
            expected_json,
            actual_json,
            fromfile="expected",
            tofile="actual",
            lineterm="",
        )
    )

    assert expected == actual, f"Different questions in {file}:\n\n{diff}"


@pytest.mark.parametrize("backend", [quiz_function, quiz_tool])
def test_fenced_html_becomes_literal_code_with_language(backend):
    html = backend._markdown_to_html("Read this:\n\n```html\n<svg>**text**</svg>\n```")
    assert html == (
        '<p>Read this:</p>\n<pre><code class="language-html">'
        "&lt;svg&gt;**text**&lt;/svg&gt;\n</code></pre>"
    )


@pytest.mark.parametrize("backend", [quiz_function, quiz_tool])
def test_nested_fences_stay_raw_inside_a_longer_fence(backend):
    html = backend._markdown_to_html(
        "Read this:\n\n````markdown\n```html\n<svg>**text**</svg>\n```\n````"
    )
    assert html == (
        '<p>Read this:</p>\n<pre><code class="language-markdown">'
        "```html\n&lt;svg&gt;**text**&lt;/svg&gt;\n```\n</code></pre>"
    )


def test_clean_message_preserves_nested_fences():
    text = "Read this:\n\n````markdown\n```html\n<svg>\n```\n````"
    assert clean_message(text, True, True) == text
