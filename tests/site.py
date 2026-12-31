#!/usr/bin/env python3
"""Exercise Hugo builds and distribution boundaries in an isolated copy."""
from html.parser import HTMLParser
import json
import tempfile
import sys
import re
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://community.jimmysong.io/'
KNOWLEDGE = 'https://jimmysong.feishu.cn/wiki/WwnWwOvfwiMNv8knCEEc5uVZn5c'
REPOSITORY = 'https://github.com/rootsongjc/community'
SLOGAN = '引活水，聚同好，见新知。'
TOPIC = 'Orca 与个人 AI 工作台'
QUESTION = '关掉 Orca，项目还能继续吗？'
RETIRED = re.compile(r'mLand|Meet\. Mix\. Make\.|名字里的 m|半亩天地|无限好奇|自耕农|粮仓|收成|耕作笔记|田间广播|田间聚会|因为热爱，所以折腾|mland\.jimmysong\.io')
TOKENS = (
    b"SITE_TEST_UNPUBLISHED_THEME",
    b"SITE_TEST_INTERNAL_DOCUMENT",
    b"SITE_TEST_UNLISTED_ASSET",
    b"SITE_TEST_UNLISTED_STATIC",
    b"SITE_TEST_PRIVATE_BUNDLE",
    b"STAGE3_",
    b"test-mailbox@example.invalid",
)


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.attributes = {}
        self.tags = []
        self.structured = []
        self.in_json = False
        self.feed(path.read_text())
        self.ids = set(self.attributes)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "script":
            self.in_json = attributes.get("type") == "application/ld+json"
        identifier = attributes.get("id")
        if identifier:
            assert identifier not in self.attributes, identifier
            self.attributes[identifier] = attributes
        self.tags.append((tag, attributes))

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_json = False

    def handle_data(self, data):
        if self.in_json:
            self.structured.append(json.loads(data))


def verify_links(folder):
    folder=folder.resolve()
    pages = {path: Page(path) for path in folder.rglob("*.html")}
    for path, page in pages.items():
        for tag, attrs in page.tags:
            key = {"a": "href", "link": "href", "img": "src", "script": "src"}.get(tag)
            if not key or key not in attrs:
                continue
            url = urlsplit(attrs[key])
            if url.scheme or url.netloc:
                assert tag not in {"img", "script"}, url
                if tag == "link":
                    assert attrs.get("rel") in ("canonical","alternate"), url
                assert url.scheme == "https" and (url.netloc in ("jimmysong.io","community.jimmysong.io") or attrs[key] == KNOWLEDGE or (tag == "a" and attrs[key] == REPOSITORY)), url
                continue
            if not url.path:
                target = path
            elif url.path.startswith("/"):
                target = folder / unquote(url.path.lstrip("/"))
            else:
                target = path.parent / unquote(url.path)
            if target.is_dir():
                target /= "index.html"
            assert target.is_file(), (path, url, target)
            if url.fragment:
                assert unquote(url.fragment) in pages[target.resolve()].ids, (path, url)


