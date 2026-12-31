// Run the actual Hugo output in a network-free DOM stub. Node 22+, from repo root.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { cpSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import vm from 'node:vm';

const origin = 'https://community.jimmysong.io';
const excludedOrigins = [
  'https://mland.jimmysong.io', 'http://mland.jimmysong.io', 'https://mland.jimmysong.io.example.org',
  'http://community.jimmysong.io', origin + ':8443', origin + '.example.org',
  'https://sub.community.jimmysong.io', 'https://community.jimmysong.io@other.example',
  'https://jimmysong-land.pages.dev', 'https://branch.mland.pages.dev'
];
const publicPaths = ['/', '/fields/', '/fields/orca/', '/notes/', '/harvest/',
  '/harvest/hami/', '/harvest/istio/', '/harvest/kubernetes/'];
const overlay = ['--config', 'hugo.yaml,pages.yaml'];
const combined = ['--environment','production','--config','hugo.yaml,discovery.yaml,pages.yaml'];
const root = mkdtempSync(join(tmpdir(), 'mland-'));
function build(...args) {
  const dest = mkdtempSync(join(root, 'out-'));
  execFileSync('hugo', ['--panicOnWarning', '--destination', dest, ...args], {cwd: root});
  if (args.includes(combined.at(-1))) {
    const robots = readFileSync(join(dest, 'robots.txt'), 'utf8');
    const discover = robots.includes('Sitemap: ' + origin + '/sitemap.xml');
    assert.equal(discover, !args.includes('--buildDrafts') && !args.includes('--baseURL'));
    for (const file of ['index.xml','sitemap.xml','llms.txt']) {
      const body=readFileSync(join(dest,file),'utf8');
      assert.equal(body.includes(origin+'/fields/orca/'),discover);
      assert.doesNotMatch(body,/feishu|\/join\/|\/fields\/sample\/|\/themes\/|\/issues\/|STAGE3_|googletagmanager|a7s\.ai|几米自留地/);
    }
  }
  return readdirSync(dest, {recursive: true}).filter(p => p.endsWith('.html'))
    .map(p => ['/' + p.replace(/index\.html$/, ''), readFileSync(join(dest, p), 'utf8')]);
}

function run(code, href, referrer = '', navigator = {}, flags = {}) {
  const scripts = [];
  const window = {...flags};
  window.top = flags.frame ? {} : window;
  const document = {
    referrer,
    createElement(tag) {
      assert.equal(tag, 'script');
      return {attrs: [], setAttribute(k, v) { this.attrs.push([k, v]); }};
    },
    head: {appendChild(tag) { scripts.push(tag); }}
  };
  const ctx = vm.createContext({window, document, location: new URL(href), navigator, URL});
  vm.runInContext(code, ctx);
  vm.runInContext(code, ctx);
  return {scripts, calls: Array.from(window.dataLayer || [], args => Array.from(args))};
}

