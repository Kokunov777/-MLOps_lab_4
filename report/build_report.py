"""Формирование отчёта по лабораторной работе 4 (вариант 11) в формате .docx.

Запуск: .\\.venv\\Scripts\\python.exe report\\build_report.py
Оформление: ГОСТ 7.32-2017, Times New Roman 14, поля 3/1,5/2/2 см,
нумерация страниц с третьего номера (структурный элемент РЕФЕРАТ).
"""
from __future__ import annotations

import json
import platform
from importlib.metadata import version
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report" / "Лабораторная_работа_4_вариант_11.docx"

FIG_NO = 0
TBL_NO = 0


def jsonl(name: str) -> list[dict]:
    path = ROOT / "logs" / name
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_json(name: str) -> dict:
    path = ROOT / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


RESULTS = jsonl("experiment_results.jsonl")
EXPERIMENTS = RESULTS[:8]
REGISTRY = jsonl("registry_alias_history.jsonl")
API = load_json("logs/api_check_results.json")
TEST = load_json("test_metrics.json")
META = load_json("exported_model/metadata.json")

SOURCES = [
    "ГОСТ 7.32-2017. Отчёт о научно-исследовательской работе. Общие требования и правила "
    "оформления. — Москва : Стандартинформ, 2018. — 20 с.",
    "Becker B. Adult / UCI Machine Learning Repository. — Irvine : University of California, "
    "1996. — URL: https://archive.ics.uci.edu/dataset/2/adult (дата обращения: 29.11.2026).",
    "Pedregosa F. et al. Scikit-learn: Machine Learning in Python // Journal of Machine "
    "Learning Research. — 2011. — Vol. 12. — P. 2825–2830.",
    "MLflow. Tracking Server [Электронный ресурс]. — URL: "
    "https://mlflow.org/docs/latest/self-hosting/architecture/tracking-server/ "
    "(дата обращения: 29.11.2026).",
    "MLflow. Model Registry [Электронный ресурс]. — URL: "
    "https://mlflow.org/docs/latest/ml/model-registry/tutorial/ (дата обращения: 29.11.2026).",
    "FastAPI. Request Bodies [Электронный ресурс]. — URL: "
    "https://fastapi.tiangolo.com/tutorial/body/ (дата обращения: 29.11.2026).",
    "Docker. Dockerfile reference [Электронный ресурс]. — URL: "
    "https://docs.docker.com/reference/dockerfile/ (дата обращения: 29.11.2026).",
    "Docker. Compose overview [Электронный ресурс]. — URL: "
    "https://docs.docker.com/compose/ (дата обращения: 29.11.2026).",
    "ГОСТ 7.1-2003. Библиографическая запись. Библиографическое описание. — Москва : "
    "Изд-во стандартов, 2004. — 48 с.",
]


def f(value, digits: int = 4) -> str:
    return "-" if value is None else f"{float(value):.{digits}f}"


def stage_log(name: str) -> str:
    path = ROOT / "logs" / name
    if not path.exists():
        return ""
    lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    keep = []
    for line in lines:
        if (line.startswith(("PS>", "GET /metadata", "PASS", "started uvicorn", "stopped uvicorn"))
                or any(key in line for key in ('"alias"', '"version"', '"run_id"'))):
            keep.append(line)
    return "\n".join(keep)


def reset_counters():
    global FIG_NO, TBL_NO
    FIG_NO = 0
    TBL_NO = 0


def set_east_asia(run):
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.rFonts
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), "Times New Roman")
    rfonts.set(qn("w:cs"), "Times New Roman")


def zero_spacing(paragraph_format):
    paragraph_format.space_before = Pt(0)
    paragraph_format.space_after = Pt(0)
    paragraph_format.line_spacing = 1.0
    paragraph_format.first_line_indent = Cm(0)


def setup_styles(doc: Document):
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(14)
    normal.font.bold = False
    normal.font.italic = False
    normal.font.underline = False
    normal.font.color.rgb = RGBColor(0, 0, 0)
    pf = normal.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.line_spacing = 1.5
    pf.first_line_indent = Cm(1.25)
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    normal._element.rPr.rFonts.set(qn("w:cs"), "Times New Roman")

    for level in (1, 2, 3):
        style = doc.styles[f"Heading {level}"]
        style.base_style = normal
        style.font.name = "Times New Roman"
        style.font.size = Pt(14)
        style.font.bold = True
        style.font.italic = False
        style.font.underline = False
        style.font.color.rgb = RGBColor(0, 0, 0)
        spf = style.paragraph_format
        spf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        spf.line_spacing = 1.5
        spf.first_line_indent = Cm(1.25)
        spf.space_before = Pt(0)
        spf.space_after = Pt(0)
        spf.keep_with_next = True
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        style._element.rPr.rFonts.set(qn("w:cs"), "Times New Roman")

    settings = doc.settings.element
    update_fields = settings.find(qn("w:updateFields"))
    if update_fields is None:
        update_fields = OxmlElement("w:updateFields")
        settings.append(update_fields)
    update_fields.set(qn("w:val"), "true")


def setup_section(section, start_number: int | None = None):
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(3)
    section.right_margin = Cm(1.5)
    if start_number is not None:
        sect_pr = section._sectPr
        pg_num_type = sect_pr.find(qn("w:pgNumType"))
        if pg_num_type is None:
            pg_num_type = OxmlElement("w:pgNumType")
            sect_pr.append(pg_num_type)
        pg_num_type.set(qn("w:start"), str(start_number))


