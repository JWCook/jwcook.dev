"""
Tiny sphinx extension that formats HTML output. Requires `tidy` to be installed.
Reference:
* https://countergram.github.io/pytidylib
* https://www.html-tidy.org/documentation
* https://api.html-tidy.org/tidy/quickref_5.8.0.html

Note: tidying adds about 10-20% to HTML file size.

Config example in `conf.py`:
```python
extensions = ['sphinx-tidy']
tidy_options = {'wrap': 80}
```
"""

from sphinx.application import Sphinx
from sphinx.util import logging
from tidylib.tidy import BASE_OPTIONS, tidy_document

TIDY_OPTIONS = {
    'drop-empty-elements': False,
    **BASE_OPTIONS,
}
logger = logging.getLogger(__name__)


def setup(app: Sphinx) -> None:
    app.add_config_value('tidy_options', {}, 'html')
    app.connect('build-finished', tidy_html)


def tidy_html(app: Sphinx, exception: Exception | None) -> None:
    """Tidy all HTML files in the output directory, if the build succeeded"""
    if exception is not None:
        return
    options = _merge_options(app)
    for html_file in app.outdir.rglob('*.html'):
        logger.debug(f'Tidying {html_file}')
        html, errors = tidy_document(html_file.read_text(), options=options)
        if errors:
            logger.debug(f'Tidy errors for {html_file}: {errors}')
        html_file.write_text(html)


def _merge_options(app: Sphinx) -> dict:
    """Merge default and user-defined options. Allow `True`/`False` values instead of 1/0."""
    options = {**TIDY_OPTIONS, **app.config.tidy_options}
    for k, v in options.items():
        if v is True:
            options[k] = 1
        elif v is False:
            options[k] = 0
    logger.debug(f'Tidying with options: {options}')
    return options
