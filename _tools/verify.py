"""Check the public Pages site with the standard library. No credentials needed."""
import json
import os
import re
import time
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import urlopen
from xml.etree import ElementTree

SITE = 'https://musesight.github.io/technical-tutorials/'
SOURCE = 'https://github.com/MuseSight/technical-tutorials/blob/main/'
REVISION = os.getenv('GITHUB_SHA', '')
ROOT = Path(__file__).resolve().parents[1]


class Page(HTMLParser):
    def __init__(self, url):
        super().__init__()
        self.links, self.meta, self.canonicals = set(), {}, []
        self.ld = self.title = self.tag = ''
        self.feed(fetch(url + ('?v=' + REVISION if REVISION else '')).decode('utf-8'))
        self.close()
        if REVISION and self.meta.get('site-revision') != REVISION:
            raise ValueError(f'Waiting for {REVISION[:10]} at {url}')
        if self.canonicals != [url] or not self.meta.get('description'):
            raise ValueError(f'Check canonical or description: {url}')

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'a' and a.get('href'):
            self.links.add(urljoin(SITE, a['href']))
        if tag == 'link' and a.get('rel') == 'canonical':
            self.canonicals.append(a['href'])
        if tag == 'meta':
            self.meta[a.get('name', a.get('property'))] = a.get('content')
        if tag == 'script' and a.get('type') == 'application/ld+json':
            self.tag = 'json'
        if tag == 'h1':
            self.tag = 'h1'

    def handle_endtag(self, tag):
        if tag in ('h1', 'script'):
            self.tag = ''

    def handle_data(self, text):
        if self.tag == 'json':
            self.ld += text
        elif self.tag == 'h1':
            self.title += text


def fetch(url):
    with urlopen(url, timeout=20) as response:
        if response.status != 200:
            raise ValueError(f'HTTP {response.status} at {url}')
        return response.read()


def check():
    home = Page(SITE)
    topics = Page(SITE + 'topics.html')
    sitemap = ElementTree.fromstring(fetch(SITE + 'sitemap.xml?v=' + REVISION))
    locations = {loc.text for loc in sitemap.findall('.//{*}loc')}
    if not {SITE, SITE + 'topics.html'} <= locations:
        raise ValueError('Missing site index in sitemap')
    rows = ['## Published tutorials', '']
    for path in sorted(ROOT.glob('*.md')):
        if path.name in ('README.md', 'index.md'):
            continue
        if not re.fullmatch(r'[a-z0-9-]+\.md', path.name):
            raise ValueError(f'Use a lowercase hyphenated slug: {path.name}')
        url = SITE + path.stem + '.html'
        source = SOURCE + path.name
        if url not in locations or not {url, source} <= home.links & topics.links:
            raise ValueError(f'Missing from index, topics or sitemap: {url}')
        article = Page(url)
        schema = json.loads(article.ld)
        if not (schema['@type'] == 'Article' and schema['url'] == url
                and schema['headline'] == article.title.strip()
                and schema['description'] == article.meta['description']
                and schema['author']['name'] == article.meta['author']
                and schema['articleSection'] and source in article.links):
            raise ValueError(f'Article metadata mismatch: {url}')
        datetime.fromisoformat(schema['datePublished'].replace('Z', '+00:00'))
        rows.append(f'- [{path.stem}]({url}) · [Markdown]({source})')
    if len(rows) == 2:
        raise ValueError('No tutorial files found')
    return '\n'.join(rows)


if __name__ == '__main__':
    for attempt in range(16):
        try:
            report = check()
            break
        except (OSError, ValueError, KeyError, ElementTree.ParseError) as error:
            if attempt == 15:
                raise
            print(f'Waiting for the published site: {error}', flush=True)
            time.sleep(15)
    print(report)
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as file:
            print(report, file=file)
