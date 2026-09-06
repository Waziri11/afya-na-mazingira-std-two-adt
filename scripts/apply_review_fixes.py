#!/usr/bin/env python3
"""Apply the verified editorial fixes from the August 2026 review."""

from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("sw", "sw-TZ")


TEXT_UPDATES = {
    "pg008_im002": "Mazingira ya nyumbani na shambani yenye nyumba, miti na mazao. Kuna pikipiki, banda la kuku, ng’ombe karibu na maji, shamba la mahindi, migomba, mbuzi, kuku na mbwa.",
    "pg009_im002": "Paka wa rangi ya machungwa amekaa na anaangalia mbele.",
    "pg010_im002": "Picha a. Ng’ombe mwenye madoa meusi na meupe amesimama.",
    "pg013_im002": "Paka wa rangi ya machungwa amekaa na anaangalia mbele.",
    "pg014_im002": "Picha a. Ng’ombe mwenye madoa meusi na meupe amesimama.",
    "pg018_im002": "Picha 1 a. Watoto wanasimama pembeni ya kivuko cha zebra. Taa nyekundu ya watembea kwa miguu imewaka, hivyo wanasubiri.",
    "pg018_im003": "Picha 1 b. Watoto wanavuka barabara kwenye kivuko cha zebra wakati taa ya kijani ya watembea kwa miguu imewaka.",
    "pg018_im005": "Picha 2 b. Baada ya treni kupita, watoto wanavuka reli wakati kizuizi kimeinuliwa.",
    "pg018_im006": "Picha 3. Wanafunzi wanatembea kuelekea kituo cha basi.",
    "pg018_im007": "Picha 4. Magari yanaenda barabarani na waendesha baiskeli wanapita katika njia maalumu ya kuendeshea baiskeli.",
    "pg019_n0004": "Ni matendo gani umeyaona au umeyabaini katika picha 1-5?",
    "pg019_n0006": "Ni alama gani ya usalama barabarani umewahi kuiona au kukutana nayo?",
    "pg021_n0016": "Eleza tahadhari utakazochukua ukikutana na alama za usalama barabarani zifuatazo:",
    "pg022_im003": "Picha ya kwanza. Msichana anatupa taka kwenye pipa. Anaweka mazingira safi.",
    "pg022_im004": "Picha ya pili. Watoto wawili wanapita karibu na ukuta wenye alama ya hatari ya umeme. Alama hiyo inaonya watu wakae mbali na eneo hilo.",
    "pg023_im002": "Picha 3 a. Watoto wawili wanasimama mbele ya kibao cha kutokupita. Hawapaswi kuvuka katika eneo hilo.",
    "pg023_im003": "Picha 3 b. Watoto wanatembea pembeni ya barabara na wanaepuka sehemu yenye alama ya kutokupita. Wanapita njia salama.",
    "pg023_im004": "Picha 4 a. Mwanaume anafika benki akiwa na mkoba na akiongea kwa simu. Yuko mlangoni kuingia ndani.",
    "pg023_im005": "Picha 4 b. Mwanaume anaweka simu yake mfukoni ndani ya benki. Kibao kinaonyesha simu hairuhusiwi kutumiwa humo.",
    "pg029_n0002": "Maswali",
    "pg029_n0003": "1.",
    "pg029_n0004": "Taja majina ya vifaa vya kutunzia mazingira ulivyoviona katika picha a-p.",
    "pg029_n0005": "2.",
    "pg029_n0006": "Je, ni vifaa gani vingine vya kutunzia mazingira unavyovifahamu?",
}

CONTENTS_NUMBERS = {
    "pg003_n0006": "iv",
    "pg003_n0009": "vi",
    "pg003_n0012": "1",
    "pg003_n0015": "1",
    "pg003_n0018": "10",
    "pg003_n0021": "10",
    "pg003_n0024": "20",
    "pg003_n0027": "20",
}