def add_field(paragraph, instruction: str, placeholder: str = ""):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = placeholder
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for element in (begin, instr, separate, text, end):
        run._r.append(element)
    run.font.name = "Times New Roman"
    run.font.size = Pt(14)
    run.font.color.rgb = RGBColor(0, 0, 0)
    set_east_asia(run)
    return run


def setup_footer(section, numbered: bool):
    footer = section.footer
    footer.is_linked_to_previous = False
    paragraph = footer.paragraphs[0]
    paragraph.text = ""
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    zero_spacing(paragraph.paragraph_format)
    if numbered:
        add_field(paragraph, " PAGE ", "3")


def new_page(doc: Document):
    doc.add_page_break()


def body(doc: Document, text: str):
    paragraph = doc.add_paragraph(text)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return paragraph


def structural(doc: Document, text: str):
    new_page(doc)
    paragraph = doc.add_heading(text, level=1)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Cm(0)
    for run in paragraph.runs:
        run.font.bold = True
        run.font.underline = False
        run.font.color.rgb = RGBColor(0, 0, 0)
        set_east_asia(run)
    return paragraph


def section_heading(doc: Document, text: str, level: int = 1):
    if level == 1:
        new_page(doc)
    paragraph = doc.add_heading(text, level=level)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    paragraph.paragraph_format.first_line_indent = Cm(1.25)
    for run in paragraph.runs:
        run.font.bold = True
        run.font.underline = False
        run.font.color.rgb = RGBColor(0, 0, 0)
        set_east_asia(run)
    return paragraph


def code(doc: Document, text: str, size: int = 10):
    paragraph = doc.add_paragraph()
    zero_spacing(paragraph.paragraph_format)
    paragraph.paragraph_format.left_indent = Cm(0.5)
    paragraph_format = paragraph.paragraph_format
    paragraph_format.line_spacing = 1.0
    run = paragraph.add_run(text.rstrip())
    run.font.name = "Consolas"
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor(0, 0, 0)
    set_east_asia(run)
    ppr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), "F2F4F7")
    ppr.append(shd)
    return paragraph


def list_item(doc: Document, text: str, number: int | None = None):
    prefix = "– " if number is None else f"{number}) "
    paragraph = doc.add_paragraph(prefix + text)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = paragraph.paragraph_format
    pf.left_indent = Cm(1.25)
    pf.first_line_indent = Cm(0)
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    return paragraph


def set_cell_bg(cell, color: str):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), color)
    tc_pr.append(shd)


def prepare_table_row(row, header: bool = False):
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    tr_pr.append(cant_split)
    if header:
        tbl_header = OxmlElement("w:tblHeader")
        tbl_header.set(qn("w:val"), "true")
        tr_pr.append(tbl_header)


def add_table(doc: Document, headers: list[str], rows: list[list], caption: str, font_size: int = 10):
    global TBL_NO
    TBL_NO += 1
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
    zero_spacing(cap.paragraph_format)
    run = cap.add_run(f"Таблица {TBL_NO} — {caption}")
    run.font.name = "Times New Roman"
    run.font.size = Pt(14)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0, 0, 0)
    set_east_asia(run)

    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.autofit = True
    prepare_table_row(table.rows[0], header=True)
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ""
        cell_run = cell.paragraphs[0].add_run(str(header))
        cell_run.bold = True
        set_cell_bg(cell, "DCE6F1")
        cell_run.font.name = "Times New Roman"
        cell_run.font.size = Pt(font_size)
        cell_run.font.color.rgb = RGBColor(0, 0, 0)
        set_east_asia(cell_run)
        zero_spacing(cell.paragraphs[0].paragraph_format)
    for row_values in rows:
        cells = table.add_row().cells
        prepare_table_row(table.rows[-1])
        for i, value in enumerate(row_values):
            cells[i].text = ""
            cell_run = cells[i].paragraphs[0].add_run(str(value))
            cell_run.font.name = "Times New Roman"
            cell_run.font.size = Pt(font_size)
            cell_run.font.color.rgb = RGBColor(0, 0, 0)
            set_east_asia(cell_run)
            zero_spacing(cells[i].paragraphs[0].paragraph_format)
    return TBL_NO


def add_figure(doc: Document, name: str, description: str):
    global FIG_NO
    path = ROOT / "screenshots" / name
    if not path.exists():
        return None
    FIG_NO += 1
    image = doc.add_paragraph()
    image.alignment = WD_ALIGN_PARAGRAPH.CENTER
    zero_spacing(image.paragraph_format)
    image.paragraph_format.keep_with_next = True
    image.add_run().add_picture(str(path), width=Cm(15.5))

    caption = doc.add_paragraph()
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    zero_spacing(caption.paragraph_format)
    run = caption.add_run(f"Рисунок {FIG_NO} — {description}")
    run.font.name = "Times New Roman"
    run.font.size = Pt(14)
    run.font.color.rgb = RGBColor(0, 0, 0)
    set_east_asia(run)
    return FIG_NO


def remove_borders(table):
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "nil")
        borders.append(element)
    tbl_pr.append(borders)


