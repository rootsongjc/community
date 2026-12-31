"""Convert a fresh default Hugo build to an independent file:// tree."""
from pathlib import Path
from urllib.parse import urlsplit
import os
import re
import shutil
import sys

src, dest = (Path(s).resolve() for s in sys.argv[1:])
if dest.exists() or dest.is_relative_to(src):
    raise ValueError("Use a new sibling directory")
if any((src/name).exists() for name in ('stickers', 'llms.txt', 'sitemap.xml', 'index.xml')):
    raise ValueError("Use the default private build")
# A stray table or editorial file beside a valid site must not be copied.
assets = re.compile(
    r'(?:index|404)\.html|robots\.txt|(?:join|about|notes|partners)/index\.html|'
    r'(?:fields|harvest|themes)(?:/[\w-]+)?/index\.html|issues/001-orca/index\.html|'
    r'site-bundle\.min\.[0-9a-f]+\.css|navigation\.min\.[0-9a-f]+\.js|'
    r'brand/(?:(?:16|32|180|share|orca)\.png|(?:mark|mark-dark|water)\.svg)|'
    r'projects/orca\.png|'
    r'mascots/(?:juju-about-sit|gaga-about-doorway|juju-work|gaga-think)-v1(?:_hu_[0-9a-f]+)?\.webp'
)
if not (src/'index.html').is_file() or 'Disallow: /' not in (src/'robots.txt').read_text().splitlines():
    raise ValueError("Expected a complete default build")
for file in src.rglob('*'):
    if file.is_symlink():
        raise ValueError("No links in the input tree")
    if file.is_dir():
        continue
    if not assets.fullmatch(file.relative_to(src).as_posix()):
        raise ValueError("Unexpected file in build")
    if file.suffix=='.html':
        text=file.read_text()
        if any(tag in text for tag in ('a7s.ai','googletagmanager','data-draft','/share/base/form/','<form')):
            raise ValueError("Refusing analytics, form or draft build")
        if 'noindex,nofollow,noarchive' not in text:
            raise ValueError("Expected a private page")
        if 'feishu.cn' in text.replace('https://jimmysong.feishu.cn/wiki/WwnWwOvfwiMNv8knCEEc5uVZn5c',''):
            raise ValueError("Unreviewed knowledge link")
shutil.copytree(src, dest)
for page in dest.rglob('*.html'):
    def relative(match):
        raw = match[2]
        url = urlsplit(raw)
        target = dest / url.path[1:]
        if target.is_dir():
            target /= 'index.html'
        if not target.resolve().is_relative_to(dest) or not target.is_file():
            raise ValueError(raw)
        return match[1] + os.path.relpath(target, page.parent) + raw[len(url.path):]
    page.write_text(re.sub(r'((?:href|src)="|; url=)(/[^"]*)', relative, page.read_text()))
