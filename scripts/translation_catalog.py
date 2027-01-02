#!/usr/bin/env python3
"""Derive multilingual reading links from verified outputs, never planned editions."""
import argparse
import html
import json
from pathlib import Path
import re
from typing import NamedTuple
from urllib.parse import urlencode

import polished_translation as pipeline

ROOT = Path(__file__).resolve().parents[1]
READER = pipeline.PDF_READER

CITATION_LABELS = {
    'en': ('Citation and Support', 'Cite these independent companion notes, not the original lectures:'),
    'ja': ('引用と支援', '以下は独立した補助講義ノートの引用情報です。元の講義は別途引用してください。'),
    'zh-Hans': ('引用与支持', '以下引用信息适用于独立编写的配套讲义，原始讲座请另行引用。'),
    'zh-Hant': ('引用與支持', '以下引用資訊適用於獨立編寫的配套講義，原始講座請另行引用。'),
    'ar': ('الاستشهاد والدعم', 'هذه بيانات الاستشهاد بالملاحظات المستقلة؛ يُرجى الاستشهاد بالمحاضرات الأصلية بصورة منفصلة.'),
    'de': ('Zitation und Unterstützung', 'Diese Angabe zitiert die unabhängigen Begleitnotizen; die Originalvorlesungen bitte gesondert zitieren.'),
    'es': ('Cita y apoyo', 'Esta referencia corresponde a los apuntes independientes; cita las conferencias originales por separado.'),
    'fr': ('Citation et soutien', 'Cette référence concerne les notes indépendantes ; citez les conférences originales séparément.'),
    'ko': ('인용 및 후원', '독립적으로 편집한 보조 강의 노트의 인용 정보입니다. 원래 강의는 별도로 인용해 주세요.'),
    'ru': ('Цитирование и поддержка', 'Эта ссылка относится к независимым сопроводительным заметкам; исходные лекции цитируйте отдельно.'),
    'vi': ('Trích dẫn và hỗ trợ', 'Thông tin này dành cho ghi chú đồng hành độc lập; vui lòng trích dẫn riêng các bài giảng gốc.'),
}


def citation_block(locale):
    heading, explanation = CITATION_LABELS[locale]
    prefix = '' if locale == 'en' else '../'
    return ('<!-- reading-citation:start -->\n## ' + heading + '\n\n' + explanation
            + '\n\n[CITATION.cff](' + prefix + 'CITATION.cff) · '
            '[GitHub Sponsors](https://github.com/sponsors/lachlanchen)\n\n'
            '```bibtex\n@software{lazyingart_susskind_companion_notes,\n'
            '  author = {{LazyingArt contributors}},\n'
            '  title = {Leonard Susskind Lecture Notes: Independent Multilingual Companion Editions},\n'
            '  url = {https://github.com/lachlanchen/leonardsusskind}\n}\n```\n'
            '<!-- reading-citation:end -->\n')