def build(root, *flags, fail=None):
    dest = Path(tempfile.mkdtemp(dir=root.parent)).resolve()
    result = subprocess.run(['hugo','--panicOnWarning','-d',str(dest),*flags],
                            cwd=root, capture_output=True, text=True)
    log = result.stdout + result.stderr
    if fail:
        assert result.returncode and fail in log, log
        return
    assert not result.returncode, log
    verify_links(dest)
    discovery = 'hugo.yaml,discovery.yaml' in flags and '-D' not in flags
    if not discovery:
        assert 'Disallow: /' in (dest/'robots.txt').read_text()
    if not flags:
        assert not list(dest.rglob('*.xml')) and not (dest/'llms.txt').exists()
    withdrawn = (ROOT/'tests/retired.txt').read_text().splitlines()
    assert len(set(withdrawn)) == 76
    assert all(not (dest/urlsplit(url).path[1:]).exists() for url in withdrawn)
    for file in dest.rglob('*'):
        if not file.is_file():
            continue
        rel = file.relative_to(dest).as_posix()
        assert not re.search('stickers|envoy|ebooks?|design|private|mland-phase1',rel,re.I), rel
        assert file.suffix not in ('.zip','.gif','.pdf','.epub')
        body = file.read_bytes()
        assert all(t not in body for t in TOKENS[1:]),file
        if '-D' not in flags:
            assert TOKENS[0] not in body,file
        if file.suffix not in ('.html','.xml','.json','.txt','.js','.svg'):
            continue
        text = file.read_text()
        assert not RETIRED.search(text), rel
        assert 'feishu.cn' not in text.replace(KNOWLEDGE, ''), rel
        assert not re.search(r'(?<!m)land\.jimmysong|(?:play|club)\.jimmysong|爱折腾|几米自留地|沿用旧名|Stay Curious|wikcn|/envoy|envoy-handbook|personal-agent-terminal|github\.com/rootsongjc|iframe|<form|[.]epub|/Users/|SITE_TEST_UNAPPROVED', text.replace('href="'+REPOSITORY+'"', ''),re.I), rel
        if file.suffix!='.html':
            continue
        assert not re.search(r'表情包|/stickers|download=|googletagmanager|a7s\.ai',text),rel
        if not discovery:
            assert 'noindex,nofollow,noarchive' in text
        if 'http-equiv="refresh"' in text:
            continue
        assert text.count(KNOWLEDGE)==(2 if rel=='index.html' else 1)
        assert text.count('部分内页可能需要登录或受邀，能否查看以页面提示为准。')==1
        assert '凭链接阅读' not in text
        parsed=Page(file)
        for tag,attrs in parsed.tags:
            if tag=='a' and attrs.get('href')==KNOWLEDGE:
                assert attrs.get('referrerpolicy')=='no-referrer'
        url=BASE + (rel if rel=='404.html' else rel[:-10])
        card=re.search(r'property="og:image" content="'+re.escape(BASE)+r'([^"]+)"',text)[1]
        assert (dest/card).is_file()
        structured=parsed.structured
        assert len(structured)==1 and structured[0]['url']==url
        assert structured[0]['image']==BASE+card and structured[0]['inLanguage']=='zh-CN'
        assert f'rel="canonical" href="{url}"' in text and f'property="og:url" content="{url}"' in text
        assert 'aria-label="半亩方塘首页"' in text and SLOGAN in text
        footer = text.split('<footer>')[1]
        assert '欢迎分享原文链接，转载请先联系作者。' in footer
        assert '除另有说明外，保留所有权利。' not in text
        meta={a.get('property',a.get('name')):a.get('content') for tag,a in parsed.tags if tag=='meta'}
        assert meta['og:site_name']=='半亩方塘' and meta['twitter:image']==BASE+card
        assert meta['description']==meta['og:description']==meta['twitter:description']==structured[0]['description']
        assert meta['og:title']==meta['twitter:title']==structured[0]['headline']
        assert structured[0]['author']['name']=='几米宋（Jimmy Song）'
        assert f"<title>{meta['og:title']}</title>" in text
        if rel=='index.html':
            assert structured[0]['name']=='半亩方塘' and meta['og:title']=='半亩方塘｜'+SLOGAN
        if rel=='fields/orca/index.html':
            assert meta['og:title']==TOPIC+'｜半亩方塘' and TOPIC in meta['og:image:alt']
        nav=text.split('<nav id="links"')[1].split('</nav>')[0]
        assert re.findall(r'href="([^"]+)"',nav)==['/fields/','/about/#knowledge']+(['/partners/'] if (dest/'partners').exists() else [])+['/about/','/join/',REPOSITORY]
        assert text.count(REPOSITORY) == 1
        assert 'aria-label="在 GitHub 查看半亩方塘源码"' in nav
        assert all(a.get('referrerpolicy') == 'no-referrer' for tag,a in parsed.tags if a.get('href') == REPOSITORY)
    return dest


