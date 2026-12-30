"""Sphinx extension that extends sphinx-design grid-item-card directive with additional options
and defaults
"""

from docutils.nodes import Node
from docutils.parsers.rst import directives
from sphinx.application import Sphinx
from sphinx.util import logging
from sphinx_design.grids import GridItemCardDirective

from . import ICON_DIR, ROOT_DIR
from .dl_favicons import find_favicon

# Image paths are relative to the pages dir
ICON_URI_DIR = '../assets/images/icons'
DEFAULT_FAVICON = f'{ICON_URI_DIR}/default_favicon.png'

logger = logging.getLogger(__name__)


class ProfileCardDirective(GridItemCardDirective):
    """Card item with a 128px profile pic. Images are downloaded by `just profile-pics`."""

    option_spec = {
        'yt-channel': directives.unchanged,
        'tw-channel': directives.unchanged,
        **GridItemCardDirective.option_spec,
    }

    def run(self) -> list[Node]:
        self.options.setdefault('class-img-top', ['md-profile'])
        self.options.setdefault('class-title', ['md-secondary'])
        if yt_channel := self.options.pop('yt-channel', None):
            self._set_channel_options(f'https://youtube.com/@{yt_channel}', yt_channel)
        if tw_channel := self.options.pop('tw-channel', None):
            self._set_channel_options(f'https://twitch.tv/{tw_channel}', tw_channel)
        return super().run()

    def _set_channel_options(self, link: str, channel_name: str) -> None:
        image_name = f'{channel_name.lower()}.png'
        if not (ICON_DIR / image_name).exists():
            logger.warning(
                f'Missing profile pic for {channel_name}; run `just profile-pics`',
                location=self.get_location(),
            )
        self.options.setdefault('link', link)
        self.options.setdefault('img-top', f'{ICON_URI_DIR}/{image_name}')


class FaviconCardDirective(GridItemCardDirective):
    """Card item with a 40px favicon. Favicons are downloaded by `just favicons`."""

    def run(self) -> list[Node]:
        self.options.setdefault('class-img-top', ['md-favicon'])
        self.options.setdefault('class-title', ['md-secondary'])
        if url := self.options.get('link'):
            if favicon_path := find_favicon(url):
                favicon_uri = f'../{favicon_path.relative_to(ROOT_DIR)}'
            else:
                logger.warning(
                    f'Missing favicon for {url}; run `just favicons`',
                    location=self.get_location(),
                )
                favicon_uri = DEFAULT_FAVICON
            self.options.setdefault('img-top', favicon_uri)
        return super().run()


def setup(app: Sphinx) -> None:
    app.add_directive('profile-card', ProfileCardDirective)
    app.add_directive('favicon-card', FaviconCardDirective)
