"""
title: QuizUI
author: Axel Chamberland
git_url: https://github.com/axel-chamberland/OpenQuizUI
description: This tool allows large language models to generate interactive multiple-choice quizzes and flashcards.
version: 3.0.1
licence: MIT
"""

import random
import re
from functools import wraps
from textwrap import dedent
from typing import Literal

import markdown
import regex
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from backend.build import THEMES


class Tools:
    class Valves(BaseModel):
        shuffle_choices: bool = Field(
            default=True,
            description="Shuffle the order of choices",
        )
        render_latex: bool = Field(
            default=False,
            title="Render LaTeX",
            description=(
                "Disabled by default. Render LaTeX math with MathJax "
                "(mathjax@3) via the jsDelivr CDN. Requires Internet access to load it. "
                "When disabled or offline, TeX expressions are displayed as plain text."
            ),
        )
        enhanced_code_blocks: bool = Field(
            default=False,
            description=(
                "Disabled by default. Enhance code blocks with @profpowell/code-block from "
                "the jsDelivr CDN (syntax highlighting, Copy button, line numbers, collapse "
                "and HTML/SVG preview). When disabled or offline, code blocks remain plain "
                "text without syntax highlighting or controls."
            ),
        )
        include_explanations: bool = Field(
            default=False,
            description=(
                "Instructs the model to include an explanation for each question. "
                "Disabled by default as it requires the model to generate extra content."
            ),
        )

        max_attempts: int = Field(
            default=0,
            ge=0,
            title="Maximum Attempts",
            description=(
                "Maximum wrong choices allowed before revealing the answer. "
                "0 uses all choices but one."
            ),
        )

        quiz_mode: Literal["multiple-choice questions", "flashcards"] = Field(
            default="multiple-choice questions",
            description=(
                "Multiple-choice questions: users can toggle between MCQ "
                "and flashcards using the same questions. "
                "Flashcards: the model concentrates on generating flashcards "
                "(no MCQ toggle)."
            ),
        )

        theme_mode: Literal["browser", "light", "dark"] = Field(
            default="browser",
        )

        light_theme: Literal[tuple(THEMES)] = Field(
            default="default_light",
            description=(
                "Change the light mode theme. "
                "To define a new theme, add it to the THEMES dictionary at the top of the code. "
            ),
        )
        dark_theme: Literal[tuple(THEMES)] = Field(
            default="default_dark",
            description=(
                "Change the dark mode theme. "
                "To define a new theme, add it to the THEMES dictionary at the top of the code. "
            ),
        )
        prevent_reference_shuffle: bool = Field(
            default=True,
            description=(
                "Prevent shuffling choices when a choice refers to another "
                "answer choice's position or it is a true/false question."
            ),
        )
        choice_reference_patterns: str = Field(
            default="",
            description=(
                "Additional regex patterns for detecting when a choice should not be shuffled. "
                "Separate multiple patterns with |."
            ),
        )
        request_retention: float = Field(
            default=0.9,
            ge=0.0,
            le=1.0,
            description=(
                "Target probability of recalling a card when it is scheduled for review "
                "in spaced repetition mode. "
                "Higher values generally result in shorter review intervals and more "
                "frequent reviews; lower values generally result in longer intervals "
                "and less frequent reviews."
            ),
        )
        spaced_repetition_queue_size: int = Field(
            default=20,
            ge=1,
            description=(
                "Number of questions available at a time in spaced repetition mode. "
                "Larger values provide a larger pool of questions to review before "
                "the queue needs to be replenished."
            ),
        )
        spaced_repetition: bool = Field(
            default=False,
            description=(
                "Disabled by default. Start the quiz in spaced repetition mode when it "
                "loads. Loads the FSRS scheduler (ts-fsrs@5.4.2) via the jsDelivr CDN; "
                "requires Internet access."
            ),
        )

    def __init__(self):
        self.valves = self.Valves()

    # This function adds to the docstring of generate_quiz for extra optional instructions
    def __getattribute__(self, name):
        if name == "generate_quiz":
            original = object.__getattribute__(
                self, "generate_quiz"
            )  # same name, no recursion
            valves = object.__getattribute__(self, "valves")

            @wraps(original)
            async def generate_quiz(*args, **kwargs):
                return await original(*args, **kwargs)

            doc = original.__doc__ or ""

            if valves.quiz_mode == "flashcards":
                doc = dedent("""
            Generate a flashcard quiz and display it to the user.

            Args:
                title (str):
                    The title of the quiz.

                questions (list[dict]):
                    A list of question objects. Each dictionary MUST contain
                    these two keys:
                        - "question" (str): The question text.
                        - "answer"   (str): The single CORRECT answer,
                                        written out in full.

                    Example of one valid item:
                        {
                            "question": "What is the capital of France?",
                            "answer": "Paris"
                        }

                    Write the answer only once, in "answer".
                    Do not rename any key.
                    Every item must follow this exact structure or the quiz
                    will fail to generate.

            Returns:
                Generated quiz accessible to the user,
                or an error message.
            """)
            if valves.include_explanations:
                doc += dedent("""

            Additional requirement:
                Each question dict MUST also include an "explanation" (str) key —
                a concise explanation of why the correct answer is correct, written
                to teach the underlying concept.
            """)
            generate_quiz.__doc__ = doc
            return generate_quiz

        return object.__getattribute__(self, name)

    async def generate_quiz(self, title: str, questions: list[dict]):
        """
        Generate a multiple-choice quiz and display it to the user.

        Args:
            title (str):
                The title of the quiz.

            questions (list[dict]):
                A list of question objects. Each dictionary MUST contain
                these three keys:
                    - "question"    (str)       The question text.
                    - "answer"      (str)       The single CORRECT answer,
                                                 written out in full.
                    - "distractors" (list[str]) 1 or more WRONG answers.
                                                 Do not include the correct
                                                 answer in this list.

                Example of one valid item:
                    {
                        "question": "What is the capital of France?",
                        "answer": "Paris",
                        "distractors": ["Berlin", "Rome", "Madrid"]
                    }

                Write the answer only once, in "answer" — do not also
                repeat it inside "distractors". Do not rename any key.
                Every item must follow this exact structure or the quiz
                will fail to generate.

        Returns:
            Generated quiz accessible to the user,
            or an error message.
        """
        if not isinstance(title, str):
            return "The quiz title must be a string. Please retry with a text title."

        try:
            questions_and_answers, warnings = normalize_questions(
                questions, self.valves.quiz_mode
            )

            if not questions_and_answers:
                error_report = "\n".join(f"- {w}" for w in warnings)
                if self.valves.quiz_mode == "flashcards":
                    requirements = (
                        "Please regenerate the JSON. Each item needs 'question' "
                        "(string) and 'answer' (string, the correct answer)."
                    )
                else:
                    requirements = (
                        "Please regenerate the JSON. Each item needs 'question' "
                        "(string), 'answer' (string, the correct answer), and "
                        "'distractors' (a list of at least 1 wrong answer)."
                    )

                return (
                    "The quiz could not be generated because no valid "
                    "questions could be recovered from 'questions':\n\n"
                    f"{error_report}\n\n"
                    f"{requirements}"
                )

            choice_reference_patterns = [
                pattern.strip()
                for pattern in self.valves.choice_reference_patterns.split("|")
                if pattern.strip()
            ]

            if self.valves.shuffle_choices and self.valves.quiz_mode != "flashcards":
                shuffle_options(
                    questions_and_answers,
                    self.valves.prevent_reference_shuffle,
                    r"\p{L}",
                    choice_reference_patterns,
                )
            # Convert paragraphs and markdown tables to HTML per-question
            for q in questions_and_answers:
                q["question"] = _markdown_to_html(q.get("question", ""))
                q["options"] = [_markdown_to_html(opt) for opt in q.get("options", [])]
                if "explanation" in q:
                    q["explanation"] = _markdown_to_html(q["explanation"])

            quiz = {"title": title, "questions": questions_and_answers}

            # Modify Theme

            option_dark = self.valves.dark_theme
            option_light = self.valves.light_theme

            if self.valves.theme_mode == "light":
                option_dark = option_light
            elif self.valves.theme_mode == "dark":
                option_light = option_dark

            dark_theme = THEMES.get(option_dark, THEMES["default_dark"])
            light_theme = THEMES.get(option_light, THEMES["default_light"])

            # Generate quiz
            content = wrap_html(
                quiz,
                self.valves.render_latex,
                light_theme,
                dark_theme,
                "mcq"
                if self.valves.quiz_mode == "multiple-choice questions"
                else "flashcard",
                self.valves.request_retention,
                self.valves.spaced_repetition_queue_size,
                self.valves.spaced_repetition,
                self.valves.enhanced_code_blocks,
                self.valves.max_attempts,
            )
            return HTMLResponse(
                content=content,
                headers={"Content-Disposition": "inline"},
            )

        except Exception as e:
            return f"An unexpected error occurred: {e}"