def replace_data_text(source: str, text_id: str, value: str) -> str:
    escaped = re.escape(text_id)
    element_pattern = re.compile(
        rf'(<(?P<tag>[a-zA-Z0-9]+)\b[^>]*\bdata-id=["\']{escaped}["\'][^>]*>)(.*?)(</(?P=tag)>)',
        re.DOTALL,
    )
    match = element_pattern.search(source)
    if match:
        source = source[: match.start(3)] + value + source[match.end(3) :]
    image_pattern = re.compile(rf'<img\b(?=[^>]*\bdata-id=["\']{escaped}["\'])[^>]*>', re.DOTALL)
    match = image_pattern.search(source)
    if match:
        tag = match.group(0)
        safe_value = value.replace('"', "&quot;")
        if re.search(r'\balt=["\'][^"\']*["\']', tag):
            tag = re.sub(r'\balt=["\'][^"\']*["\']', f'alt="{safe_value}"', tag, count=1)
        else:
            tag = tag[:-1] + f' alt="{safe_value}">'
        source = source[: match.start()] + tag + source[match.end() :]
    return source


def remove_simple_element(source: str, text_id: str) -> str:
    pattern = re.compile(
        rf'<(?P<tag>[a-zA-Z0-9]+)\b[^>]*\bdata-id=["\']{re.escape(text_id)}["\'][^>]*>.*?</(?P=tag)>',
        re.DOTALL,
    )
    return pattern.sub("", source, count=1)


