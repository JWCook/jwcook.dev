"""Script to download favicons for links on the blogroll page.

Usage: `just favicons` (or `uv run python -m src.dl_favicons`)
"""

import re
from collections.abc import Iterator
from logging import basicConfig, getLogger
from pathlib import Path
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
from requests import RequestException, Response

from . import ICON_DIR, ROOT_DIR, get_session

logger = getLogger(__name__)
BLOGROLL_PAGE = ROOT_DIR / 'pages' / 'blogroll.md'

# Map image MIME subtypes to file extensions, where they differ
MIME_SUBTYPE_EXTENSIONS = {
    'jpeg': 'jpg',
    'svg+xml': 'svg',
    'vnd.microsoft.icon': 'ico',
    'x-icon': 'ico',
}


def find_favicon(url: str) -> Path | None:
    """Find a previously downloaded favicon for a given URL, with any file extension"""
    matches = sorted(ICON_DIR.glob(f'{_get_base_name(url)}.*'))
    return matches[0] if matches else None


def download_favicon(url: str) -> Path | None:
    """Download the favicon for a given URL. If it's unreachable, look for a cached version."""
    try:
        if out_file := _download_favicon(url):
            return out_file
    except RequestException as e:
        logger.info(e)

    if out_file := find_favicon(url):
        logger.info(f'Found existing favicon for {url}: {out_file}')
        return out_file
    logger.warning(f'Could not find favicon for {url}')
    return None


def _download_favicon(url: str) -> Path | None:
    """Download the favicon for a given URL"""
    logger.info(f'Finding favicon for {url}')
    session = get_session()
    response = session.get(url)
    response.raise_for_status()
    soup = BeautifulSoup(response.content, 'html.parser')

    # Get favicon URL
    if (favicon := soup.find('link', rel='icon')) is None:
        favicon = soup.find('link', rel='shortcut icon')
    if not favicon or not (favicon_href := favicon.get('href')):
        return None

    # Resolve relative and protocol-relative URLs against the page URL (after any redirects)
    favicon_url = urljoin(response.url, favicon_href)
    response = session.get(favicon_url)
    response.raise_for_status()

    out_file = ICON_DIR / _get_filename(url, response)
    out_file.write_bytes(response.content)
    logger.info(f'Favicon for {url} downloaded to {out_file}')
    return out_file


def _get_base_name(url: str) -> str:
    """Get a base filename from a site URL"""
    return urlparse(url).netloc.removeprefix('www.')


def _get_filename(parent_url: str, response: Response) -> str:
    """Get base filename from original site URL, and extension from response headers"""
    base_name = _get_base_name(parent_url)

    if (content_disposition := response.headers.get('content-disposition')) and (
        match := re.match(r'.*filename="(.+?)".*', content_disposition)
    ):
        file_ext = match.group(1).split('.')[-1]
    elif content_type := response.headers.get('content-type'):
        # Strip parameters (e.g., 'image/png; charset=...') and the 'image/' prefix
        mime_subtype = content_type.split(';')[0].strip().split('/')[-1]
        file_ext = MIME_SUBTYPE_EXTENSIONS.get(mime_subtype, mime_subtype)
    else:
        file_ext = 'png'
    return f'{base_name}.{file_ext}'


def get_links() -> Iterator[str]:
    """Get site URLs from a Markdown document, from either Markdown links or card `:link:` options"""
    for line in BLOGROLL_PAGE.read_text().splitlines():
        if match := re.search(r'\]\((https?://.+?)\)', line) or re.search(
            r'^:link:\s+(https?://\S+)', line
        ):
            yield match.group(1)


if __name__ == '__main__':
    basicConfig(level='INFO')
    for link in sorted(set(get_links())):
        download_favicon(link)
