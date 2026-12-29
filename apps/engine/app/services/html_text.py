import html as html_lib
import re

from bs4 import BeautifulSoup, Comment


def html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")

    for comment in soup.find_all(string=lambda value: isinstance(value, Comment)):
        comment.extract()
    for tag in soup.find_all(["script", "style", "noscript"]):
        tag.decompose()

    text = soup.get_text(separator=" ")
    return re.sub(r"\s+", " ", text).strip()


def count_words(text: str) -> int:
    decoded = html_lib.unescape(text)
    collapsed = re.sub(r"\s+", " ", decoded).strip()
    if not collapsed:
        return 0
    return len(collapsed.split(" "))