NOTICES = {
    'en': ('Books by Language',
         '16 books from the *Theoretical Minimum* and related lectures. [Choose a PDF by book and language]({table}), or [open the online PDF reader]({reader}).',
         'Read in Bunko', 'Open [Classical Mechanics]({example}) and choose chapter 3. Select two languages in Settings to see how each describes stationary action. Reading on the web is free. The apps below are paid.'),
    'ja': ('言語別の書籍',
         '『Theoretical Minimum』と関連講義の全16冊。[書名と言語からPDFを選ぶ]({table})、または[ブラウザーで読む]({reader})。',
         'Bunkoで読む', '[古典力学]({example})の第3章を開き、設定で2言語を選ぶと、作用の停留についての説明を読み比べられます。ウェブ版での閲覧は無料です。下記のアプリは有料です。'),
    'zh-Hans': ('按语言阅读',
         '《Theoretical Minimum》及相关讲座共 16 册。[按书名和语言选择 PDF]({table})，或[在线阅读]({reader})。',
         '在 Bunko 中阅读', '打开《[经典力学]({example})》第 3 章，在设置里选两种语言，对照着读一读作用量取驻值是什么意思。网页版可以免费阅读，下面的应用需要付费购买。'),
    'zh-Hant': ('依語言閱讀',
         '《Theoretical Minimum》及相關講座共 16 冊。[依書名與語言選擇 PDF]({table})，或[線上閱讀]({reader})。',
         '在 Bunko 閱讀', '打開《[經典力學]({example})》第 3 章，在設定裡選兩種語言，對照著讀「作用量取駐值」是什麼意思。網頁版可免費閱讀，以下 App 需付費購買。'),
    'de': ('Bücher nach Sprache',
         '16 Bücher zu *Theoretical Minimum* und verwandten Vorlesungen. [PDF nach Buch und Sprache wählen]({table}) oder [im Browser lesen]({reader}).',
         'In Bunko lesen', 'Öffnen Sie [Klassische Mechanik]({example}) und wählen Sie Kapitel 3. Wählen Sie in den Einstellungen zwei Sprachen, um die Erklärungen zur stationären Wirkung zu vergleichen. Das Lesen im Browser ist kostenlos. Die Apps sind kostenpflichtig.'),
    'es': ('Libros por idioma',
         '16 libros de *Theoretical Minimum* y cursos relacionados. [Elige un PDF por libro e idioma]({table}) o [lee en el navegador]({reader}).',
         'Lee en Bunko', 'Abre [Mecánica clásica]({example}) y elige el capítulo 3. Selecciona dos idiomas en los ajustes para comparar cómo se explica la acción estacionaria. Leer en la web es gratis. Las aplicaciones de las tiendas son de pago.'),
    'fr': ('Livres par langue',
         '16 livres issus de *Theoretical Minimum* et de cours connexes. [Choisir un PDF par livre et par langue]({table}) ou [lire dans le navigateur]({reader}).',
         'Lire dans Bunko', 'Ouvrez [Mécanique classique]({example}) au chapitre 3. Choisissez deux langues dans les réglages pour comparer les explications du principe de l’action stationnaire. La lecture en ligne est gratuite. Les applications ci-dessous sont payantes.'),
    'ko': ('언어별 도서',
         '*Theoretical Minimum*과 관련 강의 16권. [책과 언어별로 PDF 선택]({table}) 또는 [브라우저에서 읽기]({reader}).',
         'Bunko에서 읽기', '[고전역학]({example})에서 3장을 열어 보세요. 설정에서 두 언어를 고르면 정지작용을 각 언어로 어떻게 설명하는지 비교하며 읽을 수 있습니다. 웹에서 읽기는 무료이며 아래 앱은 유료입니다.'),
    'ru': ('Книги по языкам',
         '16 книг по курсу *Theoretical Minimum* и смежным лекциям. [Выбрать PDF по книге и языку]({table}) или [открыть в браузере]({reader}).',
         'Читайте в Bunko', 'Откройте [книгу по классической механике]({example}) и перейдите к главе 3. Выберите в настройках два языка, чтобы сравнить объяснения принципа стационарного действия. В браузере можно читать бесплатно. Приложения в магазинах платные.'),
    'vi': ('Sách theo ngôn ngữ',
         '16 cuốn từ *Theoretical Minimum* và các bài giảng liên quan. [Chọn PDF theo sách và ngôn ngữ]({table}) hoặc [đọc trên trình duyệt]({reader}).',
         'Đọc trong Bunko', 'Mở [Cơ học cổ điển]({example}) và chọn chương 3. Trong phần cài đặt, chọn hai ngôn ngữ để đối chiếu cách giải thích nguyên lý tác dụng dừng. Bạn có thể đọc miễn phí trên web. Các ứng dụng bên dưới có tính phí.'),
    'ar': ('الكتب حسب اللغة',
         '16 كتاباً من سلسلة *Theoretical Minimum* ومحاضرات ذات صلة. [اختر ملف PDF بحسب الكتاب واللغة]({table}) أو [اقرأ في المتصفح]({reader}).',
         'اقرأ في Bunko', 'افتح كتاب [الميكانيكا الكلاسيكية]({example}) واختر الفصل الثالث. حدّد لغتين في الإعدادات لمقارنة شرح مبدأ الفعل الساكن فيهما. القراءة على الويب مجانية، والتطبيقات أدناه مدفوعة.'),
}

BUNKO = "https://lachlan.lazying.art/Bunko/"
APP_STORE = "https://apps.apple.com/app/id6815137919"
PLAY_STORE = "https://play.google.com/store/apps/details?id=art.lazying.bunko"