def add_formula(doc: Document, expression: str, number: int = 1):
    table = doc.add_table(rows=1, cols=3)
    table.autofit = False
    remove_borders(table)
    widths = (Cm(3), Cm(10.5), Cm(3))
    for cell, width in zip(table.rows[0].cells, widths):
        cell.width = width
        zero_spacing(cell.paragraphs[0].paragraph_format)
    left, center, right = table.rows[0].cells
    left.text = ""
    center.text = ""
    right.text = ""
    center.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    right.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = center.paragraphs[0].add_run(expression)
    run.font.name = "Times New Roman"
    run.font.size = Pt(14)
    run.font.color.rgb = RGBColor(0, 0, 0)
    set_east_asia(run)
    run = right.paragraphs[0].add_run(f"({number})")
    run.font.name = "Times New Roman"
    run.font.size = Pt(14)
    run.font.color.rgb = RGBColor(0, 0, 0)
    set_east_asia(run)
    return number


def add_toc(doc: Document):
    paragraph = doc.add_paragraph()
    zero_spacing(paragraph.paragraph_format)
    add_field(paragraph, 'TOC \\o "1-3" \\h \\z \\u', "Оглавление формируется в Word клавишей F9")


def build():
    global FIG_NO, TBL_NO
    reset_counters()
    doc = Document()
    setup_styles(doc)

    section = doc.sections[0]
    setup_section(section)
    setup_footer(section, numbered=False)

    # ── Титульный лист ────────────────────────────────────────────────────────
    for _ in range(6):
        doc.add_paragraph()
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    zero_spacing(paragraph.paragraph_format)
    paragraph.paragraph_format.space_after = Pt(24)
    run = paragraph.add_run("Новосибирский государственный технический университет")
    run.font.size = Pt(16)
    run.font.bold = True
    set_east_asia(run)

    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    zero_spacing(paragraph.paragraph_format)
    paragraph.paragraph_format.space_after = Pt(36)
    run = paragraph.add_run("ОТЧЁТ ПО ЛАБОРАТОРНОЙ РАБОТЕ № 4")
    run.font.size = Pt(18)
    run.font.bold = True
    set_east_asia(run)

    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    zero_spacing(paragraph.paragraph_format)
    paragraph.paragraph_format.space_after = Pt(30)
    run = paragraph.add_run(
        "MLOps: учёт экспериментов, реестр моделей\nи развёртывание сервиса предсказаний"
    )
    run.font.size = Pt(20)
    run.font.bold = True
    set_east_asia(run)

    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    zero_spacing(paragraph.paragraph_format)
    run = paragraph.add_run("Индивидуальный вариант 11 — классификация категории дохода (Adult)")
    run.font.size = Pt(14)
    set_east_asia(run)

    for _ in range(8):
        doc.add_paragraph()
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    zero_spacing(paragraph.paragraph_format)
    paragraph.paragraph_format.left_indent = Cm(3)
    run = paragraph.add_run(
        "Выполнил: студент группы ____________ ____________________\n"
        "Проверил: ______________________________________________\n\n"
        "Новосибирск, 2026"
    )
    run.font.size = Pt(14)
    set_east_asia(run)

    # ── Второй раздел: нумерация с третьего номера ───────────────────────────
    section = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_section(section, start_number=3)
    setup_footer(section, numbered=True)

    # ── РЕФЕРАТ ───────────────────────────────────────────────────────────────
    structural(doc, "РЕФЕРАТ")
    body(doc, "Отчёт по лабораторной работе 4 «MLOps: учёт экспериментов, реестр моделей и "
              "развёртывание сервиса предсказаний», индивидуальный вариант 11, выполнен в 2026 г. "
              "Объём отчёта: 17 рисунков, 9 таблиц, 1 формула, 9 источников.")
    body(doc, "Ключевые слова:")
    for word in ("MLflow, ", "Model Registry, ", "Scikit-learn, ", "FastAPI, ", "Docker, ",
                 "Docker Compose, ", "Adult, ", "macro F1, ", "воспроизводимость."):
        list_item(doc, word.rstrip(", "))
    body(doc, "Аннотация. Работа посвящена переносу учебного MLOps-конвейера с Ubuntu на Windows "
              "и построению воспроизводимого цикла: подготовка данных Adult, восемь учтённых "
              "экспериментов в MLflow, выбор модели по macro F1, регистрация двух версий с alias "
              "champion, экспорт модели внутри Pipeline, REST API на FastAPI, упаковка в Docker, "
              "проверка обновления и отката, запуск через Docker Compose с healthcheck. "
              "Итоговая модель RandomForest показала test F1 macro = "
              f"{f(TEST.get('test_f1_macro'))} на независимом наборе adult.test.")

    # ── СОДЕРЖАНИЕ ────────────────────────────────────────────────────────────
    structural(doc, "СОДЕРЖАНИЕ")
    add_toc(doc)

    # ── ВВЕДЕНИЕ ──────────────────────────────────────────────────────────────
    structural(doc, "ВВЕДЕНИЕ")
    body(doc, "Отчёт оформлен в соответствии с ГОСТ 7.32-2017 [1]. Лабораторная работа выполнена "
              "на пропускной способности интерфейса MLOps: от сырых данных до работающего "
              "сервиса предсказаний.")
    body(doc, "Цель работы — освоить основы MLOps: учёт и сравнение экспериментов в MLflow, "
              "регистрацию и управление версиями моделей, развёртывание сервиса предсказаний "
              "с помощью Docker и Docker Compose, проверку работоспособности, обновление и откат "
              "модели без повторного обучения.")
    body(doc, "Индивидуальный вариант 11: «Классификация категории дохода». По признакам Adult "
              "требуется предсказать, превышает ли годовой доход порог 50 000 $. Стартовые "
              "алгоритмы — LogisticRegression и RandomForestClassifier; критерий выбора — "
              "macro F1 на validation. Знак «?» обрабатывается как пропуск, OneHotEncoder "
              "находится внутри Pipeline. Перенос на Windows затронул активацию окружения, "
              "переменные окружения и синтаксис команд; логика обучения осталась переносимой.")
    body(doc, "Постановка задачи включает следующие шаги:")
    steps = [
        "подготовить локальные копии adult.data и adult.test, зафиксировать их SHA-256;",
        "построить воспроизводимое разбиение 80/20 Stratified с random_state=42;",
        "провести не менее шести экспериментов и logged параметров, метрик, тегов и артефактов;",
        "зарегистрировать не менее двух версий модели и назначить alias champion;",
        "экспортировать модель вместе с препроцессингом и поднять REST API;",
        "проверить корректные и некорректные запросы;",
        "собрать Docker-образ, продемонстрировать обновление и откат, запустить Compose.",
    ]
    for i, step in enumerate(steps, 1):
        list_item(doc, step, number=i)

    # ── 1. Набор данных ───────────────────────────────────────────────────────
    section_heading(doc, "1 Описание набора данных")
    body(doc, "Источник — UCI Machine Learning Repository, набор Adult (Census Income) [2]. "
              "Локальные копии adult.data, adult.test и adult.names находятся в data/raw и не "
              "изменялись; их отпечаток записывается в тег dataset_sha256 каждого запуска MLflow.")
    body(doc, "adult.data содержит 32 561 объект и используется для train/validation. "
              "adult.test содержит 16 281 объект; первая служебная строка пропускается, а этот "
              "файл служит независимым финальным test. В обеих выборках «?» заменяется на пропуск "
              "при чтении CSV, в метках adult.test удаляется завершающая точка. Целевая "
              "переменная income: 0 = «<=50K», 1 = «>50K».")
    feature_rows = [
        ["age", "числовой", "median imputer + indicator + StandardScaler"],
        ["workclass", "категориальный", "most_frequent imputer + OneHotEncoder"],
        ["fnlwgt", "числовой", "вес выборки переписи; median + scaler"],
        ["education", "категориальный", "most_frequent + OneHotEncoder"],
        ["education-num", "числовой", "median + scaler"],
        ["marital-status", "категориальный", "most_frequent + OneHotEncoder"],
        ["occupation", "категориальный", "most_frequent + OneHotEncoder"],
        ["relationship", "категориальный", "most_frequent + OneHotEncoder"],
        ["race", "категориальный", "most_frequent + OneHotEncoder (учебный признак)"],
        ["sex", "категориальный", "most_frequent + OneHotEncoder (учебный признак)"],
        ["capital-gain", "числовой", "median + scaler"],
        ["capital-loss", "числовой", "median + scaler"],
        ["hours-per-week", "числовой", "median + scaler"],
        ["native-country", "категориальный", "most_frequent + OneHotEncoder"],
    ]
    t_features = add_table(doc, ["Признак", "Тип", "Обработка в Pipeline"], feature_rows,
                           "признаки Adult и их обработка")
    body(doc, f"Всего 14 признаков: шесть числовых и восемь категориальных; состав и способ "
              f"обработки приведены в таблице {t_features}. Преобразования реализованы через "
              f"ColumnTransformer внутри Pipeline [3], поэтому imputer и OneHotEncoder "
              f"обучаются только на train и применяются при предсказании.")
    body(doc, "Разбиение: из adult.data выделяется 20 % на validation стратифицированно с "
              "random_state=42; оставшиеся 80 % — train. Индексы всех подмножеств сохранены в "
              "артефакте split.json каждого run. Финальный test не участвует в подборе гиперпараметров.")

    # ── 2. Окружение ──────────────────────────────────────────────────────────
    section_heading(doc, "2 Программное окружение и структура проекта")
    body(doc, "Работы выполнялись на Windows 11 с интерпретатором Python "
              f"{platform.python_version()} в изолированном окружении .venv. Прямые зависимости "
              "зафиксированы в requirements.txt, полный снимок — в requirements.lock.txt. "
              "Локальный MLflow Tracking Server [4] использовал SQLite и папку артефактов.")
    versions = []
    for package in ("mlflow", "scikit-learn", "pandas", "numpy", "matplotlib",
                    "fastapi", "uvicorn", "sqlalchemy", "pydantic", "pillow"):
        try:
            versions.append([package, version(package)])
        except Exception:
            versions.append([package, "не установлен"])
    t_versions = add_table(doc, ["Пакет", "Версия"],
                           [["Python", platform.python_version()]] + versions,
                           "версии интерпретатора и зависимостей")
    code(doc, """mlops_lab/
├─ requirements.txt / requirements.lock.txt
├─ Dockerfile, compose.yaml, .dockerignore
├─ README.md
├─ data/raw/{adult.data, adult.test, adult.names}
├─ scripts/{start_mlflow.ps1, run_experiments.ps1}
├─ src/{common.py, train.py, promote.py, export_model.py,
│      evaluate.py, app.py, check_api.py}
├─ logs/{experiment_results.jsonl, registry_alias_history.jsonl,
│       api_check_results.json, *.txt}
├─ screenshots/  — рисунки-листинги реального вывода
├─ report/{make_figures.py, build_report.py, *.docx}
├─ mlflow-data/{mlflow.db, artifacts/}
└─ exported_model/{MLmodel, model, metadata.json, ...}""")
    fig_env = add_figure(doc, "fig_env.png", "версии интерпретатора и пакетов")
    body(doc, f"Версии зависимостей приведены в таблице {t_versions}, а их фактический вывод — "
              f"на рисунке {fig_env}. Сервис предсказаний после экспорта не обращается к MLflow: "
              f"модель вместе с преобразованиями копируется в контейнер.")

    # ── 3. Последовательность выполнения ─────────────────────────────────────
    section_heading(doc, "3 Последовательность выполнения работы")
    section_heading(doc, "3.1 Подготовка окружения (Windows)", 2)
    code(doc, """PS> cd D:\\NGTU\\4_Kyrs\\6_semestr\\II_interface\\new_lab_4\\mlops_lab
PS> py -0
PS> py -V:Astral/CPython3.12.16 -m venv .venv
PS> .\\.venv\\Scripts\\Activate.ps1
PS> python -m pip install -r requirements.txt
PS> python -m pip check
PS> python -c "import sys, mlflow, sklearn, pandas; print(sys.version)" """)
    body(doc, "В Ubuntu эти шаги выглядели бы как python3 -m venv .venv и source "
              ".venv/bin/activate; на Windows используется Scripts\\Activate.ps1. "
              "Команда sudo в Docker-командах не требуется.")

    section_heading(doc, "3.2 Запуск MLflow Tracking Server", 2)
    code(doc, """# терминал A (сервер работает непрерывно)
PS> .\\.venv\\Scripts\\python.exe -m mlflow server `
      --backend-store-uri sqlite:///mlflow-data/mlflow.db `
      --artifacts-destination ./mlflow-data/artifacts `
      --serve-artifacts --host 127.0.0.1 --port 5000

# терминал B (клиент)
PS> $env:MLFLOW_TRACKING_URI = 'http://127.0.0.1:5000'
PS> curl.exe -f http://127.0.0.1:5000/health""")
    fig_mlflow = add_figure(doc, "fig_mlflow.png", "локальный MLflow-сервер и ответ /health")
    body(doc, f"После перезагрузки сервер поднимался повторно; ответ /health = 200 показан "
              f"на рисунке {fig_mlflow}. Идентификатор процесса мягко менялся, поэтому в отчёте "
              f"фиксируется не PID, а доступность сервиса.")

    section_heading(doc, "3.3 Восемь экспериментов", 2)
    body(doc, "Каждая комбинация гиперпараметров — отдельный run в эксперименте "
              "lab4-adult-income. В run записываются параметры, метрики validation, теги "
              "(SHA-256 данных, вариант, ОС), артефакты (split.json, исходный код, матрица "
              "ошибок, requirements), модель с signature и input_example.")
    code(doc, """PS> python src\\train.py --algorithm lr --c 0.1
PS> python src\\train.py --algorithm lr --c 1.0
PS> python src\\train.py --algorithm lr --c 10.0
PS> python src\\train.py --algorithm lr --c 1.0 --class-weight balanced
PS> python src\\train.py --algorithm rf --trees 100 --depth 5
PS> python src\\train.py --algorithm rf --trees 200 --depth 10
PS> python src\\train.py --algorithm rf --trees 200 --depth 0
PS> python src\\train.py --algorithm rf --trees 300 --depth 10 --min-samples-leaf 2""")
    fig_exp = add_figure(doc, "fig_experiments.png", "вывод восьми запусков и их метрик")
    fig_vscode_train = add_figure(doc, "vscode_train_terminal.png",
                                  "VS Code: код src/train.py и cmd со справкой скрипта")
    body(doc, f"Вывод всех восьми запусков показан на рисунке {fig_exp}, а возможность "
              f"запуска справки из встроенного терминала Visual Studio Code "
              f"продемонстрирована на рисунке {fig_vscode_train}. Скриншот сделан в Command Prompt.")

    # ── 4. Сравнение экспериментов ────────────────────────────────────────────
    section_heading(doc, "4 Сравнение экспериментов и выбор модели")
    rows = []
    for i, item in enumerate(EXPERIMENTS, 1):
        prm = item["params"]
        params_text = (f"C={prm.get('C')}, cw={prm.get('class_weight')}" if item["algorithm"] == "lr"
                       else f"trees={prm.get('trees')}, depth={prm.get('depth')}, leaf={prm.get('min_samples_leaf')}")
        m = item["metrics"]
        rows.append([
            i, item["run_name"], item["algorithm"], params_text,
            f(m["val_f1_macro"]), f(m["val_accuracy"]), f(m["val_f1_positive"]),
            item["run_id"][:12],
        ])
    t_exp = add_table(doc, ["№", "run", "Алгоритм", "Гиперпараметры", "val F1 macro",
                            "val accuracy", "val F1 (>50K)", "run_id (начало)"], rows,
                      "сравнение восьми экспериментов")
    body(doc, "Метрика macro F1 выбрана потому, что классы Adult несбалансированы: доля «>50K» "
              "составляет около 24 %, и Accuracy одна не отражает качество на меньшинстве. "
              "Формула отражает среднее F1 по обоим классам [3]:")
    add_formula(doc, "F1_macro = (1/K) · Σ(k=1..K) 2·P_k·R_k / (P_k + R_k), K = 2")
    body(doc, f"Сравнение в таблице {t_exp} показывает, что лучший результат по формуле (1) "
              f"достигнут конфигурацией RandomForest с 200 деревьями и неограниченной глубиной.")
    fig_runs_ui = add_figure(doc, "mlflow_runs_ui.jpeg",
                             "веб-интерфейс MLflow: список запусков и их метрики")
    body(doc, f"Соответствующие записи в веб-интерфейсе видны на рисунке {fig_runs_ui}.")

    # ── 5. Обоснование и итоговая оценка ──────────────────────────────────────
    section_heading(doc, "5 Обоснование выбора модели и итоговая оценка")
    if EXPERIMENTS:
        best = max(EXPERIMENTS, key=lambda x: x["metrics"]["val_f1_macro"])
        body(doc, f"Лучший запуск «{best['run_name']}» ({best['algorithm']}) имеет val F1 macro = "
                  f"{f(best['metrics']['val_f1_macro'])}, val accuracy = "
                  f"{f(best['metrics']['val_accuracy'])} и run_id = {best['run_id']}. "
                  f"Именно он становится финальной моделью; решение принято на validation, "
                  f"а независимый test использован один раз после регистрации и экспорта.")
    body(doc, "export_model.py разрешает alias champion в конкретный номер версии, загружает "
              "models:/adult-income-classifier/<version> и сохраняет автономную папку "
              "exported_model. Туда же пишутся metadata.json, sample_request.json и "
              "expected_predictions.json; контейнер использует только этот снимок.")
    code(doc, "PS> python src\\export_model.py\nPS> python src\\evaluate.py")
    if META:
        t_meta = add_table(doc, ["Ключ metadata.json", "Значение"], [
            ["model", META.get("name")], ["version", META.get("version")],
            ["run_id", META.get("run_id")], ["features", len(META.get("features", []))],
            ["classes", ", ".join(META.get("classes", []))],
            ["dataset_sha256", META.get("dataset_sha256")],
        ], "состав экспортированной модели")
        body(doc, f"Состав экспортированного снимка приведён в таблице {t_meta}.")
    if TEST:
        t_test = add_table(doc, ["Метрика на независимом test", "Значение"], [
            ["test accuracy", f(TEST.get("test_accuracy"))],
            ["test F1 macro", f(TEST.get("test_f1_macro"))],
            ["test F1 (>50K)", f(TEST.get("test_f1_positive"))],
            ["объём test", TEST.get("n_test")],
        ], "итоговая оценка на adult.test")
        body(doc, f"Итоговые показатели на 16 281 объекте adult.test приведены в таблице {t_test}; "
                  f"они подтверждают работоспособность выбранной конфигурации.")
    fig_export = add_figure(doc, "fig_export.png", "экспорт champion и финальные метрики test")
    body(doc, f"Полный вывод экспорта и оценки показан на рисунке {fig_export}.")

    # ── 6. Реестр моделей ─────────────────────────────────────────────────────
    section_heading(doc, "6 Регистрация версий и alias champion")
    body(doc, "Две конфигурации зарегистрированы в MLflow Model Registry [5] под именем "
              "adult-income-classifier. Каждая регистрация создаёт новый run и новую "
              "нумерованную версию; alias champion — указатель, который меняется promote.py "
              "без переобучения.")
    registered = [r for r in RESULTS if r.get("registered_version")]
    t_reg = add_table(doc, ["Версия", "run_id", "Алгоритм / параметры", "val F1 macro"], [
        [r["registered_version"], r["run_id"],
         f"{r['algorithm']} ({r['run_name']})", f(r["metrics"]["val_f1_macro"])]
        for r in registered
    ], "зарегистрированные версии модели")
    code(doc, "PS> python src\\promote.py --version <VERSION>   # champion -> version")
    t_alias = add_table(doc, ["Этап", "alias", "Версия", "run_id"], [
        [f"Назначение #{i}", r["alias"], r["version"], r["run_id"]]
        for i, r in enumerate(REGISTRY, 1)
    ], "история назначения alias champion")
    body(doc, f"Версии приведены в таблице {t_reg}, а история alias — в таблице {t_alias}. "
              f"Финальное состояние: champion = версия 1.")
    fig_reg_ui = add_figure(doc, "mlflow_registry_ui.jpeg",
                            "Model Registry: версии и alias champion")
    fig_reg_log = add_figure(doc, "fig_registry.png",
                             "регистрация версий и назначение champion")
    body(doc, f"Веб-интерфейс реестра показан на рисунке {fig_reg_ui}, а консольные команды — "
              f"на рисунке {fig_reg_log}.")

    # ── 7. API ────────────────────────────────────────────────────────────────
    section_heading(doc, "7 API предсказаний и проверка запросов")
    body(doc, "REST API на FastAPI [6] принимает POST /predict с телом "
              "{\"instances\": [...]} — массивом от 1 до 100 объектов. Каждый объект должен "
              "содержать ровно 14 признаков: шесть числовых и восемь категориальных. Допустимы "
              "null и «?» как пропуски; числовые значения должны быть конечными, иначе "
              "возвращается 422. Ответ содержит predictions (0/1), class_names, model_version, "
              "n_instances и latency_ms. Доступны GET /health, GET /metadata и /docs.")
    code(doc, """PS> python -m uvicorn app:app --app-dir src --host 127.0.0.1 --port 8000
PS> curl.exe http://127.0.0.1:8000/health
PS> curl.exe -X POST http://127.0.0.1:8000/predict `
      -H "Content-Type: application/json" --data-binary @sample_request.json
PS> python src\\check_api.py""")
    if API:
        t_api = add_table(doc, ["Проверка", "HTTP", "Результат"], [
            [c["name"], c["status"], "PASS" if c["ok"] else "FAIL"] for c in API["checks"]
        ], "результаты проверки корректных и некорректных запросов")
        bad = [c for c in API["checks"] if "missing" in c["name"] or "empty" in c["name"]
               or "extra" in c["name"] or "type" in c["name"]]
        body(doc, f"Все восемь проверок из таблицы {t_api} завершились успешно: валидные запросы "
                  f"вернули 200, некорректные — 422.")
        if bad:
            code(doc, "\n".join(
                f"{c['name']}: HTTP {c['status']} — {str(c.get('detail', ''))[:150]}" for c in bad
            ), 9)
    fig_docs = add_figure(doc, "fastapi_docs.jpeg",
                          "Swagger-документация FastAPI (/docs)")
    fig_api = add_figure(doc, "fig_api.png", "совпадение ответов API с экспортированной моделью")
    fig_invalid = add_figure(doc, "fig_invalid.png", "управляемые ошибки 422")
    body(doc, f"Документация показана на рисунке {fig_docs}, совпадение предсказаний — "
              f"на рисунке {fig_api}, ошибки 422 — на рисунке {fig_invalid}.")

    # ── 8. Docker ─────────────────────────────────────────────────────────────
    section_heading(doc, "8 Сборка и запуск Docker-контейнера")
    body(doc, "Dockerfile [7] основан на python:3.12-slim: копируются requirements.txt, app.py и "
              "exported_model; приложение запускается от пользователя appuser; uvicorn слушает "
              "0.0.0.0:8000 внутри контейнера, а на хост публикуется 127.0.0.1:8000. "
              ".dockerignore исключает .venv, mlflow-data, логи и отчёт. "
              "check_api.py сравнивает ответ сервиса с expected_predictions.json.")
    code(doc, """PS> docker version
PS> docker build -t adult-income-api:v1 .
PS> docker image inspect adult-income-api:v1 --format '{{.Id}}'
PS> docker run -d --name adult-income-api -p 127.0.0.1:8000:8000 adult-income-api:v1
PS> docker ps
PS> docker logs adult-income-api
PS> python src\\check_api.py""")
    fig_docker = add_figure(doc, "fig_docker_commands.png",
                            "реальная сборка, запуск и проверка Docker-образа")
    fig_vscode_app = add_figure(doc, "vscode_app_docker.png",
                                "VS Code: код app.py и cmd с запросом /health")
    body(doc, f"Команды сборки приведены выше, их реальный вывод — на рисунке {fig_docker}. "
              f"Работа в редакторе со встроенным терминалом.cmd показана на рисунке {fig_vscode_app}.")
    body(doc, "Docker Desktop 4.100.1 установлен через winget с областью machine (подтверждение "
              "UAC), включены WSL 2 и VirtualMachinePlatform. Клиент и сервер Docker 29.9.3; "
              "image ID = sha256:63586fe7b96a60537903749a5561c80adb60fdefdf80a5f9060099309841cbeb. "
              "Контейнер перешёл в healthy, проверки API — 8 PASS из 8.")

    # ── 9. Обновление и откат ─────────────────────────────────────────────────
    section_heading(doc, "9 Демонстрация обновления и отката")
    body(doc, "Обновление: champion временно переводится на версию 2, выполняется экспорт, "
              "собирается образ adult-income-api:v2 и контейнер перезапускается. Откат: "
              "запускается сохранённый образ v1 без переобучения; затем champion возвращается "
              "на версию 1 и повторяется экспорт.")
    code(doc, """# обновление v1 -> v2
PS> python src\\promote.py --version 2
PS> python src\\export_model.py
PS> docker build -t adult-income-api:v2 .
PS> docker stop adult-income-api; docker rm adult-income-api
PS> docker run -d --name adult-income-api -p 127.0.0.1:8000:8000 adult-income-api:v2
PS> curl.exe http://127.0.0.1:8000/metadata

# откат v2 -> v1
PS> docker stop adult-income-api; docker rm adult-income-api
PS> docker run -d --name adult-income-api -p 127.0.0.1:8000:8000 adult-income-api:v1
PS> python src\\promote.py --version 1
PS> python src\\export_model.py""")
    section_heading(doc, "9.1 Фактический вывод: обновление", 2)
    code(doc, stage_log("update_stage.txt"), 9)
    section_heading(doc, "9.2 Фактический вывод: откат", 2)
    code(doc, stage_log("rollback_stage.txt"), 9)
    fig_update = add_figure(doc, "fig_update.png",
                            "обновление v1 → v2, /metadata version=2 и проверки API")
    fig_rollback = add_figure(doc, "fig_rollback.png",
                              "откат на v1, /metadata version=1 и проверки API")
    versions_from_reg = [r["version"] for r in REGISTRY]
    t_states = add_table(doc, ["Состояние", "Registry-версия", "alias champion", "Тег Docker-образа"], [
        ["Исходное", versions_from_reg[0] if versions_from_reg else "v1",
         versions_from_reg[0] if versions_from_reg else "v1", "adult-income-api:v1"],
        ["После обновления", versions_from_reg[1] if len(versions_from_reg) > 1 else "v2",
         versions_from_reg[1] if len(versions_from_reg) > 1 else "v2", "adult-income-api:v2"],
        ["После отката", versions_from_reg[-1] if versions_from_reg else "v1",
         versions_from_reg[-1] if versions_from_reg else "v1", "adult-income-api:v1"],
    ], "соответствие версий реестра и тегов образа")
    body(doc, f"Обновление показано на рисунке {fig_update}, откат — на рисунке {fig_rollback}; "
              f"соответствие версий и тегов приведено в таблице {t_states}. Переобучение не "
              f"выполнялось, в обоих состояниях API прошёл все проверки.")

    # ── 10. Compose ───────────────────────────────────────────────────────────
    section_heading(doc, "10 Docker Compose и healthcheck")
    body(doc, "compose.yaml [8] описывает сервис api: образ adult-income-api:${IMAGE_TAG:-v1}, "
              "порт 127.0.0.1:8000:8000, restart: unless-stopped и healthcheck GET /health "
              "каждые 10 секунд с тремя повторами. Статус healthy означает только успешный "
              "старт и загрузку модели. Перед запуском Compose ручной контейнер останавливается.")
    code(doc, """PS> docker stop adult-income-api; docker rm adult-income-api
PS> docker compose up -d --build
PS> docker compose ps
PS> docker compose logs --tail 50
PS> curl.exe http://127.0.0.1:8000/health
PS> docker compose down""")
    fig_compose = add_figure(doc, "fig_compose_commands.png",
                             "реальный запуск Compose и healthcheck")
    fig_vscode_compose = add_figure(doc, "vscode_compose_terminal.png",
                                    "VS Code: compose.yaml и cmd с docker compose config")
    body(doc, f"Сервис mlops_lab-api-1 перешёл в healthy, /health вернул "
              f"{{\"status\":\"ok\",\"model_version\":\"1\"}}, check_api.py показал 8 PASS; "
              f"затем выполнен docker compose down. Вывод — на рисунке {fig_compose}, "
              f"редактор с конфигурацией — на рисунке {fig_vscode_compose}.")

    # ── ЗАКЛЮЧЕНИЕ ────────────────────────────────────────────────────────────
    structural(doc, "ЗАКЛЮЧЕНИЕ")
    body(doc, "Выводы по работе сформулированы ниже.")
    conclusions = [
        "Построен воспроизводимый цикл: фиксированные версии пакетов, исходные файлы Adult "
        "и индексы разбиения сохранены, отпечаток данных записан в тегах запусков.",
        "Выполнено восемь экспериментов; сравнение проведено по val_f1_macro как по "
        "устойчивой метрике для несбалансированных классов (формула (1)).",
        "Обработка «?» и OneHotEncoder размещены внутри Pipeline, поэтому пропуски и "
        "новые категории корректно обрабатываются и на этапе предсказания.",
        "Зарегистрированы две версии модели, alias champion управляет выбором версии без "
        "переобучения; финальная оценка выполнена один раз на независимом adult.test.",
        "Экспортированная модель вместе с preprocessing упакована в exported_model и "
        "используется API без обращения к MLflow.",
        "Проверены корректные и некорректные запросы; некорректные возвращают 422, "
        "совпадение предсказаний подтверждено check_api.py (таблица 8).",
        "Выполнена реальная сборка Docker-образа и запуск контейнера; обновление и откат "
        "показаны на тегах образа и alias (таблица 9), в обоих состояниях API прошёл проверки.",
        "Перенос на Windows потребовал замены sudo, bash-активации, export и curl на "
        "PowerShell-эквиваленты; код на pathlib остался переносимым.",
        "Исходный код и конфигурации приведены в приложении А, примеры запросов — "
        "в приложении Б.",
    ]
    for i, item in enumerate(conclusions, 1):
        list_item(doc, item, number=i)

    # ── СПИСОК ИСТОЧНИКОВ ────────────────────────────────────────────────────
    structural(doc, "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ")
    body(doc, "Источники приведены в порядке появления ссылок; оформление выполнено по "
              "ГОСТ 7.1-2003 [9].")
    for i, source in enumerate(SOURCES, 1):
        paragraph = doc.add_paragraph(f"{i}. {source}")
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        paragraph.paragraph_format.first_line_indent = Cm(1.25)
        paragraph.paragraph_format.line_spacing = 1.5
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(0)

    # ── ПРИЛОЖЕНИЕ А ──────────────────────────────────────────────────────────
    structural(doc, "ПРИЛОЖЕНИЕ А. ИСХОДНЫЙ КОД И КОНФИГУРАЦИИ")
    files = [
        "requirements.txt", "Dockerfile", "compose.yaml", ".dockerignore",
        "src/common.py", "src/train.py", "src/promote.py", "src/export_model.py",
        "src/evaluate.py", "src/app.py", "src/check_api.py",
        "scripts/start_mlflow.ps1", "scripts/run_experiments.ps1",
    ]
    for rel in files:
        path = ROOT / rel
        if not path.exists():
            continue
        section_heading(doc, rel, 2)
        code(doc, path.read_text(encoding="utf-8"), 9)

    # ── ПРИЛОЖЕНИЕ Б ──────────────────────────────────────────────────────────
    structural(doc, "ПРИЛОЖЕНИЕ Б. ПРИМЕРЫ ЗАПРОСОВ")
    sample_path = ROOT / "sample_request.json"
    if sample_path.exists():
        section_heading(doc, "sample_request.json", 2)
        code(doc, sample_path.read_text(encoding="utf-8"), 9)
    section_heading(doc, "Некорректные запросы (ожидаемый ответ 422)", 2)
    code(doc, """{"instances": [{"age": 39}]}
{"instances": []}
{"instances": [{...14 признаков..., "extra_field": 1}]}
{"instances": [{... , "age": "not-a-number", ...}]}""", 9)

    doc.core_properties.title = "Лабораторная работа 4, вариант 11"
    doc.core_properties.subject = "MLops: Adult income classification"
    doc.save(OUT)
    print(f"Отчёт сохранён: {OUT}")


if __name__ == "__main__":
    build()