def guard_channels(root,prod):
    config=root/'data/community.yaml'
    original=config.read_text()
    disabled='questionnaire:\n  enabled: false\n  url: ""\n'
    assert disabled in original
    contact='https://jimmysong.io/zh/contact/'
    def closed(folder):
        page=(folder/'join/index.html').read_text()
        assert '公开问卷尚未开放' in page and contact in page
        assert '填写参与问卷' not in page and '/share/base/form/' not in page
    closed(prod)
    partial=root/'layouts/partials/participation.html'
    tmpl=partial.read_text()
    assert '$approved := ""' in tmpl
    name='SyntheticSurveyOnly'
    good='https://jimmysong.feishu.cn/share/base/form/'+name
    for new in ['', 'questionnaire:\n  enabled: true\n', 'questionnaire:\n  url: "'+good+'"\n',
                'questionnaire:\n  enabled: true\n  url: "'+good+'"\n']:
        config.write_text(original.replace(disabled,new))
        closed(build(root))
    # Exercise the hostname check even when a reviewer has mistakenly approved a bad URL.
    for url in ['', good.replace('https:', 'http:'),good.replace('.cn/','.cn.invalid/'),
                good.replace('.cn/','.cn@invalid.example/'), good+'?token=blocked',good+'#private',
                good.replace('jimmysong.','other.'),good.replace('/share/base/form/','/wiki/')]:
        partial.write_text(tmpl.replace('$approved := ""','$approved := '+json.dumps(url)))
        config.write_text(original.replace(disabled,'questionnaire:\n  enabled: true\n  url: '+json.dumps(url)+'\n'))
        closed(build(root))
    partial.write_text(tmpl.replace('$approved := ""','$approved := '+json.dumps(good)))
    for switch in ('false','"true"','true'):
        config.write_text(original.replace(disabled,'questionnaire:\n  enabled: '+switch+'\n  url: "'+good+'"\n'))
        if switch!='true':
            closed(build(root))
            continue
        fixture=Path(tempfile.mkdtemp(dir=root.parent))
        subprocess.run(['hugo','--panicOnWarning','-d',fixture],cwd=root,check=True,capture_output=True)
        hits=[p.relative_to(fixture).as_posix() for p in fixture.rglob('*.html') if good in p.read_text()]
        assert hits==['join/index.html'] and contact in (fixture/'join/index.html').read_text()
    partial.write_text(tmpl)
    config.write_text(original.replace(REPOSITORY, REPOSITORY + '-unapproved'))
    build(root,fail='Review repository URL')
    config.write_text(original.replace(KNOWLEDGE,KNOWLEDGE+'?private'))
    build(root,fail='Review knowledge URL')
    config.write_text(original.replace(contact,'https://invalid.example/'))
    build(root,fail='Review public channel')
    config.write_text(original)


def guard_references(root):
    page=root/'content/fields/orca/index.md'
    original=page.read_text()
    for injected in ('<cite doc_token="STAGE3_BOOK_B">私稿</cite>',
                     '&lt;cite type="doc" token="STAGE3_BOOK_A"/&gt;',
                     'https://jimmysong.feishu.cn/docx/STAGE3_BOOK_A',
                     '成员号,昵称,回复渠道','test-mailbox@example.invalid'):
        page.write_text(original+'\n'+injected+'\n')
        build(root,fail='Private reference or contact')
    page.write_text(original.replace('title: '+TOPIC,'title: \'<cite token="STAGE3_BOOK_B"/>\''))
    build(root,'--config','hugo.yaml,discovery.yaml',fail='Private reference or contact')
    page.write_text(original)