# Match the edition ID to the translations reference in each published
# bunko-books/books/physics-*/rights.json. Different courses can share a title.
BUNKO_EDITIONS = {
    'core--classical_mechanics--2011_fall_theoretical_minimum': 'physics-classical-mechanics',
    'core--cosmology--2009_winter_legacy_cosmology': 'physics-cosmology-legacy',
    'core--cosmology--2013_winter_theoretical_minimum': 'physics-cosmology',
    'core--general_relativity--2012_fall_theoretical_minimum': 'physics-general-relativity',
    'core--quantum_mechanics--2012_winter_theoretical_minimum_alt_title': 'physics-quantum-mechanics',
    'core--special_relativity--2012_spring_theoretical_minimum': 'physics-special-relativity',
    'core--statistical_mechanics--2013_spring_theoretical_minimum': 'physics-statistical-mechanics',
    'supplementary--advanced_quantum_mechanics--2013_fall': 'physics-advanced-quantum-mechanics',
    'supplementary--cosmology_and_black_holes--2011_winter_topics_in_string_theory': 'physics-cosmology-and-black-holes',
    'supplementary--higgs_boson--2012_summer': 'physics-higgs-boson',
    'supplementary--particle_physics_1_basic_concepts--2009_fall': 'physics-particle-physics-1',
    'supplementary--particle_physics_2_standard_model--2010_winter': 'physics-particle-physics-2',
    'supplementary--particle_physics_3_supersymmetry_and_grand_unification--2010_spring': 'physics-particle-physics-3',
    'supplementary--quantum_entanglement--2006_fall_part_1': 'physics-quantum-entanglement-1',
    'supplementary--quantum_entanglement--2006_fall_part_3': 'physics-quantum-entanglement-3',
    'supplementary--string_theory--2010_fall_string_theory_and_m_theory': 'physics-string-theory-and-m-theory',
}

RELEASES = 'https://github.com/lachlanchen/leonardsusskind/releases'
ZIP_VERSION = 'v1.2.0'
# The tagged collection stays fixed even when a new language enters the live reader.
ZIP_LANGUAGES = ('en', 'ja', 'zh', 'fr', 'es', 'de', 'zh-Hant', 'ko', 'vi', 'ru', 'ar')
ZIP_LABELS = {
    'en': 'Download all 16 books in one language',
    'ja': '言語別に全16冊をダウンロード',
    'zh-Hans': '按语言下载全套 16 册',
    'zh-Hant': '依語言下載全套 16 冊',
    'fr': 'Télécharger les 16 livres dans la langue de votre choix',
    'es': 'Descarga los 16 libros en el idioma que elijas',
    'de': 'Alle 16 Bücher in einer Sprache herunterladen',
    'ko': '언어별로 16권 모두 다운로드',
    'vi': 'Tải cả 16 cuốn theo ngôn ngữ',
    'ru': 'Скачать все 16 книг на выбранном языке',
    'ar': 'نزّل الكتب الـ16 كلها بلغة واحدة',
}

SCREENSHOT_LABELS = {
    'en': ('Leonard Susskind’s books on the Physics shelf', 'Quantum Mechanics: orthogonality in English and Chinese'),
    'ja': ('物理学の本棚に並ぶレナード・サスキンドの講義ノート', '量子力学：英語と中国語で読む直交性の解説'),
    'zh-Hans': ('物理书架上的伦纳德·萨斯坎德讲义', '量子力学：正交性的中英对照讲解'),
    'zh-Hant': ('物理書架上的李奧納德·薩斯坎德講義', '量子力學：正交性的中英對照說明'),
    'fr': ('Les livres de Leonard Susskind dans la section Physique', 'Mécanique quantique : l’orthogonalité en anglais et en chinois'),
    'es': ('Libros de Leonard Susskind en la sección de física', 'Mecánica cuántica: ortogonalidad en inglés y chino'),
    'de': ('Leonard Susskinds Bücher im Physikregal', 'Quantenmechanik: Orthogonalität auf Englisch und Chinesisch'),
    'ko': ('물리학 서가의 레너드 서스킨드 강의록', '양자역학: 영어와 중국어로 읽는 직교성'),
    'vi': ('Sách của Leonard Susskind trên kệ Vật lý', 'Cơ học lượng tử: tính trực giao bằng tiếng Anh và tiếng Trung'),
    'ru': ('Книги Леонарда Сасскинда в разделе физики', 'Квантовая механика: ортогональность на английском и китайском'),
    'ar': ('كتب ليونارد سسكيند في قسم الفيزياء', 'ميكانيكا الكم: التعامد بالإنجليزية والصينية'),
}


