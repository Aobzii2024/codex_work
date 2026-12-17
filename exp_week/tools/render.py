from pathlib import Path

import shutil

import pymupdf as fitz
from PIL import Image

root = Path(__file__).resolve().parents[1]
here = root / "build"
here.mkdir(exist_ok=True)


def word(src, out):
    import win32com.client as com

    app = com.DispatchEx("Word.Application")
    app.Visible = False
    app.DisplayAlerts = 0
    try:
        doc = app.Documents.Open(
            str(src.resolve()),
            ReadOnly=True,
            AddToRecentFiles=False,
            Visible=False,
            ConfirmConversions=False,
        )
        try:
            doc.Repaginate()
            for sec in doc.Sections:
                for f in sec.Footers:
                    if f.Exists:
                        f.Range.Fields.Update()
            doc.ExportAsFixedFormat(str(out.resolve()), 17, OpenAfterExport=False)
        finally:
            doc.Close(0)
    finally:
        app.Quit(0)


def inspect(src, tag):
    pdf = fitz.open(src)
    out = here / tag
    out.mkdir(exist_ok=True)
    import math

    print(src, len(pdf))
    for ix, page in enumerate(pdf):
        pix = page.get_pixmap(matrix=fitz.Matrix(1.32, 1.32), alpha=False)
        pix.save(str(out / f"{ix + 1:02}.png"))
        txt = page.get_text()
        (out / f"{ix + 1:02}.txt").write_text(txt, "utf8")
        print(
            ix + 1, len(txt), txt[:40].replace("\n", " "), txt[-28:].replace("\n", " ")
        )
    for ix in range(0, len(pdf), 12):
        thumb = Image.new(
            "RGB", (4 * 280, math.ceil(min(12, len(pdf) - ix) / 4) * 405), "#c0c8d2"
        )
        for i in range(ix, min(ix + 12, len(pdf))):
            im = Image.open(out / f"{i + 1:02}.png")
            im.thumbnail((275, 398))
            thumb.paste(im, ((i - ix) % 4 * 280, (i - ix) // 4 * 405))
        thumb.save(out / f"check{ix // 12}.jpg", quality=88)
    pdf.close()


if __name__ == "__main__":
    # 使用副本，避免原模板在 Word 打开时出现文件占用提示。
    template = here / "template.docx"
    shutil.copyfile(root / "materials" / "03-算法与数据结构设计-报告模板.docx", template)
    word(template, here / "template.pdf")
    with fitz.open(here / "template.pdf") as pdf:
        pdf[1].get_pixmap(matrix=fitz.Matrix(1.32, 1.32), alpha=False).save(
            str(here / "score.png")
        )
    word(here / "02-实验报告.docx", here / "final.pdf")
    inspect(here / "final.pdf", "final")
    inspect(here / "04-导读与验收讲解.pdf", "guide")