def run():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)/'source'
        for name in ['layouts','assets','data','archetypes','content']:
            shutil.copytree(ROOT/name,root/name)
        for config in ['hugo.yaml','discovery.yaml']:
            shutil.copy(ROOT/config,root)
        for name,token in zip(['docs/private.md','assets/private.txt','static/private.txt',
                               'content/fields/orca/private.txt'],TOKENS[1:]):
            path=root/name
            path.parent.mkdir(exist_ok=True,parents=True)
            path.write_bytes(token)
        # Raw tables and Feishu citations must stay outside all public inputs.
        raw_fixtures={
            'docs/templates/members.csv':'成员号,昵称,回复渠道\nSTAGE3_MEMBER,样例,test-mailbox@example.invalid',
            'static/ops/reviews.csv':'审核人代号,状态\nSTAGE3_REVIEWER,待审',
            'content/fields/orca/applications.csv':'申请号,单一联系方式\nSTAGE3_APP,test-mailbox@example.invalid',
            'content/book/synthetic-a/index.md':'[未审](https://example.invalid/STAGE3_BOOK_A)',
            'content/book/synthetic-b/index.md':'<cite doc_token="STAGE3_BOOK_B">仅内部</cite>',
            'data/internal.json':'{"member_id":"STAGE3_MEMBER","mail":"test-mailbox@example.invalid"}',
            'assets/brand/unused.svg':'<svg><text>STAGE3_RAW_SHARE</text></svg>',
        }
        for path,body in raw_fixtures.items():
            f=root/path
            f.parent.mkdir(exist_ok=True,parents=True)
            f.write_text(body)
        for unreviewed in ['book/unreviewed/index.md','private.md','fields/orca/private.md']:
            f=root/'content'/unreviewed
            f.parent.mkdir(exist_ok=True,parents=True)
            f.write_text('---\ntitle: SITE_TEST_UNAPPROVED\n---\n')
        subprocess.run(['hugo','new','content','--kind','themes','fields/walk/index.md'],cwd=root,check=True)
        sample=root/'content/fields/walk/index.md'
        draft=sample.read_text()+TOKENS[0].decode()
        sample.write_text(draft)
        prod=build(root)
        assert '找不到页面' in (prod/'404.html').read_text()
        guard_channels(root,prod)
        guard_references(root)
        offline=Path(tmp)/'offline'
        subprocess.run([sys.executable,ROOT/'scripts/offline.py',prod,offline],check=True)
        verify_links(offline)
        for asset in offline.rglob('*'):
            if asset.is_file():
                assert not any(token in asset.read_bytes() for token in TOKENS),asset
        home=(prod/'index.html').read_text()
        assert '<h1 class="motto"><span>引活水，</span><span>聚同好，</span><span>见新知。</span></h1>' in home
        assert 'class="feature" href="/fields/orca/"' in home and 'water.svg' in home
        for name in ('index.html', 'fields/index.html', 'fields/orca/index.html'):
            logos = [a for tag, a in Page(prod/name).tags if tag == 'img' and a.get('class') == 'projectLogo']
            assert len(logos) == 1 and logos[0]['src'] == '/projects/orca.png' and logos[0]['alt'] == ''
        assert (offline/'projects/orca.png').read_bytes() == (root/'assets/projects/orca.png').read_bytes()
        sample.write_text(draft.replace('logo: ""', 'logo: "../private"'))
        build(root, '-D', fail='Unreviewed project logo')
        sample.write_text(draft)
        assert f'<h2>{TOPIC}</h2>' in home and f'<strong>{QUESTION}</strong>' in home
        assert 'class="now" href="/fields/orca/#discussion"' in home
        assert 'type="checkbox"' not in home and '方塘知识库' in home and '提议共写' in home
        assert 'href="https://jimmysong.io/zh/about/">几米宋</a>主理的兴趣社区' in home
        assert '几米宋的写作与开源实践' in home and '塘友作品' not in home
        assert {'themes','how','join','about','works'} <= Page(prod/'index.html').ids
        assert {'knowledge','mascots','contact','suggest','consent'} <= Page(prod/'about/index.html').ids
        about=(prod/'about/index.html').read_text()
        assert all(x in about for x in ('问渠那得清如许？为有源头活水来。','朱熹','半亩足矣','桔桔','嘎嘎','独立于公司和组织'))
        assert 'mascots/' not in home and 'paper-plane' not in home
        assert 'id="mascots"' in (prod/'about/index.html').read_text()
        assert {x.name for x in (prod/'harvest').iterdir() if x.is_dir()} == {'kubernetes','istio','hami'}
        orca_html=(prod/'fields/orca/index.html').read_text()
        assert f'<h1>{TOPIC}</h1>' in orca_html and f'id="discussion" tabindex="-1">{QUESTION}</h2>' in orca_html
        assert all(s in orca_html for s in ('非官方','安装','Bot','多 Agent','Pi','供应商','自动化','常见问题与踩坑'))
        assert orca_html.count('type="checkbox"')==3 and 'href="#practice"' in orca_html
        assert all(x in orca_html for x in ('juju-work','gaga-think','笔记本电脑','brand/orca.png','Workspace','MaaS','Claude Code','冷重启','Token','缓存命中','重试上限','剩余额度','先停用'))
        for route in ['fields','fields/orca','harvest','notes','join','about']:
            assert (prod/route/'index.html').exists()
        for old,new in [('issues/001-orca','fields/orca'),('themes','fields'),('themes/orca','fields/orca'),
                        *((f'themes/{x}',f'harvest/{x}') for x in ('istio','kubernetes','hami'))]:
            alias=(prod/old/'index.html').read_text()
            assert f'url=/{new}/' in alias and f'rel="canonical" href="{BASE}{new}/"' in alias
        assert not (prod/'fields/walk').exists() and not (prod/'partners').exists()
        assert TOKENS[0] in (build(root,'-D')/'fields/walk/index.html').read_bytes()
        discover=['--config','hugo.yaml,discovery.yaml']
        public=build(root,*discover)
        assert f'Sitemap: {BASE}sitemap.xml' in (public/'robots.txt').read_text().splitlines()
        for file in ['index.xml','sitemap.xml','llms.txt']:
            body=(public/file).read_text()
            assert BASE+'fields/orca/' in body
            assert not re.search('walk|/join/|/themes/|/issues/|/partners/|feishu|SITE_TEST',body)
            if file.endswith('.xml'):
                ET.fromstring(body)
        preview=build(root,*discover,'-D')
        assert not any('walk' in (preview/name).read_text() for name in ('index.xml','sitemap.xml','llms.txt') if (preview/name).exists())
        for state,label in [('planning','筹备中'),('active','进行中'),('paused','已暂停'),('archived','已归档'),('active','进行中')]:
            text=draft.split(TOKENS[0].decode())[0].replace('draft: true','draft: false').replace('planning',state).replace('"walk"','"手绘地图"')
            sample.write_text(text)
            out=build(root)
            detail=(out/'fields/walk/index.html').read_text()
            assert '<span class="projectLogo" aria-hidden="true">手</span>' in detail
            assert '/projects/orca.png' not in detail
            assert label in detail and ('参与讨论或提议共写' in detail)==(state=='active')
            assert all(f'/fields/{x}/' in (out/'index.html').read_text() for x in ('walk','orca'))
        hidden=build(root,*discover)
        assert 'walk' not in (hidden/'sitemap.xml').read_text()
        assert 'noindex' in (hidden/'fields/walk/index.html').read_text()
        sample.write_text(text.replace('indexable: false','indexable: true').replace('featured: false','featured: true').replace('weight: 50','weight: -1'))
        promoted=build(root,*discover)
        assert 'class="feature" href="/fields/walk/"' in (promoted/'index.html').read_text()
        assert QUESTION not in (promoted/'index.html').read_text()
        assert 'class="now"' not in (promoted/'index.html').read_text()
        assert 'id="discussion"' not in (promoted/'fields/walk/index.html').read_text()
        assert '/fields/walk/' in (promoted/'sitemap.xml').read_text()
        # A changing discussion must not rename a field or affect its stable link.
        sample.write_text(sample.read_text().replace('question: ""','question: 地图怎么画？'))
        updated=build(root,*discover)
        assert 'href="/fields/walk/#discussion"' in (updated/'index.html').read_text()
        walk=(updated/'fields/walk/index.html').read_text()
        assert '<h1>手绘地图</h1>' in walk and 'id="discussion" tabindex="-1">地图怎么画？</h2>' in walk
        # Withdrawing a previously indexed item must remove both routing and excerpts.
        sample.write_text(draft)
        withdrawn=build(root)
        withdrawn_offline=Path(tmp)/'revoked-offline'
        subprocess.run([sys.executable,ROOT/'scripts/offline.py',withdrawn,withdrawn_offline],check=True)
        for tree in [withdrawn,withdrawn_offline,build(root,*discover)]:
            assert not (tree/'fields/walk').exists()
            for f in tree.rglob('*'):
                if f.is_file():
                    assert b'fields/walk' not in f.read_bytes() and '手绘地图'.encode() not in f.read_bytes()
        sample.write_text(draft.replace('planning','unknown'))
        build(root,'-D',fail='Invalid status')
        sample.write_text(draft.replace('type: none','type: paid'))
        build(root,'-D',fail='disclosure')
        sample.write_text(text.replace('type: none','type: paid\n  disclosure: 合成披露'))
        assert '合成披露' in (build(root)/'fields/walk/index.html').read_text()
        sample.write_text(text+'\n[测试](https://invalid.example/internal/)\n')
        build(root,fail='Review Markdown link')
        sample.write_text(text+'\n![测试](private.txt)\n')
        build(root,fail='Unreviewed Markdown image')
        sample.write_text(draft)
        partners=root/'data/partners.yaml'
        partners.write_text('entries:\n  - name: 示例伙伴\n    confirmed: false\n')
        assert not (build(root)/'partners').exists()
        partners.write_text(partners.read_text().replace('false','true'))
        build(root,fail='disclosure')
        partners.write_text(partners.read_text()+'    disclosure: 合成合作说明\n')
        out=build(root)
        assert '合成合作说明' in (out/'partners/index.html').read_text() and '/partners/' in (out/'index.html').read_text()
        orca=root/'content/fields/orca/index.md'
        orca.write_text(orca.read_text().replace('draft: false','draft: true'))
        empty=build(root)
        assert not (empty/'projects/orca.png').exists()
        assert '暂时没有进行中' in (empty/'index.html').read_text() and not (empty/'issues').exists()
        notes=root/'content/notes.md'
        notes.write_text(notes.read_text().replace('orca-balanced-recommendation','unapproved'))
        build(root,fail='Review source')
    print('PASS real pages, draft/content isolation, 76 withdrawals, discovery, lifecycle, partners, disclosures, survey gate, private citations and offline isolation')


if __name__=='__main__':
    run()
