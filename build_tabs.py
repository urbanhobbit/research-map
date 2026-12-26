#!/usr/bin/env python3
"""Build Emre Erdoğan's 3-tab research map site (Mosaic Themes, Mosaic All, Bubbles & Timeline)."""
from pathlib import Path
import build as rm_build

HERE = Path(__file__).resolve().parent
OUT = HERE / "site"

VIEWS = [
    (
        "mosaic",
        "Mozaik (Temalar)",
        "themes.yaml",
        "",
        "Tematik mozaik görünümü (<code>layout: partition</code> + <code>open: themes</code>): "
        "Bir temaya tıklayarak o temadaki tüm yayınları mozaik hücreleri halinde açabilirsiniz "
        "(<code>Esc</code> ile geri dönün).",
    ),
    (
        "mosaic-all",
        "Mozaik (Tümü)",
        "themes-partition-all.yaml",
        "mosaic-all",
        "Tüm yayınlar tek oval mozaikte (<code>layout: partition</code>): "
        "Bir hücrenin üzerine gelince bağlantılı yayınlar öne çıkar; tıklayınca özet ve bağlantı açılır.",
    ),
    (
        "bubbles",
        "Baloncuklar & Zaman Çizelgesi",
        "themes-bubbles.yaml",
        "bubbles",
        "Tematik baloncuklar ve benzerlik bağlantıları (<code>layout: bubbles</code>): "
        "Sağ alttan <strong>Timeline</strong> görünümüne geçerek 1998–2026 kronolojisini görebilirsiniz.",
    ),
]


def main():
    for key, name, tf, sub, _ in VIEWS:
        rm_build.build(HERE / "papers.yaml", HERE / tf, OUT / sub)

    tabs = (
        '<div class="tabs" role="tablist">'
        + "".join(
            f'<button type="button" role="tab" id="tab-{k}" aria-controls="panel-{k}" data-tab="{k}">{n}</button>'
            for k, n, _, _, _ in VIEWS
        )
        + "</div>\n"
        + "".join(
            f'<div class="panel" role="tabpanel" id="panel-{k}" aria-labelledby="tab-{k}" hidden>'
            f'<p class="note">{note}</p><div data-research-map></div></div>\n'
            for k, _, _, _, note in VIEWS
        )
        + "".join(
            f'<script src="{sub + "/" if sub else ""}research-map.js"></script>\n'
            for _, _, _, sub, _ in VIEWS
        )
        + rm_build.TABS_JS
    )

    page = (OUT / "index.html").read_text(encoding="utf-8")
    page = page.replace('<script src="research-map.js"></script>\n', tabs, 1).replace(
        "</style>", rm_build.TABS_CSS + "</style>", 1
    )
    (OUT / "index.html").write_text(page, encoding="utf-8")
    print(f"3-tab research map built -> {OUT / 'index.html'}")


if __name__ == "__main__":
    main()
