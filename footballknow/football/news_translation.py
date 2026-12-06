"""Title translations cached by exact source title; original reporting is retained."""
import hashlib
import re

from .files import STATE, read_json

def translate_titles(articles, catalogue, league):
    path = STATE / 'news-translations' / f'{league}.json'
    try:
        cached = read_json(path) if path.exists() else {}
    except (OSError, ValueError):
        cached = {}
    key = lambda a: hashlib.sha256(a['title'].encode()).hexdigest()
    complete = True
    for article in articles:
        title = article.get('titleZh') or cached.get(key(article))
        if title:
            article['titleZh'] = title
            article.setdefault('translation', '已收录中文标题，附原文链接')
        elif not re.search(r'[㐀-鿿]', article['title']):
            complete = False
    return 'ready' if complete else 'pending'
