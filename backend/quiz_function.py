"""
title: QuizUI
author: Axel Chamberland
git_url: https://github.com/axel-chamberland/OpenQuizUI
description: Converts a multiple-choice quiz or flashcard message into an interactive HTML quiz.
version: 3.0.1
"""

import random
import re
from typing import Literal

import markdown
import regex
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from backend.build import THEMES


class Action:
    icon_url = "https://raw.githubusercontent.com/axel-chamberland/Open-QuizUI/main/frontend/assets/action_logo.svg"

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
            default=True,
            description="Attempt to include an explanation for each question if one exists",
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

        strip_references: bool = Field(
            default=True,
            description="Remove reference-style link definitions: [id]: url",
        )

        strip_ending_brackets: bool = Field(
            default=True,
            description=(
                "LLMs will sometimes give the answer inline in [brackets]"
                "or a hint that gives off the answer. This may interfere with some questions."
            ),
        )

        quiz_mode: Literal["multiple-choice questions", "flashcards"] = Field(
            default="multiple-choice questions",
            description=(
                "Default mode to start the quiz in. This does not affect the parsing; "
                "use parse_mode for that."
            ),
        )

        parse_mode: Literal["auto", "multiple-choice questions", "flashcards"] = Field(
            default="auto",
            description=(
                "How to parse the message. 'auto' tries multiple-choice questions first "
                "and falls back to flashcards when the message holds no choices; the other "
                "values force one format. Forcing flashcards on a quiz with choices shows "
                "it as cards, using the correct choice as the answer."
            ),
        )

        flashcard_format: Literal["auto", "table", "question labels"] = Field(
            default="auto",
            description=(
                "Which part of a flashcard message holds the cards. 'auto' reads a markdown "
                "table first, since a table is the clearer signal, and question labels only "
                "when the message holds no table. The other values read that part alone, "
                "without falling back to the other one."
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

        question_pattern: str = Field(
            default=r"question|bonus|q(?!\p{L})",
            description="Regex pattern for detecting question labels; use | for OR.",
        )
        answer_pattern: str = Field(
            default="answer|correct answer|réponse|bonne réponse|réponse correcte|r|a",
            description="Regex pattern for detecting answer labels; use | for OR.",
        )
        choice_pattern: str = Field(
            default=r"\p{L}",
            description="Regex for the multiple-choice option identifier.",
        )
        prevent_reference_shuffle: bool = Field(
            default=True,
            description=(
                "Prevent shuffling choices when a choice refers to another "
                "answer choice or it is a true/false question."
            ),
        )
        choice_reference_patterns: str = Field(
            default="",
            description=(
                "Additional regex patterns for detecting when a choice should not be shuffled."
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

    # Settings each user changes for themselves, in the Valves section of
    # the chat's Controls panel: the Controls button, then Valves, then the
    # Functions tab. Every field here also exists in Valves above: whatever
    # the user leaves alone follows the admin's value, so a user who never
    # opens the panel gets the quiz as the admin set it up.
    class UserValves(BaseModel):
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
            default=True,
            description="Attempt to include an explanation for each question if one exists",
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

        strip_references: bool = Field(
            default=True,
            description="Remove reference-style link definitions: [id]: url",
        )

        strip_ending_brackets: bool = Field(
            default=True,
            description=(
                "LLMs will sometimes give the answer inline in [brackets]"
                "or a hint that gives off the answer. This may interfere with some questions."
            ),
        )

        quiz_mode: Literal["multiple-choice questions", "flashcards"] = Field(
            default="multiple-choice questions",
            description=(
                "Default mode to start the quiz in. This does not affect the parsing; "
                "use parse_mode for that."
            ),
        )

        parse_mode: Literal["auto", "multiple-choice questions", "flashcards"] = Field(
            default="auto",
            description=(
                "How to parse the message. 'auto' tries multiple-choice questions first "
                "and falls back to flashcards when the message holds no choices; the other "
                "values force one format. Forcing flashcards on a quiz with choices shows "
                "it as cards, using the correct choice as the answer."
            ),
        )

        flashcard_format: Literal["auto", "table", "question labels"] = Field(
            default="auto",
            description=(
                "Which part of a flashcard message holds the cards. 'auto' reads a markdown "
                "table first, since a table is the clearer signal, and question labels only "
                "when the message holds no table. The other values read that part alone, "
                "without falling back to the other one."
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

        question_pattern: str = Field(
            default=r"question|bonus|q(?!\p{L})",
            description="Regex pattern for detecting question labels; use | for OR.",
        )
        answer_pattern: str = Field(
            default="answer|correct answer|réponse|bonne réponse|réponse correcte|r|a",
            description="Regex pattern for detecting answer labels; use | for OR.",
        )
        choice_pattern: str = Field(
            default=r"\p{L}",
            description="Regex for the multiple-choice option identifier.",
        )
        prevent_reference_shuffle: bool = Field(
            default=True,
            description=(
                "Prevent shuffling choices when a choice refers to another "
                "answer choice or it is a true/false question."
            ),
        )
        choice_reference_patterns: str = Field(
            default="",
            description=(
                "Additional regex patterns for detecting when a choice should not be shuffled."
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

    def effective_valves(self, __user__):
        """The admin's valves with this user's own settings applied on top.

        Open WebUI hands the user's saved settings over as a UserValves
        instance that holds only the fields that user has set, so any
        other field keeps following the admin's Valves.

        Returns:
            The Valves to run with: the user's where they have their own
            value, the admin's everywhere else.
        """

        user_valves = (__user__ or {}).get("valves")

        if not isinstance(user_valves, self.UserValves):
            return self.valves

        return self.valves.model_copy(update=user_valves.model_dump(exclude_unset=True))

    async def action(
        self, body: dict, __event_emitter__, __event_call__=None, __user__=None
    ):

        try:
            # The user's own settings, everywhere they have them.
            valves = self.effective_valves(__user__)

            # Take latest message.
            # Contrary to the API endpoint which has output field, the body element only contains
            # the raw content with reasoning blocks included.
            # Verify with:
            # prints = []
            # for k, v in body["messages"][-1].items():
            #     prints.append((k, type(v)))
            # raise Exception(f"{prints}")

            # return HTMLResponse(
            #     content=f"<code>{json.dumps(body)}</code>",
            #     headers={"Content-Disposition": "inline"},
            # )

            text = body["messages"][-1]["content"]

            if text == "":
                # Alternative patch for 10.0 version: get correct chat from backend
                from open_webui.models.chats import (
                    Chats,
                )  # full path: open-webui/backend/open_webui/models/chats

                chat_id = body["chat_id"]
                msg_id = body["messages"][-1]["id"]
                message = await Chats.get_message_by_id_and_message_id(chat_id, msg_id)

                text = message["output"][-1]["content"][-1]["text"] if message else ""

            # Remove HTML tags, reasoning blocks and other artifacts
            text = clean_message(
                text, valves.strip_references, valves.strip_ending_brackets
            )

            if not text:
                raise ValueError("No content received")

            parse_mode = valves.parse_mode

            try:
                title, questions = parse_quiz(
                    text,
                    valves.include_explanations,
                    valves.question_pattern,
                    valves.answer_pattern,
                    valves.choice_pattern,
                )
            except NoQuestionsFound as error:
                if parse_mode == "multiple-choice questions":
                    raise

                # No choices: it may be flashcards as they are. A parse
                # with choices comes first because it carries more of
                # the message, so only a message that holds none of them
                # gets read as flashcards.
                try:
                    title, questions = parse_flashcards(
                        text,
                        valves.include_explanations,
                        valves.question_pattern,
                        valves.answer_pattern,
                        valves.flashcard_format,
                    )
                except NoQuestionsFound:
                    if parse_mode == "flashcards":
                        raise

                    raise NoQuestionsFound(
                        f"{error}\nNo flashcards were parsed either."
                    ) from None
            else:
                if parse_mode == "flashcards":
                    # Forced: show the quiz with choices as cards.
                    questions = flashcards_from_questions(questions)

            choice_reference_patterns = [
                pattern.strip()
                for pattern in valves.choice_reference_patterns.split("|")
                if pattern.strip()
            ]

            if valves.shuffle_choices:
                shuffle_options(
                    questions,
                    valves.prevent_reference_shuffle,
                    valves.choice_pattern,
                    choice_reference_patterns,
                )

            quiz = {"title": title, "questions": questions}

            # Modify Theme

            option_dark = valves.dark_theme
            option_light = valves.light_theme

            if valves.theme_mode == "light":
                option_dark = option_light
            elif valves.theme_mode == "dark":
                option_light = option_dark

            dark_theme = THEMES.get(option_dark, THEMES["default_dark"])
            light_theme = THEMES.get(option_light, THEMES["default_light"])

            # Generate quiz
            content = wrap_html(
                quiz,
                valves.render_latex,
                light_theme,
                dark_theme,
                "mcq"
                if valves.quiz_mode == "multiple-choice questions"
                else "flashcard",
                valves.request_retention,
                valves.spaced_repetition_queue_size,
                valves.spaced_repetition,
                valves.enhanced_code_blocks,
                valves.max_attempts,
            )

            return HTMLResponse(
                content=content,
                headers={"Content-Disposition": "inline"},
            )

        except Exception as e:
            await __event_emitter__(
                {
                    "type": "notification",
                    "data": {"type": "error", "content": f"Action failed: {str(e)}"},
                }
            )
        return {"content": "Action encountered an error"}

    # =========================
    # PARSER
    # =========================


class NoQuestionsFound(ValueError):
    """
    Raised when a message holds no questions in the parsed format.

    Kept apart from the other parse failures so 'auto' can tell an
    unusable format (try the other parser) from a formatting mistake
    inside a recognized one (report the mistake).
    """


# Use various degrees of detection for the answer keys (harder to detect than question keys).
# The first one is a numbered list, if not found, try the next pattern.
# Works both if answers are below each questions or in an answer key.
# The current regex may be too permissive, but we verify answer counts after to make up for that fact.
# This needs polishing, as some could be redundant.
# \*{0,2} is used to allow bold characters.
# Asterix could also be stripped them from lines to simplify the regex.
ANSWER_HEADING = r"^[ \t]*#{1,6}[ \t]+\d+[.)][ \t]+({CHOICE_PATTERN})(?=[ \t]+—)"
ANSWER_TABLE_ROW = (
    r"^\|\s*\*{0,2}\d+\*{0,2}\s*\|\s*\*{0,2}({CHOICE_PATTERN})\*{0,2}[^|\n]*(?=\|)"
)

ANSWER_PATTERNS = [
    ANSWER_HEADING,
    # Numbered list: 1. B
    r"^\s*\*{0,2}\d+\s*\*{0,2}\s*[\.\):-]\s*\*{0,2}({CHOICE_PATTERN})\*{0,2}(?=\s*(?:,|$))",
    # Numbered list: 1. B (less strict)
    r"^\s*\*{0,2}\d+\s*\*{0,2}\s*[\.\):-]\s*\*{0,2}({CHOICE_PATTERN})\*{0,2}\b",
    # Réponse : B / Answer: B / Correct answer: B or even **Answer** or **R:** or R:
    r"^\s*\*{0,2}(?:{ANSWER_PATTERN})\s*\*{0,2}\s*[:\-]?\s*\*{0,2}\s*({CHOICE_PATTERN})\b",
    # In Bullet Point
    r"^\s*[*\-]?\s*\*{0,2}\s*(?:{ANSWER_PATTERN})\s*\*{0,2}\s*[:\-]?\s*\*{0,2}\s*({CHOICE_PATTERN})\b",
    # **Q1 Answer:** **c) ...** / **Q1 Answer:** **c)** trailing text
    r"^\s*\*{0,2}\s*q\s*\d+\s*(?:{ANSWER_PATTERN})\s*\*{0,2}\s*[:\-]?\s*\*{0,2}\s*\*{0,2}\s*({CHOICE_PATTERN})\b",
    # Numbered bulk: 1.A, 2.B, 3.C, 4.B, 5.A and optional | and ) delimiters
    r"\b\d+\s*\*{0,2}\s*[\.\):-]\s*\*{0,2}\s*({CHOICE_PATTERN})\s*\)?(?=\s*(?:\||,|$|\s+\d+\s*[\.\):-]))",
    # Adding a space as option:
    r"\b\d+\s*\*{0,2}\s*[-.):\s]\s*\*{0,2}\s*({CHOICE_PATTERN})\s*\)?(?=\s*(?:\||,|$|\s+\d+\s*[-.):\s]))",
    # In Table
    ANSWER_TABLE_ROW,
    # Numbered list with trailing text: 1. **B** (Vertices and edges) [1]
    # Excludes numbered questions containing '?'
    r"^\s*\*{0,2}\d+\s*\*{0,2}\s*[\.\):-]\s*\*{0,2}({CHOICE_PATTERN})\*{0,2}(?=\s+[^?\n]+$)",
    # Question 1 : B
    r"^\s*question\s*\d+.*?({CHOICE_PATTERN})\b",
]


def parse_quiz(
    text: str,
    explanations: bool,
    question_pattern=r"question|bonus|q(?!\p{L})",
    answer_pattern="answer|correct answer|réponse|bonne réponse|r|a",
    choice_pattern=r"\p{L}",
) -> tuple[str, list[dict]]:

    lines = [line.strip() for line in text.split("\n")]

    # -------------------------
    # Parse questions
    # -------------------------

    questions, question_lines = question_parser(lines, question_pattern, choice_pattern)

    # -------------------------{CHOICE_PATTERN}
    # Attempt to Infer Title
    # -------------------------

    title: str = infer_title(lines, question_lines[0])

    # -------------------------
    # Parse answer key (anywhere in the text)
    # -------------------------

    questions = answer_parser(
        text, questions, question_lines, explanations, answer_pattern, choice_pattern
    )

    # Convert paragraphs and markdown tables to HTML per-question (question, options, explanation),
    for q in questions:
        q["question"] = _markdown_to_html(q.get("question", ""))
        q["options"] = [_markdown_to_html(opt) for opt in q.get("options", [])]
        if "explanation" in q:
            q["explanation"] = _markdown_to_html(q["explanation"])

    return title, questions


def question_regex(question_pattern=r"question|bonus|q(?!\p{L})"):
    """
    Build the regex that detects a question and captures its text.

    Both parsers consider a line a new question when this matches, so
    the same question labels apply to either format.

    @returns {regex.Pattern} The compiled pattern; group 3 holds the text
    following the question label.
    """
    return regex.compile(
        (
            r"(?:#{1,6}\s*)?"  # Optional Markdown Header (#)
            r"(?:\*\*)?"  # Optional bold question (**)
            # The Label/Number
            r"(?:(?:{QUESTION_LABELS})\s*([0-9]+)?|([0-9]+)(?=\*{0,2}(?:[\s.:\)\-]|$)))"
            r"\s*[:.\-]?\s*"  # Separator (: . -)
            r"(?:\*\*)?"  # Skip bold end of question, if it exists
            r"(.*?)(?:\*\*)?$"  # actual question text, excluding ** if it exists
        ).replace("{QUESTION_LABELS}", question_pattern),
        regex.IGNORECASE,
    )


def question_parser(
    lines, question_pattern=r"question|bonus|q(?!\p{L})", choice_pattern=r"\p{L}"
) -> tuple[list[dict], list[int]]:
    """
    Formats:
    #Question 1: ...
    #Q 1. ...
    #Q1. ...
    #Question 1 - ...
    #1. ...
    **1. ...***
    1. ...
    Supports bonus question
    Supports if description is on following lines
    """

    question_re = question_regex(question_pattern)

    choice_re = regex.compile(
        (r"^\s*[-*•]?\s*({CHOICE_PATTERN})[\)\.\-]\s*(.+)$").replace(
            "{CHOICE_PATTERN}", choice_pattern
        ),
        regex.IGNORECASE,
    )
    answer_heading_re = regex.compile(
        ANSWER_HEADING.replace("{CHOICE_PATTERN}", choice_pattern)
    )

    questions = []
    question_lines = []
    rejected_questions = []

    current_question = None
    current_question_line = None

    def finish_question():
        if current_question is None:
            return

        current_question["question"] = current_question["question"].rstrip("\n")

        if len(current_question["options"]) >= 2:
            questions.append(current_question)
            question_lines.append(current_question_line)
        else:
            rejected_questions.append(
                f"Line {current_question_line + 1}: "
                f"question has only {len(current_question['options'])} "
                f"option(s) (need >= 2)."
            )

    for line_no, line in enumerate(lines):
        if answer_heading_re.match(line):
            finish_question()
            current_question = None
            continue

        question_match = question_re.match(line) if line else None

        if question_match:
            # Finish the previous question.
            finish_question()

            # Start the new question.
            current_question = {
                "question": question_match.group(3).strip(" :-"),
                "options": [],
                "correct_index": None,
            }

            current_question_line = line_no
            continue

        if current_question is None:
            continue

        choice_match = choice_re.match(line)

        if choice_match:
            value = clean_text(choice_match.group(2))
            current_question["options"].append(value)

            # Fallback only.
            if current_question["correct_index"] is None and "**" in line:
                current_question["correct_index"] = len(current_question["options"]) - 1

            continue

        # Multiline question.
        if not current_question["options"]:
            if current_question["question"]:
                current_question["question"] += "\n"
            current_question["question"] += line

    # Finish the final question.
    finish_question()

    if not questions:
        message = "question_parser_standard: no valid questions were parsed."

        if rejected_questions:
            message += "\n" + "\n".join(f"  - {e}" for e in rejected_questions)

        raise NoQuestionsFound(message)

    _verify_questions(questions)

    return questions, question_lines


def _verify_questions(questions):
    """
    Sanity-check parsed questions and raise ValueError listing every
    problem found, rather than silently returning bad data.
    """
    errors = []

    if not questions:
        raise NoQuestionsFound(
            "question_parser_standard: no questions were parsed from the input."
        )

    for i, question in enumerate(questions, start=1):
        label = f"Question {i}"

        question_text = question.get("question", "")
        if not question_text or not question_text.strip():
            errors.append(f"{label}: empty question text.")

        options = question.get("options", [])
        if len(options) < 2:
            errors.append(f"{label}: only {len(options)} option(s) found (need >= 2).")

        empty_option_idxs = [j for j, opt in enumerate(options) if not opt.strip()]
        if empty_option_idxs:
            errors.append(
                f"{label}: empty option text at index(es) {empty_option_idxs}."
            )

    if errors:
        raise ValueError(
            "question_parser_standard: found "
            f"{len(errors)} issue(s) while verifying parsed questions:\n"
            + "\n".join(f"  - {e}" for e in errors)
        )


def parse_flashcards(
    text: str,
    explanations: bool,
    question_pattern=r"question|bonus|q(?!\p{L})",
    answer_pattern="answer|correct answer|réponse|bonne réponse|réponse correcte|r|a",
    flashcard_format="auto",
) -> tuple[str, list[dict]]:
    """
    Parse a flashcard quiz: questions that hold one answer instead of choices.

    The table format is read first, since a markdown table is the clearer
    signal; a message without one is read from its question labels instead.
    flashcard_format decides which one is read: "auto" reads both in that
    order, while "table" and "question labels" read that part alone.

    Table - questions, answers and explanations in a markdown table:
        | Question | Answer | Explanation |
        | --- | --- | --- |
        | Which planet is the largest? | Jupiter | About 139,820 km |

    Question labels - the answer below each question:
        ## Question 1: Which planet is the largest?

        Jupiter

        Its diameter is about 139,820 km.

    With question labels the answer may carry a label from the
    answer_pattern valve ("A:", "R:", "Réponse:"); without one, the first
    paragraph below the question is the answer. Everything after the
    answer, up to the next question, is the explanation when explanations
    are enabled, as is a table's third column.

    @returns {tuple[str, list[dict]]} The inferred title and the
    questions, each with a single option holding its answer.
    """

    lines = [line.strip() for line in text.split("\n")]

    questions = []
    question_lines = []

    if flashcard_format in ("auto", "table"):
        questions, question_lines = flashcard_table_parser(lines, explanations)

    if not questions and flashcard_format in ("auto", "question labels"):
        questions, question_lines = flashcard_question_parser(
            lines, question_pattern, answer_pattern, explanations
        )

    _verify_flashcards(questions)

    title: str = infer_title(lines, question_lines[0])

    for q in questions:
        q["question"] = _markdown_to_html(q.get("question", ""))
        q["options"] = [_markdown_to_html(opt) for opt in q.get("options", [])]
        if "explanation" in q:
            q["explanation"] = _markdown_to_html(q["explanation"])

    return title, questions


def flashcard_question_parser(
    lines, question_pattern, answer_pattern, explanations
) -> tuple[list[dict], list[int]]:
    """
    Parse the labelled format of a flashcard quiz.

    Each detected question keeps the lines below it until the next
    question; build_flashcard() turns that block into one card.

    @returns {tuple[list[dict], list[int]]} The questions and the line
    number each one starts on.
    """

    question_re = question_regex(question_pattern)
    label_re = answer_label_regex(answer_pattern)

    blocks = []  # (heading text, body lines, starting line)
    heading = None
    body = []
    start_line = None

    for line_no, line in enumerate(lines):
        question_match = question_re.match(line) if line else None

        if question_match:
            if heading is not None:
                blocks.append((heading, body, start_line))

            heading = question_match.group(3).strip(" :-")
            body = []
            start_line = line_no
            continue

        if heading is None:
            continue

        body.append(line)

    if heading is not None:
        blocks.append((heading, body, start_line))

    questions = []
    question_lines = []

    for heading, body, start_line in blocks:
        card = build_flashcard(heading, body, label_re, explanations)

        if card is None:
            continue

        questions.append(card)
        question_lines.append(start_line)

    return questions, question_lines


def answer_label_regex(answer_pattern):
    """
    Build the regex for a line that labels an answer and holds it.

    Only a label followed by a separator counts, so an answer that is
    plain text ("Jupiter") or a choice ("A. Jupiter") is not mistaken
    for one.

    @returns {regex.Pattern} The compiled pattern; group 1 holds the
    answer text.
    """
    return regex.compile(
        (
            r"^\s*\*{0,2}(?:{ANSWER_PATTERN})\b\s*\*{0,2}"  # The label
            r"\s*[:\-=]\s*"  # Separator (: - =)
            r"\*{0,2}\s*(.+?)\s*\*{0,2}$"  # The answer text
        ).replace("{ANSWER_PATTERN}", answer_pattern),
        regex.IGNORECASE,
    )


def build_flashcard(heading, body, label_re, explanations=True):
    """
    Turn one detected question block into a flashcard.

    The question is the label text plus whatever sits above the answer,
    which is either the labelled line or, without one, the first
    paragraph below the question.

    @returns {dict|None} The question, or None when the block holds no
    answer (the verifier reports it when nothing parses at all).
    """

    for i, line in enumerate(body):
        label_match = label_re.match(line)

        if not label_match:
            continue

        answer = clean_text(label_match.group(1))

        if not answer:
            return None

        question = "\n".join([heading, *body[:i]]).strip()

        if not question:
            return None

        card = {
            "question": question,
            "options": [answer],
            "correct_index": 0,
        }

        explanation = "\n".join(body[i + 1 :]).strip()

        if explanations and explanation:
            explanation = clean_text(explanation)

            if explanation:
                card["explanation"] = explanation

        return card

    # Without a label, the question and answer are paragraphs.
    paragraphs = [
        paragraph
        for paragraph in regex.split(r"\n\s*\n", "\n".join(body))
        if paragraph.strip()
    ]

    if heading:
        question = heading
        answer = paragraphs[0] if paragraphs else ""
        rest = paragraphs[1:]
    else:
        question = paragraphs[0] if paragraphs else ""
        answer = paragraphs[1] if len(paragraphs) > 1 else ""
        rest = paragraphs[2:]

    answer = clean_text(answer)

    question = question.strip()

    if not answer or not question:
        return None

    card = {
        "question": question,
        "options": [answer],
        "correct_index": 0,
    }

    if explanations and rest:
        explanation = clean_text("\n\n".join(rest))

        if explanation:
            card["explanation"] = explanation

    return card


def flashcard_table_parser(lines, explanations=True):
    """
    Parse a markdown table as flashcards.

    The first column holds the questions, the second the answers and an
    optional third the explanations. Header and separator rows are
    dropped; a table that holds no card is skipped, so an unrelated table
    above the cards does not hide them.

    @returns {tuple[list[dict], list[int]]} The questions and the line
    the table starts on, which is what infer_title() looks above.
    """

    tables = []
    current = None

    for line_no, line in enumerate(lines):
        if regex.match(r"^\s*\|.*\|\s*$", line):
            if current is None:
                current = (line_no, [])

            current[1].append(line)
            continue

        if current is not None:
            tables.append(current)
            current = None

    if current is not None:
        tables.append(current)

    for start_line, table in tables:
        rows = [split_table_row(line) for line in table]

        # A real table has a separator row under its header.
        separator = next(
            (i for i, row in enumerate(rows) if is_table_separator(row)),
            None,
        )

        if separator is None or separator == 0 or len(rows) <= separator + 1:
            continue

        questions = []

        for row in rows[separator + 1 :]:
            if len(row) < 2:
                continue

            question = row[0].strip()
            answer = clean_text(row[1])

            if not question or not answer:
                continue

            card = {
                "question": question,
                "options": [answer],
                "correct_index": 0,
            }

            if explanations and len(row) > 2:
                explanation = clean_text(row[2])

                if explanation:
                    card["explanation"] = explanation

            questions.append(card)

        if questions:
            # Nothing inside the table is a title: look above it.
            return questions, [start_line]

    return [], []


def split_table_row(line: str) -> list[str]:
    """
    Split one markdown table row into its cells.

    Escaped pipes (\\|) stay inside their cell, as markdown renders them,
    and an empty cell in the middle of the row stays where it is: only the
    pipes delimiting the row are dropped.

    @returns {list[str]} The cell texts, trimmed.
    """

    row = line.strip()

    if row.startswith("|"):
        row = row[1:]

    if row.endswith("|"):
        row = row[:-1]

    cells = regex.split(r"(?<!\\)\|", row)

    return [cell.replace(r"\|", "|").strip() for cell in cells]


def is_table_separator(cells: list[str]) -> bool:
    """
    Whether a table row is the separator under its header ("| --- | :-: |").

    @returns {bool} Whether every cell is a separator cell.
    """

    if not cells:
        return False

    return all(regex.fullmatch(r":?-+:?", cell) for cell in cells)


def _verify_flashcards(questions):
    """
    Sanity-check parsed flashcards and raise ValueError listing every
    problem found, rather than silently returning bad data.
    """
    errors = []

    if not questions:
        raise NoQuestionsFound(
            "flashcard_parser: no flashcards were parsed from the input."
        )

    for i, question in enumerate(questions, start=1):
        label = f"Flashcard {i}"

        question_text = question.get("question", "")
        if not question_text or not question_text.strip():
            errors.append(f"{label}: empty question text.")

        options = question.get("options", [])
        if len(options) != 1 or not options[0].strip():
            errors.append(f"{label}: expected exactly one answer.")

    if errors:
        raise ValueError(
            "flashcard_parser: found "
            f"{len(errors)} issue(s) while verifying parsed flashcards:\n"
            + "\n".join(f"  - {e}" for e in errors)
        )


def flashcards_from_questions(questions: list[dict]) -> list[dict]:
    """
    Show a multiple-choice quiz as flashcards.

    Each card keeps its question and explanation, with the correct choice
    as the single answer.

    @returns {list[dict]} The questions, as flashcards.
    """

    flashcards = []

    for question in questions:
        options = question.get("options", [])
        correct_index = question.get("correct_index")

        if isinstance(correct_index, int) and 0 <= correct_index < len(options):
            answer = options[correct_index]
        else:
            answer = options[0] if options else ""

        card = {
            "question": question.get("question", ""),
            "options": [answer],
            "correct_index": 0,
        }

        if "explanation" in question:
            card["explanation"] = question["explanation"]

        flashcards.append(card)

    return flashcards


def infer_title(lines, before_line):
    """
    Look at lines BEFORE the first detected question (before_line) and pick
    the one that most resembles a title:
      1. markdown heading (# .. / ## .. / etc.)        -> strongest signal
      2/3. quoted phrase or fully-bold line             -> medium signal
      4. fallback: any reasonably-sized plain line       -> weakest signal

    Skips bracket/tag-like lines (e.g. "<details ...>", "[meta]") and blank
    lines; they're never real titles. Among equally-scored candidates,
    prefers the one closest to the question list (titles usually sit
    right before questions start, not buried in earlier chit-chat).
    """
    candidates = lines if before_line is None else lines[:before_line]

    bad_section_patterns = [
        # explicit section markers
        r"^partie\b",
        r"^section\b",
        r"^chapter\b",
        r"^chapitre\b",
        # roman/numbered section headers like "Partie A", "Section 1"
        r"^(part|partie|section|chapter|chapitre)\s+[a-z0-9]+",
        # generic labeled subsections like "A - something", "1 - something"
        r"^[a-z]\s*-\s+",
        r"^\d+\s*-\s+",
        # Sub heading
    ]

    def is_tag_like(s):
        return bool(re.fullmatch(r"[<\[].*[>\]]", s))

    def is_subsection_under_title(lines, i):
        # check previous non-empty line
        j = i - 1
        while j >= 0 and not lines[j].strip():
            j -= 1

        if j < 0:
            return False

        return re.match(r"^#{1,3}\s+", lines[j]) and re.match(r"^#{4,}\s+", lines[i])

    scored = []  # (score, title_text)
    for i, line in enumerate(candidates):
        s = line.strip()
        if not s or is_tag_like(s):
            continue
        if is_subsection_under_title(candidates, i):
            continue
        heading_match = re.match(r"^#{1,6}\s*(.+)$", s)
        if heading_match:
            heading_text = heading_match.group(1).strip(" *_")

            if heading_text and not any(
                re.search(p, heading_text.lower()) for p in bad_section_patterns
            ):
                scored.append((3, heading_text))
                continue

        quote_match = re.search(r'["“]([^"”]{6,80})["”]', s)
        if quote_match:
            quoted = quote_match.group(1).strip(" *_")
            if not any(re.search(p, quoted.lower()) for p in bad_section_patterns):
                scored.append((2, quoted))
                continue

        bold_match = re.fullmatch(r"\*\*(.+)\*\*[:.]?", s)
        if bold_match:
            bold_text = bold_match.group(1).strip(" *_")

            if (
                bold_text
                and len(bold_text) > 5
                and not any(
                    re.search(p, bold_text.lower()) for p in bad_section_patterns
                )
            ):
                scored.append((2, bold_text))
                continue

        clean = re.sub(r"^[#*_`>\s-]+|[#*_`\s]+$", "", s).strip()
        if (
            clean
            and len(clean) > 5
            and not any(re.search(p, clean.lower()) for p in bad_section_patterns)
        ):
            scored.append((1, clean))

    if not scored:
        return "Quiz"

    best_score = max(s[0] for s in scored)
    best = [c for c in scored if c[0] == best_score]
    return best[-1][1]


def answer_parser(
    text: str,
    questions: list[dict],
    question_lines: list[int],
    explanations: bool,
    answer_pattern="answer|correct answer|réponse|bonne réponse|r|a",
    choice_pattern=r"\p{L}",
) -> list[dict]:
    """
    Resolve each question's correct_index and optional explanation.

    Each answer pattern is tried independently. The first pattern that
    produces exactly one valid answer per question is used.

    Explanations are never captured by the answer regex. They are extracted
    as the text between the current answer line and whichever comes first:
      - the next answer line matched by the same pattern
      - the next question line
      - the end of the text
    """

    if len(question_lines) != len(questions):
        raise ValueError(
            f"Question line count ({len(question_lines)}) does not match "
            f"question count ({len(questions)})."
        )

    # Character offset of the beginning of each line.
    line_starts = [0]

    for line in text.splitlines(keepends=True):
        line_starts.append(line_starts[-1] + len(line))

    best_matches = []

    for pattern in ANSWER_PATTERNS:
        clean_pattern = pattern.replace("{ANSWER_PATTERN}", answer_pattern).replace(
            "{CHOICE_PATTERN}", choice_pattern
        )
        answer_matches = list(
            regex.finditer(
                clean_pattern,
                text,
                regex.IGNORECASE | regex.MULTILINE,
            )
        )

        matches = [match.group(1).upper() for match in answer_matches]

        if len(matches) > len(best_matches):
            best_matches = matches

        # This pattern must match exactly one answer per question.
        if len(answer_matches) != len(questions):
            continue

        # Validate that every matched answer exists in its question's
        # options.
        valid = True

        for q, letter in zip(questions, matches):
            correct_index = ord(letter) - ord("A")

            if correct_index < 0 or correct_index >= len(q["options"]):
                valid = False
                break

        if not valid:
            continue

        # Get the line number where each answer starts.
        answer_lines = [text.count("\n", 0, match.start()) for match in answer_matches]

        for i, (q, answer_match, answer_line) in enumerate(
            zip(questions, answer_matches, answer_lines)
        ):
            q["correct_index"] = ord(answer_match.group(1).upper()) - ord("A")

            if not explanations:
                continue

            # The next question always starts at the beginning of its line.
            next_question_line = (
                question_lines[i + 1] if i + 1 < len(question_lines) else None
            )

            next_question_pos = (
                line_starts[next_question_line]
                if next_question_line is not None
                else None
            )

            # The next answer normally starts on its own line, but it might
            # be on the same line as the current answer. Therefore, use the
            # actual character position of the next answer instead of its line.
            next_answer_pos = (
                answer_matches[i + 1].start() if i + 1 < len(answer_matches) else None
            )

            # Find the closest boundary after the current answer.
            possible_end_positions = [
                pos
                for pos in (next_question_pos, next_answer_pos)
                if pos is not None and pos > answer_match.end()
            ]

            if possible_end_positions:
                # Stop immediately before whichever comes first.
                end = min(possible_end_positions)
            else:
                # Nothing follows this answer.
                end = len(text)

            # Start immediately after the current answer.
            start = answer_match.end()

            explanation = text[start:end]
            if pattern == ANSWER_TABLE_ROW:
                explanation = split_table_row(explanation.split("\n", 1)[0])[0]
            elif explanation.strip() in {",", "|"}:
                continue
            else:
                explanation = explanation.removeprefix(")")
                if text[answer_match.start(1) - 2 : answer_match.start(1)] == "**" and (
                    answer_match.end() == answer_match.end(1)
                ):
                    first_line, newline, rest = explanation.partition("\n")
                    explanation = first_line.replace("**", "", 1) + newline + rest
                explanation = re.sub(r"^[^\S\r\n]*—", "", explanation).strip()
            # If this is the last answer in an answer key, don't consume
            # unrelated text after the explanation.
            is_last_answer = i == len(answer_matches) - 1

            if is_last_answer:
                separator = r"\n[ \t]*(?:---[ \t]*(?=\n|$)|#{1,6}[ \t]+)"
                if pattern != ANSWER_HEADING:
                    # Keep multi-paragraph explanations; only stop at a
                    # larger blank gap that separates trailing chatter.
                    separator += r"|\n(?:[ \t]*\n){2,}"
                explanation = re.split(
                    separator,
                    explanation,
                    maxsplit=1,
                )[0].strip()

            if explanation:
                explanation = clean_text(explanation)

                # Only add the explanation if cleanup left actual text.
                if explanation:
                    q["explanation"] = explanation

        return questions

    raise ValueError(
        "Failed to parse quiz:\n"
        "Did the message make a formatting mistake? If not, "
        "consider telling the LLM to use the tool and submitting a bug report.\n"
        f"Questions: {len(questions)}.\n"
        f"Answers found: {len(best_matches)}.\n"
        f"Closest answers: {best_matches}.\n"
    )


# =========================================================
# HELPERS
# =========================================================


def clean_message(text: str, strip_refs: bool, strip_end_brackets: bool):
    """
    Remove thinking blocks and reference links,
    and convert markdown links and embedded images to HTML.
    Code spans and fenced code blocks are protected from processing.
    """

    protected_parts = []

    def protect(match):
        protected_parts.append(match.group(0))
        return f"\ue000{len(protected_parts) - 1}\ue001"

    # Delete reasoning/tool-call blocks entirely (tag + body)
    text = re.sub(
        r'<details\s+type=["\'](?:reasoning|tool_calls)["\'][^<>]*>.*?</details>',
        "",
        text,
        flags=re.DOTALL | re.IGNORECASE,
    )

    # For any remaining <details>, unwrap them.
    text = re.sub(
        r"<summary>.*?</summary>",
        "",
        text,
        flags=re.DOTALL | re.IGNORECASE,
    )
    text = re.sub(
        r"</?details[^<>\n]*>",
        "",
        text,
        flags=re.IGNORECASE,
    )

    # Protect fenced code blocks first.
    text = re.sub(FENCED_CODE, protect, text, flags=re.MULTILINE)

    # Protect inline code spans.
    text = re.sub(INLINE_CODE_LINE, protect, text)

    # Keep display math intact when stripping trailing bracketed hints.
    text = re.sub(BACKSLASH_MATH, protect, text)

    # Remove reference-style link definitions: [id]: url
    if strip_refs:
        text = re.sub(
            r"\s*\[\d+\](?!.*[^\W\d_])",
            "",
            text,
            flags=re.MULTILINE,
        )

    # Remove answer/hint brackets at the end.
    if strip_end_brackets:
        text = re.sub(
            r"\s*\[[^\]]*\](?=[^\W\d_]*$)",
            "",
            text,
            flags=re.MULTILINE,
        )

    # Convert Markdown images to HTML images.
    text = re.sub(
        r"!\[([^\]]*)\]\(([^)\s]+)\)",
        r'<img src="\2" alt="\1">',
        text,
    )

    # Convert Markdown links to HTML links.
    text = re.sub(
        r"\[([^\]]+)\]\(([^)\s]+)\)",
        r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>',
        text,
    )

    # Restore protected code.
    text = re.sub(
        r"\uE000(\d+)\uE001",
        lambda m: protected_parts[int(m.group(1))],
        text,
    )

    return text.strip().replace("\r", "")


def clean_text(text: str) -> str:
    text = re.sub(r"(?:^|\n[ \t]*\n)[ \t]*---$", "", text.strip()).rstrip()
    if not text.startswith("*"):
        return text

    # Check leading asterisks on the first line so emphasis on later lines
    # cannot be mistaken for a closing marker.
    first_line = re.split(r"[\r\n]", text, maxsplit=1)[0]

    # Keep a lone "*" as-is. Whitespace after "*" can start a Markdown list item.
    if first_line == "*" or first_line[1].isspace():
        return text

    unescaped = re.sub(r"\\.", "x", first_line)
    if unescaped.endswith("\\"):
        return text

    stars = unescaped.count("*")
    if stars == 1:
        return text[1:]

    marker = "**" if first_line.startswith("**") else "*"
    if first_line == text and stars == 2 * len(marker) and unescaped.endswith(marker):
        inner = text[len(marker) : -len(marker)]
        if inner and inner == inner.strip():
            return inner

    return text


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
