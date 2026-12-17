"""A small, safe Markdown to HTML converter for embedding design documents in the page.

It covers what design documents use: headings, paragraphs, lists (nested, with checkboxes),
tables, fenced code, block quotes, rules, links, images, bold, italic and inline code.
All text is escaped; only the tags produced here reach the page.
"""
from __future__ import annotations

import base64
import os
import re
from html import escape

SAFE_LINK = re.compile(r"^(https?://|mailto:|#)", re.I)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"<[^>]+>", "", text).lower()).strip("-")


class Renderer:
    def __init__(self, base_dir: str = ".", doc_keys: dict | None = None, prefix: str = ""):
        self.base_dir, self.doc_keys, self.prefix = base_dir, doc_keys or {}, prefix
        self.headings = []

    # ---- inline
    def _image(self, alt: str, src: str) -> str:
        path = os.path.normpath(os.path.join(self.base_dir, src))
        if not SAFE_LINK.match(src) and os.path.isfile(path) and os.path.getsize(path) < 1_500_000:
            ext = os.path.splitext(path)[1].lower()
            mime = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}.get(ext)
            if mime:
                with open(path, "rb") as fh:
                    data = base64.b64encode(fh.read()).decode("ascii")
                return f'<img alt="{escape(alt)}" src="data:{mime};base64,{data}">'
        if src.lower().startswith("https://"):
            return f'<img alt="{escape(alt)}" src="{escape(src)}" loading="lazy">'
        return f'<span class="missing-img">[{escape(alt or src)}]</span>'

    def _link(self, label_html: str, href: str) -> str:
        if SAFE_LINK.match(href):
            ext = ' target="_blank" rel="noopener"' if href.lower().startswith("http") else ""
            return f'<a href="{escape(href)}"{ext}>{label_html}</a>'
        if re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I):
            return label_html  # any other scheme (javascript:, data:, file:) is dropped; only the text remains
        target = os.path.normpath(os.path.join(self.base_dir, href.split("#")[0]))
        key = self.doc_keys.get(target)
        if key:
            return f'<a href="#doc={escape(key)}" data-doc="{escape(key)}">{label_html}</a>'
        return f'<span class="file-ref" title="{escape(href)}">{label_html}</span>'

    def inline(self, text: str) -> str:
        stash = []

        def keep(html: str) -> str:
            stash.append(html)
            return f"\x00{len(stash) - 1}\x00"
        text = re.sub(r"`([^`]+)`", lambda m: keep(f"<code>{escape(m.group(1))}</code>"), text)
        text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", lambda m: keep(self._image(m.group(1), m.group(2))), text)
        text = escape(text, quote=False)
        text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: keep(self._link(self._emph(m.group(1)), m.group(2).replace("&amp;", "&"))), text)
        text = self._emph(text)
        return re.sub(r"\x00(\d+)\x00", lambda m: stash[int(m.group(1))], text)

    @staticmethod
    def _emph(text: str) -> str:
        text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
        text = re.sub(r"(?<![\w*])\*([^*\s][^*]*)\*(?![\w*])", r"<em>\1</em>", text)
        return re.sub(r"(?<![\w_])_([^_\s][^_]*)_(?![\w_])", r"<em>\1</em>", text)

    # ---- blocks
    def render(self, text: str) -> str:
        text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
        lines = text.splitlines()
        out, i, para = [], 0, []

        def flush():
            if para:
                out.append("<p>" + self.inline(" ".join(para)) + "</p>")
                para.clear()
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()
            if stripped.startswith("```"):
                flush()
                lang = stripped[3:].strip()
                body, i = [], i + 1
                while i < len(lines) and not lines[i].strip().startswith("```"):
                    body.append(lines[i])
                    i += 1
                note = '<p class="code-note">Diagram source. The interactive version is in the other tabs.</p>' if lang == "mermaid" else ""
                out.append(f'{note}<pre class="code lang-{escape(lang or "text")}"><code>{escape(chr(10).join(body))}</code></pre>')
            elif re.match(r"^#{1,6}\s", stripped):
                flush()
                level = len(stripped) - len(stripped.lstrip("#"))
                html = self.inline(stripped[level:].strip())
                anchor = self.prefix + _slug(html)
                self.headings.append((level, re.sub(r"<[^>]+>", "", html), anchor))
                out.append(f'<h{level} id="{anchor}">{html}</h{level}>')
            elif re.match(r"^(-{3,}|\*{3,}|_{3,})$", stripped):
                flush()
                out.append("<hr>")
            elif stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
                flush()
                head = [c.strip() for c in stripped.strip("|").split("|")]
                rows, i = [], i + 2
                while i < len(lines) and lines[i].strip().startswith("|"):
                    rows.append([c.strip() for c in re.split(r"(?<!\\)\|", lines[i].strip().strip("|"))])
                    i += 1
                i -= 1
                thead = "".join(f"<th>{self.inline(c)}</th>" for c in head) if any(head) else ""
                body = "".join("<tr>" + "".join(f"<td>{self.inline(c)}</td>" for c in row) + "</tr>" for row in rows)
                out.append(f'<div class="table-wrap"><table>{("<thead><tr>" + thead + "</tr></thead>") if thead else ""}<tbody>{body}</tbody></table></div>')
            elif stripped.startswith(">"):
                flush()
                quote = []
                while i < len(lines) and lines[i].strip().startswith(">"):
                    quote.append(re.sub(r"^\s*>\s?", "", lines[i]))
                    i += 1
                i -= 1
                out.append("<blockquote>" + self.render("\n".join(quote)) + "</blockquote>")
            elif re.match(r"^\s*([-*+]|\d+[.)])\s+", line):
                flush()
                block = []
                while i < len(lines) and (re.match(r"^\s*([-*+]|\d+[.)])\s+", lines[i]) or (lines[i].startswith("  ") and lines[i].strip())):
                    block.append(lines[i])
                    i += 1
                i -= 1
                out.append(self._list(block))
            elif not stripped:
                flush()
            else:
                para.append(stripped)
            i += 1
        flush()
        return "\n".join(out)

    def _list(self, block: list) -> str:
        items, base = [], len(block[0]) - len(block[0].lstrip())
        for line in block:
            indent = len(line) - len(line.lstrip())
            m = re.match(r"^\s*([-*+]|\d+[.)])\s+(.*)$", line)
            if m and indent <= base + 1:
                items.append({"ordered": m.group(1)[0].isdigit(), "text": m.group(2), "children": []})
            elif items:
                items[-1]["children"].append(line)
        tag = "ol" if items and items[0]["ordered"] else "ul"
        html = []
        for item in items:
            text, cls = item["text"], ""
            box = re.match(r"^\[([ xX])\]\s*(.*)$", text)
            if box:
                done = box.group(1) != " "
                cls = ' class="task"'
                text = f'<span class="box{" done" if done else ""}" aria-hidden="true"></span>' + ("\x01" + box.group(2))
            body = self.inline(text.replace("\x01", "")) if not box else text.split("\x01")[0] + self.inline(text.split("\x01")[1])
            nested = [c for c in item["children"] if re.match(r"^\s*([-*+]|\d+[.)])\s+", c)]
            extra = " ".join(c.strip() for c in item["children"] if c not in nested)
            if extra:
                body += " " + self.inline(extra)
            html.append(f"<li{cls}>{body}{self._list(nested) if nested else ''}</li>")
        return f"<{tag}>{''.join(html)}</{tag}>"


def render_file(path: str, doc_keys: dict | None = None, prefix: str = "") -> tuple:
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    renderer = Renderer(os.path.dirname(os.path.abspath(path)), doc_keys, prefix)
    html = renderer.render(text)
    return html, renderer.headings, text