try {
  for (const name of ['content','layouts','data','assets','hugo.yaml','pages.yaml','discovery.yaml'])
    cpSync(name, join(root, name), {recursive: true});
  for (const args of [[], [...overlay, '--environment', 'preview'],
    [...overlay, '--baseURL', 'https://branch.land.pages.dev/']]) {
    for (const [, html] of build(...args)) assert.doesNotMatch(html, /a7s\.ai|googletagmanager/);
  }
  cpSync(join(root,'content/fields/orca'),join(root,'content/fields/sample'),{recursive:true});
  writeFileSync(join(root,'content/fields/sample/index.md'),'---\ntitle: New field\nstatus: active\nrelationship:\n  type: none\n---');
  assert.ok(build(...overlay).some(([path])=>path==='/fields/sample/'));
  for (const profile of [overlay, combined]) for (const flags of [[], ['--minify']]) {
    let count = 0;
    for (const [path, html] of build(...profile, ...flags)) {
      if (profile===overlay || !publicPaths.includes(path) && path!=='/about/') {
        assert.match(html, /noindex,nofollow,noarchive/);
      } else {
        assert.doesNotMatch(html, /noindex,nofollow,noarchive/);
      }
      assert.doesNotMatch(html, /mLand|半亩天地|Meet\. Mix|自耕农|粮仓|收成|耕作笔记|田间广播|mland\.jimmysong/);
      assert.doesNotMatch(html, /<script[^>]*\bsrc=["']?https?:/);
      if (!publicPaths.includes(path)) {
        assert.doesNotMatch(html, /a7s\.ai|googletagmanager/);
        continue;
      }
      count++;
      const loaders = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)]
        .map(m => m[1]).filter(s => s.includes('mlandAnalyticsLoaded'));
      assert.equal(loaders.length, 1);
      const [code] = loaders;
      const href = origin + path;
      const {scripts, calls} = run(code, href, origin + '/notes/');
      assert.equal(scripts.length, 2);
      assert.deepEqual(scripts[0].attrs, [
        ['defer',''], ['data-site','s_bc8on9zc'], ['data-scroll-depth',''],
        ['data-outbound-links',''], ['data-url-privacy','standard'],
        ['referrerpolicy','no-referrer'], ['src','https://a7s.ai/js/a7s-privacy.js']
      ]);
      assert.equal(scripts[1].src, 'https://www.googletagmanager.com/gtag/js?id=G-ESY906ZWZ0');
      assert.deepEqual(calls.map(c => c[0]), ['js','config']);
      assert.equal(calls[1][1], 'G-ESY906ZWZ0');
      assert.equal(calls[1][2].page_location, href);
      assert.equal(calls[1][2].cookie_domain, 'community.jimmysong.io');
      assert.equal(calls[1][2].allow_google_signals, false);
      assert.equal(calls[1][2].allow_ad_personalization_signals, false);
      assert.equal(calls[1][2].page_referrer, '');
      for (const base of ['file:///tmp/site','http://localhost','http://127.0.0.1:16473',
        'https://[::1]', 'https://land.jimmysong.io','https://mland.pages.dev', 'https://land.pages.dev','https://pr-1.land.pages.dev',
        ...excludedOrigins]) {
        const blocked = run(code, base + path);
        assert.equal(blocked.scripts.length, 0, base + path);
        assert.equal(blocked.calls.length, 0, base + path);
      }
      for (const bad of [href + '?token=test',href + '#private',origin + '/join/',origin + '/private/1'])
        assert.equal(run(code, bad).scripts.length, 0);
      for (const ref of [origin + '/join/', origin + '/?secret=test', 'https://example.org/private'])
        assert.equal(run(code, href, ref).scripts.length, 0);
      assert.equal(run(code, href, '', {}, {frame:true}).scripts.length, 0);
      for (const privacy of [{doNotTrack:'1'}, {globalPrivacyControl:true}])
        assert.equal(run(code, href, '', privacy).scripts.length, 0);
      for (const existing of [{gtag(){}}, {google_tag_manager:{}}, {'ga-disable-G-ESY906ZWZ0':true}])
        assert.equal(run(code, href, '', {}, existing).scripts.length, 1);
    }
    assert.equal(count, publicPaths.length);
  }
  for (const base of excludedOrigins) {
    for (const [, html] of build(...combined,'--baseURL',base + '/')) {
      assert.doesNotMatch(html, /a7s\.ai|googletagmanager/);
      assert.match(html, /noindex,nofollow,noarchive/);
    }
  }
  writeFileSync(join(root, 'content/notes.md'), '---\ntitle: Draft\ndraft: true\n---\n');
  const drafts = [...build(...overlay, '--buildDrafts'),...build(...combined,'--buildDrafts')];
  assert.ok(drafts.some(([p]) => p === '/notes/'));
  for (const [, html] of drafts) assert.doesNotMatch(html, /a7s\.ai|googletagmanager/);
  console.log('PASS network-free production with and without discovery, minification, single insertion, privacy, preview, local copies and drafts');
} finally {
  rmSync(root, {recursive: true, force: true});
}