# =========================
# NORMALIZATION
# =========================

# Accepted synonyms for each field, since weaker models often use a
# slightly different key name than the one requested.
_QUESTION_KEYS = ("question", "q", "prompt", "text")
_ANSWER_KEYS = ("answer", "correct", "correct_answer", "correct_option")
_DISTRACTOR_KEYS = (
    "distractors",
    "wrong_answers",
    "incorrect_answers",
    "wrong_options",
)
_EXPLANATION_KEYS = ("explanation", "rationale", "why", "reason")


def _first_present(d: dict, keys, expected_type=None):
    for k in keys:
        if k in d:
            v = d[k]
            if expected_type is None or isinstance(v, expected_type):
                return v
    return None


BACKSLASH_MATH = r"\\\([^\r\n]*?\\\)|\\\[[\s\S]*?\\\]"

# A fenced code block, from the opening fence to its matching closing fence.
# The closing fence must be at least as long as the opening one, so a
# shorter fence inside a longer block stays raw code.
FENCED_CODE = (
    r"(?P<fence>(?P<fence_marker>`{3,})[^\n]*\n"
    r"[\s\S]*?^[ \t]*(?P=fence_marker)`*[^\S\n]*$)"
)

# An inline code span, delimited by matching runs of backticks so the
# backticks of a longer fence are not paired off as empty spans.
INLINE_CODE = r"(?<!`)(?P<ticks>`+)(?!`)[\s\S]*?(?<!`)(?P=ticks)(?!`)"
INLINE_CODE_LINE = r"(?<!`)(?P<ticks>`+)(?!`)[^\n]*?(?<!`)(?P=ticks)(?!`)"