def update_localized_json() -> set[str]:
    removed_audio_ids: set[str] = set()
    for language in LANGUAGES:
        locale_dir = ROOT / "content" / "i18n" / language
        texts_path = locale_dir / "texts.json"
        audios_path = locale_dir / "audios.json"
        texts = json.loads(texts_path.read_text(encoding="utf-8"))
        audios = json.loads(audios_path.read_text(encoding="utf-8"))
        texts.update(TEXT_UPDATES)
        texts.update(CONTENTS_NUMBERS)

        for text_id, value in list(texts.items()):
            if ".indd" in value or re.fullmatch(r"\d{2}/\d{2}/\d{4}.*", value.strip()) or value.strip() == "FOR ONLINE READING ONLY":
                removed_audio_ids.add(text_id)
                audios.pop(text_id, None)

        for decorative_id in ("pg007_im003", "pg026_im003", "pg032_im003", "pg032_im004"):
            audios.pop(decorative_id, None)

        # This heading was introduced by extraction but is absent from the source PDF.
        texts["pg002_n0002"] = ""
        audios.pop("pg002_n0002", None)

        texts_path.write_text(json.dumps(texts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        audios_path.write_text(json.dumps(audios, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return removed_audio_ids


def update_html(removed_ids: set[str]) -> None:
    for path in sorted(ROOT.glob("*.html")):
        source = path.read_text(encoding="utf-8")
        original = source
        for text_id in removed_ids:
            source = remove_simple_element(source, text_id)
        for text_id, value in TEXT_UPDATES.items():
            if text_id.startswith(path.stem.split("_sec")[0]) or path.name == "index.html" and text_id.startswith("pg001_"):
                source = replace_data_text(source, text_id, value)

        # Decorative title artwork must not duplicate the real text in read-aloud mode.
        for decorative_id in ("pg007_im003", "pg026_im003", "pg032_im003", "pg032_im004"):
            pattern = re.compile(rf'<img\b(?=[^>]*\bdata-id=["\']{decorative_id}["\'])[^>]*>')
            match = pattern.search(source)
            if match:
                tag = match.group(0)
                tag = re.sub(r'\s+data-id=["\'][^"\']+["\']', "", tag, count=1)
                tag = re.sub(r'\s+alt=["\'][^"\']*["\']', "", tag, count=1)
                tag = tag[:-1] + ' alt="" aria-hidden="true">'
                source = source[: match.start()] + tag + source[match.end() :]

        if path.name == "pg002_sec001.html":
            source = remove_simple_element(source, "pg002_n0002")
            source = source.replace("<title>Hakimiliki - Afya na Mazingira</title>", "<title>Afya na Mazingira</title>")

        if path.name == "pg036_sec001.html":
            source = source.replace(
                '<h2 data-id="pg036_n0007" class="rounded-r-3xl bg-fuchsia-700 px-7 py-3 text-3xl font-bold text-white">',
                '<h2 data-id="pg036_n0007" class="rounded-r-3xl px-7 py-3 text-3xl font-bold text-white" style="display:block;background-color:#a21caf;color:#ffffff">',
            )

        if path.name == "pg011_sec001.html":
            source = re.sub(r'\s*<div class="mt-3 grid grid-cols-1 gap-3">.*?</div>', "", source, count=1, flags=re.DOTALL)
            source = source.replace(',"item-8":"","item-9":""', "")
        elif path.name == "pg026_sec001.html":
            source = source.replace(
                'class="relative mb-10 border-l-4 border-purple-600 bg-white px-8 py-8 max-lg:px-6 max-sm:px-5 max-sm:py-6"',
                'class="relative mb-10 rounded-[1.8rem] border-2 border-purple-600 bg-white px-8 py-8 max-lg:px-6 max-sm:px-5 max-sm:py-6"',
            )
            source = source.replace(
                'class="mb-5 text-3xl font-bold text-purple-700 max-sm:text-2xl" data-id="pg026_n0009"',
                'class="mb-5 inline-block rounded-[1.4rem] bg-purple-700 px-7 py-3 text-3xl font-bold text-white max-sm:text-2xl" data-id="pg026_n0009"',
            )
        elif path.name == "pg032_sec001.html":
            source = re.sub(r'<div class="overflow-hidden bg-white"><textarea\b.*?</textarea></div>', "", source, count=1, flags=re.DOTALL)

        source = re.sub(r'^[ \t]+$', "", source, flags=re.MULTILINE)
        if source != original:
            path.write_text(source, encoding="utf-8")


def add_contents_numbers() -> None:
    path = ROOT / "pg003_sec001.html"
    source = path.read_text(encoding="utf-8")
    if 'data-id="pg003_n0006"' not in source:
        pairs = [
            ("pg003_n0005", "pg003_n0006", "iv"),
            ("pg003_n0008", "pg003_n0009", "vi"),
            ("pg003_n0011", "pg003_n0012", "1"),
            ("pg003_n0014", "pg003_n0015", "1"),
            ("pg003_n0017", "pg003_n0018", "10"),
            ("pg003_n0020", "pg003_n0021", "10"),
            ("pg003_n0023", "pg003_n0024", "20"),
            ("pg003_n0026", "pg003_n0027", "20"),
        ]
        for title_id, number_id, number in pairs:
            pattern = re.compile(
                rf'(<li\b[^>]*>.*?data-id="{title_id}".*?<span class="flex-1 border-b-4 border-dotted border-neutral-700 mb-2"></span>)(\s*</li>)',
                re.DOTALL,
            )
            source, count = pattern.subn(
                rf'\1\n          <span data-id="{number_id}" class="shrink-0 font-bold text-neutral-800">{number}</span>\2',
                source,
                count=1,
            )
            if count != 1:
                raise RuntimeError(f"Could not add contents number {number_id}")
        path.write_text(source, encoding="utf-8")


def add_pg029_questions_and_bubbles() -> None:
    path = ROOT / "pg029_sec001.html"
    source = path.read_text(encoding="utf-8")
    if 'data-id="pg029_n0002"' not in source:
        marker = '<section data-section-type="text_and_images" data-section-id="pg029_sec001" class="space-y-8">'
        questions = (
            '<div class="rounded-[1.8rem] border-2 border-purple-300 bg-white px-7 py-6">'
            '<h1 class="mb-4 text-3xl font-bold text-purple-700" data-id="pg029_n0002">Maswali</h1>'
            '<ol class="space-y-3 text-2xl leading-relaxed max-sm:text-lg">'
            '<li class="flex gap-3"><span data-id="pg029_n0003">1.</span><span data-id="pg029_n0004">Taja majina ya vifaa vya kutunzia mazingira ulivyoviona katika picha a-p.</span></li>'
            '<li class="flex gap-3"><span data-id="pg029_n0005">2.</span><span data-id="pg029_n0006">Je, ni vifaa gani vingine vya kutunzia mazingira unavyovifahamu?</span></li>'
            '</ol></div>'
        )
        source = source.replace(marker, marker + questions, 1)
    # Put each speech bubble above its character and use real triangle elements;
    # these classes already exist in the compiled stylesheet on page 31.
    figure_pattern = re.compile(
        r'(<figure class="flex flex-col items-center gap-4">)'
        r'(?P<img><img\b[^>]+>)'
        r'(?P<caption><figcaption\b[^>]*data-id="(?P<id>pg029_n001[57])"[^>]*>.*?</figcaption>)'
        r'(</figure>)',
        re.DOTALL,
    )

    def reorder_figure(match: re.Match[str]) -> str:
        caption = re.sub(
            r'class="[^"]*"',
            'class="relative z-10 w-full rounded-2xl border-2 border-purple-300 bg-purple-50 p-4 text-center text-xl leading-relaxed max-sm:text-base"',
            match.group("caption"),
            count=1,
        )
        arrows = (
            '<span aria-hidden="true" class="-mt-4 block h-0 w-0 border-l-[18px] border-r-[18px] border-t-[28px] border-l-transparent border-r-transparent border-t-purple-300"></span>'
            '<span aria-hidden="true" class="-mt-[42px] mb-2 block h-0 w-0 border-l-[16px] border-r-[16px] border-t-[25px] border-l-transparent border-r-transparent border-t-purple-50"></span>'
        )
        return match.group(1) + caption + arrows + match.group("img") + match.group(5)

    source = figure_pattern.sub(reorder_figure, source)
    source = source.replace(
        'class="-mt-[42px] mb-2 block h-0 w-0',
        'style="margin-top:-42px" class="mb-2 block h-0 w-0',
    )
    path.write_text(source, encoding="utf-8")


def reorder_table_tts() -> None:
    path = ROOT / "pg032_sec002.html"
    source = path.read_text(encoding="utf-8")
    if 'id="table-tts-order"' in source:
        return
    ids = [
        "pg032_n0015", "pg032_n0022", "pg032_n0029", "pg032_n0036", "pg032_n0043", "pg032_n0050", "pg032_n0057",
        "pg032_n0017", "pg032_n0024", "pg032_n0031", "pg032_n0038", "pg032_n0045", "pg032_n0052", "pg032_n0059",
        "pg032_n0019", "pg032_n0026", "pg032_n0033", "pg032_n0040", "pg032_n0047", "pg032_n0054", "pg032_n0061",
    ]
    for text_id in ids:
        source = source.replace(f' data-id="{text_id}"', "", 1)
    hidden = '<div id="table-tts-order" class="sr-only">' + "".join(f'<span data-id="{text_id}"></span>' for text_id in ids) + '</div>'
    source = source.replace('<div class="rounded-[24px] border-2', hidden + '<div class="rounded-[24px] border-2', 1)
    path.write_text(source, encoding="utf-8")


def main() -> None:
    removed_ids = update_localized_json()
    update_html(removed_ids)
    add_contents_numbers()
    add_pg029_questions_and_bubbles()
    reorder_table_tts()
    print(f"Applied review fixes; suppressed {len(removed_ids)} production-metadata audio IDs.")


if __name__ == "__main__":
    main()