EDITION_LABELS = {'en': 'English', **{
    lang: spec['label'] for lang, spec in pipeline.LANGUAGE_SPECS.items()}}


class EditionText(NamedTuple):
    heading: str
    book: str
    read: str
    pending: str
    notes: str
    complete: str
    partial: str
    instructions: str


PDF_TEXT = {
    'en': EditionText('PDF Editions', 'Book', 'Read', 'In preparation', 'Edition notes',
        'All {books} books are available in {languages} languages, including English.',
        '{published}/{total} translated PDFs published.',
        'Open a linked title to compare languages in Bunko Web. Choose a language in the same row to read or download the PDF.'),
    'ja': EditionText('PDF版一覧', '書名', '読む', '準備中', '各版について',
        '全{books}冊を英語を含む{languages}言語で読めます。', '翻訳版PDFは全{total}点のうち{published}点を公開中です。',
        '書名のリンクから Bunko ウェブ版で複数の言語を読み比べられます。同じ行で言語を選ぶと、PDF を閲覧・ダウンロードできます。'),
    'zh-Hans': EditionText('PDF 版本', '书名', '阅读', '准备中', '版本说明',
        '全套 {books} 册均提供包括英语在内的 {languages} 种语言版本。', '已发布 {published}/{total} 份译本 PDF。',
        '点书名可在 Bunko 网页版对照阅读。要阅读或下载 PDF，请在同一行选择语言。'),
    'zh-Hant': EditionText('PDF 版本', '書名', '閱讀', '準備中', '版本說明',
        '全套 {books} 冊均提供含英文在內的 {languages} 種語言版本。', '已發布 {published}/{total} 份譯本 PDF。',
        '點選書名可在 Bunko 網頁版對照閱讀。若要閱讀或下載 PDF，請在同一列選擇語言。'),
    'fr': EditionText('Éditions PDF', 'Livre', 'Lire', 'En préparation', 'Notes sur les éditions',
        'Les {books} livres sont disponibles en {languages} langues, dont l’anglais.',
        'Traductions publiées au format PDF : {published}/{total}.',
        'Cliquez sur un titre pour comparer les langues dans Bunko Web. Sur la même ligne, choisissez une langue pour lire ou télécharger le PDF.'),
    'es': EditionText('Ediciones en PDF', 'Libro', 'Leer', 'En preparación', 'Notas sobre las ediciones',
        'Los {books} libros están disponibles en {languages} idiomas, incluido el inglés.',
        'Traducciones publicadas en PDF: {published}/{total}.',
        'Abre el título enlazado para leer en varios idiomas en Bunko Web. Elige un idioma en la misma fila para leer o descargar el PDF.'),
    'de': EditionText('PDF-Ausgaben', 'Buch', 'Lesen', 'In Vorbereitung', 'Hinweise zu den Ausgaben',
        'Alle {books} Bücher sind in {languages} Sprachen verfügbar, darunter Englisch.',
        'Veröffentlichte PDF-Übersetzungen: {published}/{total}.',
        'Über den verlinkten Buchtitel können Sie in Bunko Web mehrere Sprachen vergleichen. Wählen Sie in derselben Zeile eine Sprache, um das PDF zu lesen oder herunterzuladen.'),
    'ko': EditionText('PDF판', '책 제목', '읽기', '준비 중', '판본 안내',
        '총 {books}권 모두 영어를 포함한 {languages}개 언어로 읽을 수 있습니다.',
        '번역본 PDF 공개 현황: {published}/{total}.',
        '책 제목을 누르면 Bunko 웹에서 여러 언어로 대조해 읽을 수 있습니다. 같은 행에서 언어를 선택하면 PDF를 읽거나 내려받을 수 있습니다.'),
    'vi': EditionText('Các bản PDF', 'Tên sách', 'Đọc', 'Đang biên soạn', 'Thông tin về các ấn bản',
        'Cả {books} cuốn đều có bản PDF bằng {languages} ngôn ngữ, bao gồm tiếng Anh.',
        'Đã xuất bản {published}/{total} bản dịch PDF.',
        'Chọn tên sách để đọc đối chiếu các ngôn ngữ trên Bunko Web. Chọn một ngôn ngữ ở cùng hàng để đọc hoặc tải tệp PDF.'),
    'ru': EditionText('Издания в PDF', 'Книга', 'Читать', 'Готовится', 'Об изданиях',
        'Все {books} книг доступны на {languages} языках, включая английский.',
        'Опубликовано переводов в формате PDF: {published}/{total}.',
        'Нажмите на название книги, чтобы сравнить тексты на разных языках в Bunko Web. Выберите язык в той же строке, чтобы прочитать или скачать PDF.'),
    'ar': EditionText('إصدارات PDF', 'الكتاب', 'اقرأ', 'قيد الإعداد', 'ملاحظات على الإصدارات',
        'تتوفر الكتب الـ{books} جميعها بـ{languages} لغة، منها الإنجليزية.',
        'الترجمات المنشورة بصيغة PDF: {published}/{total}.',
        'اختر عنوان الكتاب لمقارنة النصوص بلغات مختلفة على Bunko Web. اختر لغة في الصف نفسه لقراءة ملف PDF أو تنزيله.'),
}