# Everything the Markdown conversion must leave untouched: fenced code,
# inline code, math and escaped asterisks. The fence comes first so a
# block holding backticks or dollars is not split by the inline patterns.
PROTECTED_MARKDOWN = "|".join(
    [
        FENCED_CODE,  # ``` ... ```
        INLINE_CODE,  # `...`
        r"\$\$[\s\S]*?\$\$",  # $$ display math $$
        r"\$(?!\$)[^\r\n]*?\$(?!\$)",  # $ inline math $
        BACKSLASH_MATH,  # \( ... \) and \[ ... \]
        r"(?<!\\)(?:\\\\)*\\\*",  # escaped asterisk
    ]
)


def _markdown_to_html(text):
    protected = []

    def protect(match):
        if match.group("fence") is not None:
            # Let Python-Markdown turn fences into code blocks itself, so the
            # language and the escaping stay its job.
            return match[0]

        value = match[0]
        if value.endswith(r"\*"):
            # Keep escaped asterisks literal in the frontend Markdown pass.
            value = "\\" * ((len(value) - 2) // 2) + "&#42;"
        protected.append(value)
        return f"\x00CODE{len(protected) - 1}\x00"

    text = re.sub(PROTECTED_MARKDOWN, protect, text, flags=re.MULTILINE)
    text = markdown.markdown(text, extensions=["tables", "fenced_code"])

    return re.sub(r"\x00CODE(\d+)\x00", lambda match: protected[int(match[1])], text)


def normalize_questions(questions, mode) -> tuple[list[dict], list[str]]:
    """
    Best-effort cleanup of whatever the model produced.

    Returns (normalized_questions, warnings). Items that can't be
    salvaged are skipped (with a warning) rather than aborting the
    whole quiz — one bad question shouldn't sink the other nine.
    """
    warnings: list[str] = []

    if not isinstance(questions, list):
        return [], [
            (
                f"'questions' must be a list of question objects, got "
                f"'{type(questions).__name__}'."
            )
        ]

    normalized = []

    for i, q in enumerate(questions):
        label = f"Question at position {i}"

        if not isinstance(q, dict):
            warnings.append(f"{label} is not an object — skipped.")
            continue

        question_text = _first_present(q, _QUESTION_KEYS)

        if question_text is None:
            warnings.append(f"{label} is missing question text — skipped.")
            continue

        question_text = str(question_text)

        if not question_text.strip():
            warnings.append(f"{label} is missing question text — skipped.")
            continue

        options = None
        correct_index = None

        # --- Preferred path: answer + distractors -------------------
        # No text-matching needed here: we build the option list
        # ourselves, so the correct answer can't fail to line up with
        # itself the way it could when the model had to repeat it
        # verbatim inside an "options" array.
        answer_text = _first_present(q, _ANSWER_KEYS)

        if answer_text is not None:
            answer_text = str(answer_text)

        distractors = _first_present(q, _DISTRACTOR_KEYS, list)

        if answer_text:
            if mode == "flashcards":
                options = [answer_text]
                correct_index = 0

            elif distractors:
                distractors = [str(d) for d in distractors if str(d).strip()]

                # Guard against the model accidentally repeating the
                # answer inside distractors too (ignoring case/punctuation
                # so "Paris." doesn't slip past "Paris").
                norm_answer = answer_text.strip().lower().rstrip(".")
                distractors = [
                    d
                    for d in distractors
                    if d.strip().lower().rstrip(".") != norm_answer
                ]
                if distractors:
                    options = [answer_text] + distractors
                    correct_index = 0

        if options is None or correct_index is None:
            if mode == "flashcards":
                warnings.append(
                    f"{label} ('{question_text[:40]}...') — could not determine "
                    f"a valid answer — skipped."
                )
            else:
                warnings.append(
                    f"{label} ('{question_text[:40]}...') — could not determine "
                    f"a valid answer and distractors — skipped."
                )
            continue

        explanation = _first_present(q, _EXPLANATION_KEYS)
        if explanation is not None:
            explanation = str(explanation).strip() or None

        item = {
            "id": q.get("id") or f"q{i + 1}",
            "question": question_text,
            "options": options,
            "correct_index": correct_index,
        }
        if explanation:
            item["explanation"] = explanation

        normalized.append(item)

    return normalized, warnings


# =========================
# QUIZ LOGIC
# =========================


def shuffle_options(
    questions: list[dict],
    prevent_reference_shuffle: bool = False,
    choice_pattern: str = r"\p{L}",
    choice_reference_patterns: list[str] | None = None,
):

    if choice_reference_patterns is None:
        choice_reference_patterns = []

    for question in questions:
        choices = question["options"]

        if prevent_reference_shuffle and any(
            refers_to_other_options(
                choice,
                choice_pattern,
                choice_reference_patterns,
            )
            for choice in choices
        ):
            continue

        indices = [x for x in range(len(question["options"]))]
        random.shuffle(indices)

        shuffled_options = []
        new_correct_index = None
        for new_idx, old_idx in enumerate(indices):
            shuffled_options.append(choices[old_idx])
            if old_idx == question["correct_index"]:
                new_correct_index = new_idx

        question["options"] = shuffled_options
        question["correct_index"] = new_correct_index


def refers_to_other_options(
    text: str,
    choice_pattern: str,
    choice_reference_patterns: list[str],
) -> bool:
    choice = rf"(?:{choice_pattern})"

    choice_noun_en = (
        r"(?:answer|answers|option|options|choice|choices|"
        r"statement|statements)"
    )

    choice_noun_fr = (
        r"(?:réponse|réponses|option|options|choix|"
        r"affirmation|affirmations|proposition|propositions|"
        r"énoncé|énoncés)"
    )

    relative_en = (
        r"(?:above|previous|following|"
        r"listed\s+above|listed\s+previously)"
    )

    relative_fr = (
        r"(?:ci-dessus|ci-avant|précédent(?:e|s|es)?|"
        r"suivant(?:e|s|es)?)"
    )

    # A, B, C / A and B / A, B, and C
    choice_list_en = (
        rf"{choice}"
        rf"(?:\s*,\s*{choice})*"
        rf"(?:\s*,)?\s+and\s+{choice}"
    )

    choice_list_fr = (
        rf"{choice}"
        rf"(?:\s*,\s*{choice})*"
        rf"(?:\s*,)?\s+et\s+{choice}"
    )

    # A–C / A-C / A through C / A à C
    choice_range = rf"{choice}\s*(?:[-–]|through|à)\s*{choice}"

    patterns = [
        # True/False choices.
        r"^\s*(?:true|false)\s*$",
        r"^\s*(?:vrai|faux)\s*$",
        # Explicit references to a choice label.
        rf"\b{choice_noun_en}\s+{choice}\b",
        rf"\b{choice_noun_fr}\s+{choice}\b",
        # Explicit references to a choice by relative position.
        rf"\b(?:the\s+)?{choice_noun_en}\s+{relative_en}\b",
        rf"\b(?:the\s+)?{relative_en}\s+{choice_noun_en}\b",
        rf"\b(?:le|la|les)\s+{choice_noun_fr}\s+{relative_fr}\b",
        rf"\b(?:le|la|les)\s+{relative_fr}\s+{choice_noun_fr}\b",
        # Choice lists.
        rf"\b{choice_list_en}\b",
        rf"\b{choice_list_fr}\b",
        # Choice ranges.
        rf"\b{choice_range}\b",
        # A range/list preceded by a choice noun.
        rf"\b{choice_noun_en}\s+{choice_range}\b",
        rf"\b{choice_noun_fr}\s+{choice_range}\b",
        # "statements in A–C", "propositions de A à C".
        rf"\b{choice_noun_en}\s+(?:in|from)\s+{choice_range}\b",
        rf"\b{choice_noun_fr}\s+(?:de|parmi)\s+{choice_range}\b",
        # All/none of a referenced group.
        (
            r"\b(?:all|none)\s+of\s+the\s+"
            r"(?:above|following)\b"
        ),
        (
            r"\b(?:toutes?|aucune)\s+les?\s+"
            rf"{choice_noun_fr}\s+{relative_fr}\b"
        ),
        # "tout ce qui précède".
        r"\btout\s+ce\s+qui\s+précède\b",
        # Existing correctness forms.
        (
            rf"\b{choice_list_en}\s+"
            r"(?:are|is)\s+(?:all\s+)?"
            r"(?:correct|true|accurate|valid)\b"
        ),
        (
            rf"\b{choice_list_fr}\s+"
            r"(?:sont|est)\s+(?:toutes?\s+)?"
            r"(?:correctes?|vraies|exactes|justes|valides)\b"
        ),
        (
            rf"\b{choice_range}\s+"
            r"(?:are|is)\s+(?:all\s+)?"
            r"(?:correct|true|accurate|valid)\b"
        ),
        (
            rf"\b{choice_range}\s+"
            r"(?:sont|est)\s+(?:toutes?\s+)?"
            r"(?:correctes?|vraies|exactes|justes|valides)\b"
        ),
    ]

    patterns.extend(choice_reference_patterns)

    return any(regex.search(pattern, text, regex.IGNORECASE) for pattern in patterns)


# =========================
# HTML WRAPPER
# =========================


def wrap_html(
    quiz,
    render_latex: bool,
    light_theme="default_light",
    dark_theme="default_dark",
    default_mode="mcq",
    request_retention=0.9,
    spaced_repetition_queue_size=20,
    spaced_repetition: bool = False,
    enhanced_code_blocks: bool = False,
    max_attempts: int = 0,
):
    return "__HTML_PLACEHOLDER__"
