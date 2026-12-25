from __future__ import annotations
import re


REGISTER_REL = "open-decisions.md"


_HEADING_RE = re.compile(r"^##\s+(.+?)\s*$")


_DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")


_URL_RE = re.compile(
    r"https://github\.com/([^/\s]+)/([^/\s]+)/"
    r"(issues|pull)/(\d+)(?:#issuecomment-(\d+))?"
)


_FILE_CITE_RE = re.compile(r"file:(\S+)")


_FILE_SPAN_RE = re.compile(r"^(.*?)#L(\d+)(?:-L(\d+))?$")


_FULL_REF_RE = re.compile(r"\b([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)#(\d+)\b")


_BARE_REF_RE = re.compile(r"(?<![\w/#])#(\d+)\b")


_COMMENT_ID_RE = re.compile(r"\(comment\s+(\d{6,})\)")


_QUOTE_RE = re.compile(r'"([^"]{3,})"|“([^”]{3,})”')


_CROSS_REF_RE = re.compile(r"\bsee (?:the )?Decided (\d{4}-\d{2}-\d{2})", re.I)


_ENTRY_START_RE = re.compile(r"^(?:-\s|\d+\.\s|DECIDED\b|RESOLVED\b)")


_ISSUE_ARG_RE = re.compile(r"^([^/\s]+)/([^/\s#]+)#(\d+)$")