def catalog():
    return pipeline.reading_catalog(pipeline.read(pipeline.MANIFEST)['books'], pipeline.status())


def bunko_link(edition_id):
    book = BUNKO_EDITIONS.get(edition_id)
    return BUNKO + '?' + urlencode({'book': book}) if book else None


def language_notice(locale):
    heading, description, app_heading, app_description = NOTICES[locale]
    example = bunko_link('core--classical_mechanics--2011_fall_theoretical_minimum')
    shelf, reader = SCREENSHOT_LABELS[locale]
    prefix = '' if locale == 'en' else '../'
    table = '#final-polished-translations'
    assets = prefix + 'figs/bunko/'
    bundle = f'{RELEASES}/download/{ZIP_VERSION}/leonardsusskind-{ZIP_VERSION}-'
    downloads = [f'[{EDITION_LABELS[lang]}]({bundle}{"zh-Hans" if lang == "zh" else lang}.zip)'
                 for lang in ZIP_LANGUAGES]
    return (
        f'<!-- reading-languages:start -->\n## {heading}\n\n'
        + description.format(table=table, reader=READER) + '\n\n'
        + f'**[{ZIP_LABELS[locale]}]({RELEASES}/tag/{ZIP_VERSION})** (ZIP, 310-407 MiB)\n\n'
        + ' · '.join(downloads) + '\n\n'
        + f'## {app_heading}\n\n'
        + f'<a href="{BUNKO}"><img src="{assets}icon.png" alt="Bunko" width="72"></a>\n\n'
        + app_description.format(example=example) + '\n\n'
        + f'**[App Store]({APP_STORE})** · **[Google Play]({PLAY_STORE})** · [Bunko Web]({BUNKO})\n\n'
        + '<p align="center">\n'
        + f'<a href="{APP_STORE}"><img src="{assets}physics-library.png" alt="{html.escape(shelf)}" width="49%"></a> '
        + f'<a href="{PLAY_STORE}"><img src="{assets}quantum-mechanics.png" alt="{html.escape(reader)}" width="49%"></a>\n'
        + '</p>\n<!-- reading-languages:end -->')


def edition_links(slug, row):
    return {lang: READER + '?' + urlencode({'book': slug, 'lang': lang})
            for lang in EDITION_LABELS if lang in row['editions']}


