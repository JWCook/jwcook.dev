"""Script to download YouTube and Twitch profile pics.
This allows serving smaller compressed images along with the site, to limit external requests.

Usage: `just profile-pics` (or `uv run python -m src.dl_profile_pics`)
"""

import re
from collections.abc import Iterator
from logging import basicConfig, getLogger
from pathlib import Path

from bs4 import BeautifulSoup

from . import CACHE_DIR, ICON_DIR, ROOT_DIR, get_session
from .dither import dither

logger = getLogger(__name__)

LINKS_PAGE = ROOT_DIR / 'pages' / 'links.md'
CHANNEL_URL_TEMPLATES = {
    'yt': 'https://www.youtube.com/@{}',
    'tw': 'https://www.twitch.tv/{}',
}


def dl_profile_pic(channel_url: str, channel_name: str) -> Path | None:
    """Download the profile pic (from the og:image tag) of a channel page"""
    logger.debug(f'Finding image for {channel_name}')
    session = get_session()
    response = session.get(channel_url)
    response.raise_for_status()
    soup = BeautifulSoup(response.content, 'html.parser')
    og_image = soup.find('meta', {'property': 'og:image'})
    if not og_image:
        logger.error(f'Could not find image for {channel_name}')
        return None

    image_response = session.get(og_image['content'])
    image_response.raise_for_status()

    CACHE_DIR.mkdir(exist_ok=True, parents=True)
    out_file = CACHE_DIR / f'{channel_name.lower()}.jpg'
    out_file.write_bytes(image_response.content)
    logger.info(f'Downloaded image for {channel_name} to: {out_file}')
    return out_file


def get_channels() -> Iterator[tuple[str, str]]:
    """Given a Markdown file containing YouTube and Twitch channel links, get all channel URLs
    and names
    """
    for line in LINKS_PAGE.read_text().splitlines():
        # Look for both explicit YouTube links and yt-channel/tw-channel directive options
        if match := re.search(r'\(https://www.youtube.com/@(.+?)\)', line):
            yield CHANNEL_URL_TEMPLATES['yt'].format(match.group(1)), match.group(1)
        elif match := re.search(r':(yt|tw)-channel:\s+(\S+)', line):
            channel_type, channel_name = match.groups()
            yield CHANNEL_URL_TEMPLATES[channel_type].format(channel_name), channel_name


if __name__ == '__main__':
    basicConfig(level='INFO')
    for channel_url, channel_name in get_channels():
        if path := dl_profile_pic(channel_url, channel_name):
            dither(path, ICON_DIR, colors=32, width=128)
