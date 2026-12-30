"""Card HTML layout wrapper with bounded LRU cache and duplicate-id stripping."""

import re
from collections import OrderedDict

_STYLE_RE = re.compile(r"<style\b[^>]*>.*?</style>", re.IGNORECASE | re.DOTALL)
_SCRIPT_RE = re.compile(r"<script\b[^>]*>.*?</script>", re.IGNORECASE | re.DOTALL)
_HR_ANSWER_RE = re.compile(r"<hr\s+[^>]*id\s*=\s*[\"']?answer[\"']?[^>]*/?>", re.IGNORECASE)
_ALREADY_WRAPPED_RE = re.compile(
    r'class\s*=\s*["\'][^"\']*\b(?:takto-wrap|stack-wrap|flip-scene|sch-wrap)\b',
    re.IGNORECASE,
)
_OPEN_TAG_RE = re.compile(r"<([a-zA-Z][a-zA-Z0-9-]*)(\s[^<>]*?)?>")
_DUP_ATTR_RE = re.compile(
    r"""\s+(?:id|name|for|onclick|onchange|oninput|onkeyup|onkeydown)\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)""",
    re.IGNORECASE,
)
_AUTOFOCUS_RE = re.compile(r"""\s+autofocus(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+))?""", re.IGNORECASE)


def _split_styles(html):
    styles = "\n".join(_STYLE_RE.findall(html))
    body = _STYLE_RE.sub("", html)
    return styles, body


def make_inert_html(html):
    """Strip scripts, id/name/for/event attrs, and autofocus from secondary question copies."""
    cleaned = _SCRIPT_RE.sub("", html or "")

    def _clean_tag(match):
        tag_name = match.group(1)
        attrs = match.group(2)
        if not attrs:
            return match.group(0)
        attrs = _DUP_ATTR_RE.sub("", attrs)
        attrs = _AUTOFOCUS_RE.sub("", attrs)
        return f"<{tag_name}{attrs}>"

    return _OPEN_TAG_RE.sub(_clean_tag, cleaned)


class CardWrapper:
    def __init__(self, max_entries=64):
        self._max_entries = max_entries
        self._cache = OrderedDict()

    def clear(self):
        self._cache.clear()

    def _remember(self, card_id, html):
        if card_id in self._cache:
            self._cache.move_to_end(card_id)
        self._cache[card_id] = html
        while len(self._cache) > self._max_entries:
            self._cache.popitem(last=False)

    def wrap(self, text, card_id, kind, mode, prompt_back=True):
        if kind not in ("reviewQuestion", "reviewAnswer", "previewQuestion", "previewAnswer"):
            return text
        if mode == "template":
            return text
        if _ALREADY_WRAPPED_RE.search(text or ""):
            return text

        styles, body = _split_styles(text or "")
        is_q = kind.endswith("Question")

        if is_q:
            self._remember(card_id, body)
            if mode == "stacked":
                wrapped = (
                    '<div class="takto-wrap tkt-stacked">'
                    f'<div class="tkt-panel tkt-q"><div class="tkt-label">DOMANDA</div>'
                    f'<div class="tkt-content">{body}</div></div></div>'
                )
            elif mode == "flip3d":
                wrapped = (
                    '<div class="takto-wrap tkt-flip-scene"><div class="tkt-flip-card">'
                    '<div class="tkt-flip-face tkt-face-front">'
                    '<div class="tkt-card-head"><span class="tkt-label">DOMANDA</span></div>'
                    f'<div class="tkt-content tkt-center-text">{body}</div>'
                    '</div></div></div>'
                )
            else:
                wrapped = (
                    '<div class="takto-wrap tkt-flat">'
                    '<div class="tkt-label">DOMANDA</div>'
                    f'<div class="tkt-content tkt-center-text">{body}</div></div>'
                )
            return f"{styles}\n{wrapped}"

        parts = _HR_ANSWER_RE.split(body, maxsplit=1)
        has_split = len(parts) == 2
        if has_split:
            q_inert = make_inert_html(parts[0])
            a_part = parts[1]
        else:
            q_inert = make_inert_html(self._cache.get(card_id, ""))
            a_part = body

        if mode == "stacked":
            q_block = (
                f'<div class="tkt-panel tkt-q is-dim"><div class="tkt-label">DOMANDA</div>'
                f'<div class="tkt-content">{q_inert}</div></div>'
                if has_split and q_inert.strip()
                else ""
            )
            wrapped = (
                '<div class="takto-wrap tkt-stacked">'
                f'{q_block}<div class="tkt-panel tkt-a"><div class="tkt-label">RISPOSTA</div>'
                f'<div class="tkt-content">{a_part}</div></div></div>'
            )
        elif mode == "flip3d":
            reminder = (
                f'<div class="tkt-prompt-reminder">{q_inert}</div>'
                if (prompt_back and q_inert.strip())
                else ""
            )
            front_face = q_inert if q_inert.strip() else "<em>Domanda</em>"
            wrapped = (
                '<div class="takto-wrap tkt-flip-scene">'
                '<div class="tkt-flip-card is-back" id="taktoFlipCard">'
                '<div class="tkt-flip-face tkt-face-front">'
                '<div class="tkt-card-head"><span class="tkt-label">DOMANDA</span>'
                '<button class="tkt-flip-btn" type="button" onclick="window.__taktoToggleFlip(event)">Risposta ↻</button></div>'
                f'<div class="tkt-content tkt-center-text">{front_face}</div></div>'
                '<div class="tkt-flip-face tkt-face-back">'
                '<div class="tkt-card-head"><span class="tkt-label">RISPOSTA</span>'
                '<button class="tkt-flip-btn" type="button" onclick="window.__taktoToggleFlip(event)">Domanda ↺</button></div>'
                f'{reminder}<div class="tkt-content">{a_part}</div></div></div></div>'
            )
        else:
            q_block = (
                '<div class="tkt-label">DOMANDA</div>'
                f'<div class="tkt-content tkt-flat-q">{q_inert}</div><hr class="tkt-divider">'
                if has_split and q_inert.strip()
                else ""
            )
            wrapped = (
                '<div class="takto-wrap tkt-flat">'
                f'{q_block}<div class="tkt-label">RISPOSTA</div>'
                f'<div class="tkt-content tkt-a-body">{a_part}</div></div>'
            )
        return f"{styles}\n{wrapped}"