def pdf_editions_block(data, locale):
    words = PDF_TEXT[locale]
    title_lang = 'zh' if locale == 'zh-Hans' else locale
    table = ['| ' + words.book + ' | ' + ' | '.join(EDITION_LABELS.values()) + ' |',
             '| --- |' + ' --- |' * len(EDITION_LABELS)]
    books = data['books']
    published = 0
    for slug, row in books.items():
        links = edition_links(slug, row)
        cells = [f'[{words.read}]({links[lang]})' if lang in links else words.pending
                 for lang in EDITION_LABELS]
        published += sum(lang in links for lang in pipeline.LANGS)
        title = row['titles'].get(title_lang, row['titles']['en']).replace('|', r'\|')
        term = '_'.join(row['id'].split('--')[-1].split('_')[:2])
        session = term.replace('_', ' ') if locale == 'en' else pipeline.localized_track(term, title_lang)
        label = f'{title} ({session})'
        reader = bunko_link(row['id'])
        if reader:
            label = f'[{label}]({reader})'
        table.append(f'| {label} | ' + ' | '.join(cells) + ' |')
    total = len(books) * len(pipeline.LANGS)
    summary = (words.complete if total and published == total else words.partial).format(
        books=len(books), languages=len(EDITION_LABELS), published=published, total=total)
    prefix = '' if locale == 'en' else '../'
    return ('<!-- polished-translations:start -->\n<a name="final-polished-translations"></a>\n\n'
            f'## {words.heading}\n\n**{summary}**\n\n{words.instructions}\n\n'
            + '\n'.join(table) + f'\n\n[{words.notes}]({prefix}references/POLISHED_TRANSLATIONS.md)\n'
            '<!-- polished-translations:end -->')


def render_editions(text, locale, data):
    """Refresh cover links and the local PDF table from the same verified snapshot."""
    def annotate(match):
        cell = re.sub(r'\s*<!-- edition-links -->.*?<!-- /edition-links -->', '', match[0], flags=re.S)
        link = re.search(r'leonardsusskind-reader\.html\?book=([^"&]+)', cell)
        if not link or link[1] not in data['books']:
            return cell
        urls = edition_links(link[1], data['books'][link[1]])
        links = [f'<a href="{html.escape(url)}">{EDITION_LABELS[lang]}</a>' for lang, url in urls.items()]
        annotation = '\n      <!-- edition-links --><br><sub>' + ' · '.join(links) + '</sub><!-- /edition-links -->\n    '
        # A blank line ends the GFM HTML block; indented rows then become code.
        return re.sub(r'\s*</td>$', lambda _: annotation + '</td>', cell)

    text = re.sub(r'<td align="center">.*?</td>', annotate, text, flags=re.S)
    block = pdf_editions_block(data, locale)
    marker = r'<!-- polished-translations:start -->.*?<!-- polished-translations:end -->'
    if '<!-- polished-translations:start -->' not in text:
        return text.rstrip() + '\n\n' + block + '\n'
    return re.sub(marker, lambda _: block, text, flags=re.S)


def decorate_readmes():
    data = catalog()
    pipeline.write(ROOT / 'references/reading_editions.json', data)
    for path in [ROOT / 'README.md', *sorted((ROOT / 'i18n').glob('README.*.md'))]:
        locale = 'en' if path.parent == ROOT else path.name[7:-3]
        block = language_notice(locale)
        text = path.read_text()
        text = '\n'.join(
            '[Bunko](https://lachlan.lazying.art/Bunko/)'
            if 'https://apps.apple.com/us/app/bunko-classics-with-ruby/' in line
            and 'https://lachlan.lazying.art/Bunko/' in line else line
            for line in text.split('\n'))
        text = re.sub(r'\n*<!-- reading-languages:start -->.*?<!-- reading-languages:end -->\n*', '\n\n', text, flags=re.S)
        text = re.sub(r'(^# [^\n]+\n)', lambda m: m[0] + '\n' + block + '\n', text, count=1, flags=re.M)
        text = render_editions(text, locale, data)
        text = re.sub(r'\n*<!-- reading-citation:start -->.*?<!-- reading-citation:end -->\n*', '\n\n', text, flags=re.S)
        text = text.rstrip() + '\n\n' + citation_block(locale)
        pipeline.textwrite(path, re.sub(r'^[ \t]+$', '', text, flags=re.M))
    return data


def sync_reader(data, path):
    text = path.read_text()
    block = '<!-- reading-editions:start -->\n<script id="reading-editions" type="application/json">' + json.dumps(data, ensure_ascii=False).replace('<', '\\u003c') + '</script>\n<!-- reading-editions:end -->'
    if '<!-- reading-editions:start -->' in text:
        text = re.sub(r'<!-- reading-editions:start -->.*?<!-- reading-editions:end -->', lambda m: block, text, flags=re.S)
    else:
        text = text.replace('    <script>\n', block + '\n    <script>\n', 1)
    pipeline.textwrite(path, text)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reader', type=Path)
    args = parser.parse_args()
    data = decorate_readmes()
    if args.reader:
        sync_reader(data, args.reader)
