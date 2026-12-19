"""Offline checks for the published static HTML. Python standard library only."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import hashlib
import json
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = 'https://nextpulsegames.com'
GUIDES = ('pl/poradniki/index.html', 'pl/poradniki/lapanie-jajek/index.html', 'pl/poradniki/minigry/index.html', 'pl/poradniki/ranking-swiatowy/index.html')

EN_GUIDES = ('guides/index.html', 'guides/catching-eggs/index.html', 'guides/mini-games/index.html', 'guides/world-leaderboard/index.html')
FAMILY = ('family-game-no-ads/index.html', 'pl/gra-rodzinna-bez-reklam/index.html')
PAIRS = (FAMILY, ('index.html', 'pl/index.html'), ('privacy.html', 'pl/privacy.html'), ('bluetooth/index.html', 'pl/bluetooth/index.html'), *zip(EN_GUIDES, GUIDES))
PAGES = [file for pair in PAIRS for file in pair] + ['404.html']
GAME_POLICY = 'https://sites.google.com/view/wolf-and-eggs-3d-privacy/'
APP_STORE = 'https://apps.apple.com/app/id6837368744'
PL_APP_STORE = 'https://apps.apple.com/pl/app/wolf-and-eggs-3d/id6837368744'


class Document(HTMLParser):
    def __init__(self, filename):
        super().__init__()
        self.tags, self.text = [], ''
        self.privacy_links, self.prose_sections = [], []
        self.in_footer = self.in_privacy_nav = False
        self.div_classes = []
        self.feed((ROOT / filename).read_text(encoding='utf-8'))
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if tag == 'footer':
            self.in_footer = True
        elif tag == 'nav':
            self.in_privacy_nav = 'privacy-links' in attrs.get('class', '').split()
        elif tag == 'a' and self.in_footer and self.in_privacy_nav:
            self.privacy_links.append(attrs.get('href'))
        elif tag == 'div':
            self.div_classes.append(attrs.get('class', '').split())
        elif tag == 'section' and any('prose' in classes for classes in self.div_classes):
            self.prose_sections.append(attrs.get('id'))
    def handle_endtag(self, tag):
        if tag == 'footer':
            self.in_footer = False
        elif tag == 'nav':
            self.in_privacy_nav = False
        elif tag == 'div':
            self.div_classes.pop()
    def handle_data(self, text):
        self.text += text
    def attrs(self, tag, **query):
        return [a for t,a in self.tags if t == tag and all(a.get(k) == v for k,v in query.items())]

class SiteTests(unittest.TestCase):
    def test_languages_and_canonicals(self):
        for pair in PAIRS:
            for lang, file in zip(('en', 'pl'), pair):
                url = DOMAIN + '/' + file.removesuffix('index.html')
                doc = Document(file)
                self.assertEqual(doc.attrs('html')[0]['lang'],lang)
                self.assertEqual(doc.attrs('link',rel='canonical')[0]['href'],url)
                alternates = {a['hreflang']:a['href'] for a in doc.attrs('link',rel='alternate')}
                self.assertEqual(set(alternates),{'en','pl','x-default'})
                self.assertEqual(alternates[lang],url)
                for code, target in zip(('en', 'pl'), pair):
                    self.assertEqual(alternates[code], DOMAIN + '/' + target.removesuffix('index.html'))
                other = 'en' if lang == 'pl' else 'pl'
                self.assertEqual(doc.attrs('a', id='lang')[0]['href'], alternates[other].removeprefix(DOMAIN))
                self.assertEqual(alternates['x-default'],alternates['en'])
                self.assertFalse(doc.attrs('meta',**{'http-equiv':'refresh'}))
    def test_complete_initial_html(self):
        for file, title, heading in [('index.html','Wolf And Eggs 3D: a free, ad-free arcade game','Wolf And Eggs 3D: a free family arcade game with no ads'),('pl/index.html','Wilk i Jajka 3D: darmowa gra zręcznościowa bez reklam','Wilk i Jajka 3D: darmowa gra zręcznościowa na telefon, bez reklam')]:
            doc = Document(file)
            self.assertIn(title,doc.text)
            self.assertIn(heading,doc.text)
            self.assertEqual(len(doc.attrs('h1')),1)
            self.assertEqual(len([a for a in doc.attrs('a') if 'data-shot' in a]),8)
            self.assertEqual(len(doc.attrs('a',**{'class':'indie-badge'})),1)
            self.assertEqual(len(doc.attrs('dialog',id='screenshotLightbox')),1)
            self.assertFalse('08_hero' in (ROOT/file).read_text(encoding='utf-8'))
    def test_local_links_and_assets(self):
        for file in PAGES:
            doc = Document(file)
            for tag, attrs in doc.tags:
                for key in ['href','src']:
                    value = attrs.get(key,'')
                    if not value or value.startswith(('#','mailto:')): continue
                    parsed = urlsplit(value)
                    if parsed.netloc and parsed.netloc != 'nextpulsegames.com': continue
                    self.assertTrue(parsed.path.startswith('/'), (file,value))
                    target = ROOT / parsed.path.lstrip('/')
                    if parsed.path.endswith('/'): target /= 'index.html'
                    self.assertTrue(target.is_file(), (file,value))
    def test_guide_metadata_and_links(self):
        titles = set()
        for file in GUIDES + EN_GUIDES:
            doc = Document(file)
            title = doc.attrs('meta', property='og:title')[0]['content']
            self.assertNotIn(title, titles)
            titles.add(title)
            self.assertIn(title, doc.text)
            self.assertEqual(len(doc.attrs('h1')), 1)
            self.assertEqual(doc.attrs('html')[0]['lang'], 'pl' if file in GUIDES else 'en')
            self.assertEqual(doc.attrs('link', rel='canonical'), [{'rel': 'canonical', 'href': DOMAIN + '/' + file.removesuffix('index.html')}])
            self.assertEqual(len(doc.attrs('link', rel='alternate')), 3)
            self.assertTrue(doc.attrs('meta', name='description')[0]['content'])
            for img in doc.attrs('img'):
                self.assertIn('alt', img)
                for entry in img.get('srcset', '').split(','):
                    if entry.strip():
                        self.assertTrue((ROOT / entry.strip().split()[0].lstrip('/')).is_file())
            self.assertTrue(doc.attrs('a', href='https://play.google.com/store/apps/details?id=com.nextpulsegames.wolfandeggs3d'))
        self.assertTrue(Document('pl/index.html').attrs('a', href='/pl/poradniki/'))
        hub = Document(GUIDES[0])
        self.assertTrue(hub.attrs('a', href='/pl/bluetooth/'))
        for file in GUIDES[1:]:
            path = '/' + file.removesuffix('index.html')
            self.assertTrue(hub.attrs('a', href=path))
            self.assertTrue(Document(file).attrs('a', href='/pl/poradniki/'))
        self.assertTrue(Document('index.html').attrs('a', href='/guides/'))
        en_hub = Document(EN_GUIDES[0])
        self.assertTrue(en_hub.attrs('a', href='/bluetooth/'))
        for file in EN_GUIDES[1:]:
            self.assertTrue(en_hub.attrs('a', href='/' + file.removesuffix('index.html')))
            self.assertTrue(Document(file).attrs('a', href='/guides/'))

    def test_family_landing_content(self):
        for file in FAMILY:
            pl = file.startswith('pl/')
            home = 'pl/index.html' if pl else 'index.html'
            hub = GUIDES[0] if pl else EN_GUIDES[0]
            landing = '/' + file.removesuffix('index.html')
            doc = Document(file)
            self.assertTrue(Document(home).attrs('a', href=landing))
            self.assertTrue(Document(hub).attrs('a', href=landing))
            self.assertTrue(doc.attrs('a', href='/pl/bluetooth/' if pl else '/bluetooth/'))
            self.assertTrue(doc.attrs('a', href='https://play.google.com/store/apps/details?id=com.nextpulsegames.wolfandeggs3d'))
            self.assertEqual(len(doc.attrs('meta', name='description')), 1)
            self.assertEqual(len(doc.attrs('details')), 4)
            self.assertEqual(len(doc.attrs('a', href=PL_APP_STORE if pl else APP_STORE)), 1)
            self.assertFalse(doc.attrs('meta', name='keywords'))

    def test_shared_design_and_internal_anchors(self):
        documents = {'/' + f.removesuffix('index.html'): Document(f) for f in PAGES}
        ids = {}
        for page, doc in documents.items():
            present = [attrs['id'] for _, attrs in doc.tags if 'id' in attrs]
            ids[page] = set(present)
            self.assertEqual(len(present), len(ids[page]), page)
            self.assertTrue({'top', 'main', 'mount', 'lang', 'links', 'menu', 'social'} <= ids[page], page)
            styles = {urlsplit(a['href']).path for a in doc.attrs('link', rel='stylesheet')}
            self.assertIn('/home.css', styles)
            if page not in ('/', '/pl/'):
                self.assertIn('/styles.css', styles)
            self.assertEqual(len(doc.attrs('h1')), 1)
            for img in doc.attrs('img'):
                self.assertTrue({'width', 'height', 'alt'} <= img.keys(), (page, img))
        for page, doc in documents.items():
            for a in doc.attrs('a'):
                href = urlsplit(a.get('href', ''))
                if not href.scheme and not href.netloc and href.fragment:
                    self.assertIn(href.fragment, ids[href.path or page], (page, href))
            if page.endswith('/privacy.html'):
                self.assertGreaterEqual(len(doc.attrs('a', href=GAME_POLICY)), 2)
                self.assertTrue(doc.attrs('a', href='mailto:nextpulsegames@gmail.com'))
                self.assertTrue({'contact', 'hosting', 'external-links', 'game-privacy'} <= ids[page])

    def test_privacy_links_and_policy(self):
        for file in PAGES:
            with self.subTest(file=file):
                doc = Document(file)
                pl = file.startswith('pl/')
                site_policy = '/pl/privacy.html' if pl else '/privacy.html'
                self.assertCountEqual(doc.privacy_links, [site_policy, GAME_POLICY])
                if file.endswith('privacy.html'):
                    self.assertEqual(len(doc.prose_sections), 9)
                    text = ' '.join(doc.text.split())
                    for phrase in ('Grzegorz Laskowski', '90 dni' if pl else '90 days',
                                   '12 miesięcy' if pl else '12 months', 'PayPal', 'Stripe'):
                        self.assertIn(phrase, text)
                    for placeholder in ('[[', 'projekt do', 'draft', 'data publikacji', 'publication date'):
                        self.assertNotIn(placeholder, text.lower())

    def test_universal_app_store_and_polish_review(self):
        review = 'https://droida.pl/recenzje/wolf-and-eggs-3d/'
        for file in PAGES:
            with self.subTest(file=file):
                doc = Document(file)
                links = [a.get('href', '') for a in doc.attrs('a')]
                self.assertEqual(links.count(review), int(file == 'pl/index.html'))
                self.assertNotIn('navigator.language', doc.text)
                apple = [url for url in links if urlsplit(url).hostname == 'apps.apple.com']
                if file not in ('404.html', 'privacy.html', 'pl/privacy.html'):
                    self.assertTrue(apple)
                for url in apple:
                    self.assertEqual(url, PL_APP_STORE if file == FAMILY[1] else APP_STORE)

    def test_social_metadata_and_structured_data(self):
        for file in ['index.html','pl/index.html']:
            source = (ROOT/file).read_text(encoding='utf-8')
            payload = source.split('<script type="application/ld+json">')[1].split('</script>')[0]
            graph = json.loads(payload)['@graph']
            self.assertEqual({n['@type'] for n in graph},{'Organization','WebSite','VideoGame','WebPage'})
            for node in graph:
                for field in ['image','logo']:
                    if field in node: self.assertTrue((ROOT / urlsplit(node[field]).path.lstrip('/')).is_file())
                self.assertNotIn('aggregateRating',node)
                self.assertNotIn('award',node)
            doc = Document(file)
            for field in ['og:image','og:title','og:description','og:url','og:locale','og:locale:alternate']:
                self.assertEqual(len(doc.attrs('meta',property=field)),1)
    def test_no_language_side_effects(self):
        script = (ROOT/'app.js').read_text(encoding='utf-8')
        for forbidden in ['localStorage','navigator.language','document.title','location.replace','location.href =']:
            self.assertNotIn(forbidden,script)
    def test_404_and_sitemap(self):
        doc = Document('404.html')
        self.assertIn('noindex',doc.attrs('meta',name='robots')[0]['content'])
        self.assertFalse(doc.attrs('link',rel='canonical'))
        urls = {n.text for n in ET.parse(ROOT/'sitemap.xml').iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')}
        self.assertEqual(urls, {DOMAIN + '/' + f.removesuffix('index.html') for pair in PAIRS for f in pair})
        self.assertIn('Sitemap: '+DOMAIN+'/sitemap.xml',(ROOT/'robots.txt').read_text())
        self.assertEqual((ROOT/'CNAME').read_text().strip(),'nextpulsegames.com')
    def test_capture_provenance(self):
        manifest = json.loads((ROOT/'assets/screens/4.0-40-20261022/provenance.json').read_text(encoding='utf-8'))
        self.assertEqual(len(manifest['images']),16)
        for lang in ['en','pl']:
            images = [entry for entry in manifest['images'] if entry['language'] == lang]
            self.assertEqual(len(images),8)
            for entry in images:
                self.assertEqual(entry['size'],[1920,1080])
                self.assertEqual(hashlib.sha256((ROOT/entry['site_file']).read_bytes()).hexdigest(),entry['site_sha256'])
        banner = manifest['banner']
        self.assertEqual(hashlib.sha256((ROOT/banner['file']).read_bytes()).hexdigest(),banner['sha256'])

if __name__ == '__main__': unittest.main(verbosity=2)
