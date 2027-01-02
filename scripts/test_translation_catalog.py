import json
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import translation_catalog as catalog

try:
    from markdown_it import MarkdownIt
except ImportError:
    MarkdownIt = None


class CoverImages(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sources = []

    def handle_starttag(self, tag, attrs):
        source = dict(attrs).get('src', '')
        if tag == 'img' and 'readme-covers/' in source:
            self.sources.append(source)


class CoverTableTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.readme = self.root / 'README.md'
        self.data = {'books': {'sample': {
            'id': 'supplementary--higgs_boson--2012_summer',
            'titles': {'en': 'Higgs Boson', 'zh': '希格斯玻色子'},
            'editions': {'en': {}, 'ja': {}, 'zh': {}},
        }}}
        self.original = (
            '# Sample\n\nOpening paragraph.\n\n<table>\n  <tr>\n'
            '    <td align="center">\n'
            '      <a href="' + catalog.READER + '?book=sample">'
            '<img src="figs/readme-covers/sample.png" alt="Sample"></a><br>\n'
            '      <sub>Course</sub>\n    </td>\n  </tr>\n</table>\n\n'
            'Closing paragraph.\n\nAnother paragraph.\n'
        )
        self.readme.write_text(self.original, encoding='utf-8')

    def decorate(self):
        with patch.object(catalog, 'ROOT', self.root), patch.object(catalog, 'catalog', return_value=self.data):
            catalog.decorate_readmes()
        return self.readme.read_text(encoding='utf-8')

    def assert_valid_cover_table(self, text):
        table = re.search(r'<table>.*?</table>', text, flags=re.S)[0]
        self.assertNotRegex(table, r'\n[ \t]*\n')
        self.assertEqual(table.count('<!-- edition-links -->'), 1)
        self.assertIn('src="figs/readme-covers/sample.png"', table)
        return table

    def test_new_links_do_not_interrupt_html_block(self):
        text = self.decorate()
        table = self.assert_valid_cover_table(text)
        for lang in ('en', 'ja', 'zh'):
            self.assertIn('?book=sample&amp;lang=' + lang, table)
        self.assertIn('Closing paragraph.\n\nAnother paragraph.', text)

    def test_published_readmes_match_the_catalogue_on_covers_and_in_local_tables(self):
        root = catalog.ROOT / 'README.md'
        data = json.loads((catalog.ROOT / 'references/reading_editions.json').read_text())
        expected = [(slug, lang) for slug, book in data['books'].items() for lang in book['editions']]
        reader_urls = [catalog.bunko_link(book['id']) for book in data['books'].values()]
        self.assertNotIn(None, reader_urls)
        self.assertEqual(len(set(reader_urls)), len(reader_urls))
        self.assertEqual(set(catalog.NOTICES), set(catalog.PDF_TEXT))
        for locale in catalog.NOTICES:
            with self.subTest(locale=locale):
                path = root if locale == 'en' else root.parent / 'i18n' / f'README.{locale}.md'
                notice = catalog.language_notice(locale)
                text = path.read_text()
                self.assertIn(notice, text)
                self.assertIn('](#final-polished-translations)', notice)
                self.assertEqual(text.count('name="final-polished-translations"'), 1)
                self.assertIn(catalog.pdf_editions_block(data, locale), text)
                covers, table = text.split('<!-- polished-translations:start -->')
                self.assertIn(catalog.BUNKO + '?book=physics-classical-mechanics)', notice)
                self.assertEqual(re.findall(r'\]\((https://lachlan\.lazying\.art/Bunko/\?book=[\w-]+)\)', table),
                                 reader_urls)
                for section, separator in ((covers, '&amp;'), (table, '&')):
                    pattern = re.escape(catalog.READER) + r'\?book=([\w-]+)' + separator + r'lang=([\w-]+)'
                    self.assertCountEqual(re.findall(pattern, section), expected)
                self.assertEqual(text.count('readme-covers/'), root.read_text().count('readme-covers/'))
                self.assertNotIn('| 0/10 |', text)
                prefix = '' if locale == 'en' else '../'
                self.assertIn(catalog.APP_STORE, notice)
                self.assertIn(catalog.PLAY_STORE, notice)
                row = re.search(r'<p align="center">\n(.+)\n</p>', notice)[1]
                self.assertEqual(row.count('width="49%"'), 2)
                self.assertIn('physics-library.png', row)
                self.assertIn('quantum-mechanics.png', row)
                for asset in ('icon.png', 'physics-library.png', 'quantum-mechanics.png'):
                    self.assertIn(f'src="{prefix}figs/bunko/{asset}"', notice)
                    self.assertTrue((root.parent / 'figs/bunko' / asset).is_file())

    def test_zip_links_are_distinct_from_readme_navigation(self):
        codes = ('en', 'ja', 'zh-Hans', 'fr', 'es', 'de', 'zh-Hant', 'ko', 'vi', 'ru', 'ar')
        version = catalog.ZIP_VERSION
        for locale in catalog.NOTICES:
            with self.subTest(locale=locale):
                notice = catalog.language_notice(locale)
                self.assertIn(f']({catalog.RELEASES}/tag/{version})', notice)
                self.assertEqual(re.findall(r'\]\((https://[^)]+\.zip)\)', notice), [
                    f'{catalog.RELEASES}/download/{version}/leonardsusskind-{version}-{code}.zip'
                    for code in codes])

    def test_same_title_different_courses_and_unmapped_editions(self):
        row = {'titles': {'en': 'Cosmology'}, 'editions': {'en': {}}}
        data = {'books': {
            'old': dict(row, id='core--cosmology--2009_winter_legacy_cosmology'),
            'new': dict(row, id='core--cosmology--2013_winter_theoretical_minimum'),
            'other': dict(row, id='core--cosmology--2014_fall_other'),
        }}
        table = catalog.pdf_editions_block(data, 'en')
        self.assertIn('[Cosmology (2009 winter)](' + catalog.BUNKO + '?book=physics-cosmology-legacy)', table)
        self.assertIn('[Cosmology (2013 winter)](' + catalog.BUNKO + '?book=physics-cosmology)', table)
        self.assertIn('| Cosmology (2014 fall) | [Read](' + catalog.READER + '?book=other&lang=en)', table)
        self.assertEqual(table.count(catalog.BUNKO), 2)

    def test_pdf_table_shows_only_verified_reader_links_and_can_mark_completion(self):
        editions = self.data['books']['sample']['editions']
        editions.update({lang: {} for lang in catalog.pipeline.LANGS})
        self.assertIn('11 languages', catalog.pdf_editions_block(self.data, 'en'))
        del editions['ar']
        table = catalog.pdf_editions_block(self.data, 'en')
        self.assertIn('**9/10 translated PDFs published.**', table)
        self.assertIn('In preparation', table)
        for lang in ('en', 'ja', 'zh-Hant'):
            self.assertIn(f'[Read]({catalog.READER}?book=sample&lang={lang})', table)
        self.assertNotIn('lang=ar', table)
        self.assertNotIn('book.pdf', table)

    def test_publication_refreshes_localized_covers_and_tables_together(self):
        p = catalog.pipeline
        localized = self.root / 'i18n/README.zh-Hans.md'
        localized.parent.mkdir()
        localized.write_text(self.original)
        manifest = self.root / 'queue.json'
        manifest.write_text('{"books":[]}')
        with patch.object(p, 'ROOT', self.root), patch.object(p, 'MANIFEST', manifest), \
             patch.object(p, 'reading_catalog', return_value=self.data):
            p.update_readmes()
            before = localized.read_text()
            self.assertIn('希格斯玻色子 (2012年夏季)', before)
            self.assertIn('已发布 2/10', before)
            self.assertNotIn('lang=ar', before)
            self.data['books']['sample']['editions']['ar'] = {}
            p.update_readmes()
            for path in (self.readme, localized):
                self.assertIn('book=sample&amp;lang=ar', path.read_text())
                self.assertIn('book=sample&lang=ar', path.read_text())
            self.assertIn('已发布 3/10', localized.read_text())
            self.assertIn('](../references/POLISHED_TRANSLATIONS.md)', localized.read_text())
            del self.data['books']['sample']['editions']['ar']
            p.update_readmes()
            self.assertEqual(before, localized.read_text())

    def test_publisher_accepts_only_the_regenerated_readme(self):
        p = catalog.pipeline
        p.write(self.root / p.EDITION_CATALOG, self.data)
        generated = catalog.render_editions(self.original, 'en', self.data)
        with patch.object(p, 'ROOT', self.root), patch.object(p, 'validated_output', return_value=False), \
             patch.object(p.subprocess, 'check_output', side_effect=['', self.original] * 2) as git:
            self.readme.write_text(generated)
            with self.assertRaisesRegex(RuntimeError, 'unvalidated edition'):
                p.publish_book({'id': 'sample'}, ['ja'])
            self.readme.write_text(generated.replace('Opening paragraph.', 'Unrelated draft.'))
            with self.assertRaisesRegex(RuntimeError, 'Unrelated README changes'):
                p.publish_book({'id': 'sample'}, ['ja'])
            self.assertFalse(any(call.args[0][1] == 'add' for call in git.call_args_list))

    def test_every_validated_language_is_linked(self):
        self.data['books']['sample']['editions'].update({'fr': {}, 'zh-Hant': {}, 'ar': {}})
        table = self.assert_valid_cover_table(self.decorate())
        for lang in ('fr', 'zh-Hant', 'ar'):
            self.assertIn('?book=sample&amp;lang=' + lang, table)

    def test_existing_broken_annotation_is_repaired_idempotently(self):
        broken = self.original.replace(
            '    </td>', '\n      <!-- edition-links --><br><sub>old links</sub>'
            '<!-- /edition-links -->\n    </td>')
        self.readme.write_text(broken, encoding='utf-8')
        repaired = self.decorate()
        self.assert_valid_cover_table(repaired)
        self.assertNotIn('old links', repaired)
        self.assertEqual(self.decorate(), repaired)

    def test_only_available_languages_are_linked(self):
        self.data['books']['sample']['editions'] = {'en': {}}
        table = self.assert_valid_cover_table(self.decorate())
        self.assertIn('&amp;lang=en', table)
        self.assertNotIn('&amp;lang=ja', table)
        self.assertNotIn('&amp;lang=zh', table)

    def test_legacy_cover_cells_remain_unchanged(self):
        self.data['books'] = {}
        text = self.decorate()
        original_table = re.search(r'<table>.*?</table>', self.original, flags=re.S)[0]
        self.assertIn(original_table, text)
        self.assertNotIn('<!-- edition-links -->', text)

    @unittest.skipUnless(MarkdownIt, 'markdown-it-py required for CommonMark rendering check')
    def test_rendered_tables_preserve_every_cover_in_all_readmes(self):
        parser = MarkdownIt('commonmark')
        paths = [catalog.ROOT / 'README.md', *sorted((catalog.ROOT / 'i18n').glob('README.*.md'))]
        self.assertEqual(len(paths), 11)
        for path in paths:
            with self.subTest(readme=path.name):
                source = path.read_text(encoding='utf-8')
                raw, rendered = CoverImages(), CoverImages()
                raw.feed(source)
                rendered.feed(parser.render(source))
                self.assertGreaterEqual(len(raw.sources), 16)
                self.assertEqual(rendered.sources, raw.sources)
                for image in raw.sources:
                    self.assertTrue((path.parent / image).is_file(), image)


if __name__ == '__main__':
    unittest.main()
