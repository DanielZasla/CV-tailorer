# generate_cv.py
# ---------------------------------------------------------------------------
# Generates a tailored one-page .docx CV for Daniel Zaslavsky.
# Called by the LangGraph agent (Node 5) after gap analysis.
#
# Replicates the exact visual style of Daniel_Zaslavsky_General.docx:
#   - Calibri Light 30pt navy name
#   - Calibri 9.5pt grey contact line
#   - Calibri 12pt blue title
#   - Calibri 9.5pt italic grey about paragraph
#   - Section headers: Calibri bold 9pt blue with light-blue bottom border
#   - Job titles: Calibri bold 11pt dark-navy, right-aligned date italic grey
#   - Company: Calibri italic 9.5pt medium-blue
#   - Bullets: Calibri 9.5pt dark-grey, List Paragraph style
#   - Skills: bold blue label + normal dark-grey values, 9pt
#   - Page: US Letter, 0.62" margins
# ---------------------------------------------------------------------------

from docx import Document
from docx.shared import Pt, RGBColor, Inches, Twips
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from lxml import etree
import copy


# ── Colour palette (from the original docx) ───────────────────────────────────
NAVY        = RGBColor(0x1B, 0x2A, 0x4A)   # Name, job titles
BLUE        = RGBColor(0x2E, 0x6D, 0xA4)   # Section headers, title line
MID_BLUE    = RGBColor(0x4A, 0x6F, 0xA5)   # Company names, skill labels
GREY        = RGBColor(0x6B, 0x7A, 0x99)   # Contact line, about, dates
DARK        = RGBColor(0x22, 0x22, 0x22)   # Bullet text, skill values
BORDER_CLR  = "C8D3E8"                      # Section header bottom border


def _set_font(run, name="Calibri", size_pt=9.5, bold=False, italic=False, color=None):
    run.font.name = name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = color


def _set_spacing(para, before_pt=0, after_pt=0):
    pf = para.paragraph_format
    if before_pt:
        pf.space_before = Pt(before_pt)
    if after_pt is not None:
        pf.space_after = Pt(after_pt)


def _add_bottom_border(para, color=BORDER_CLR, size=4):
    """Add a bottom border to a paragraph (used for section headers)."""
    pPr = para._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:color"), color)
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), "0")
    pBdr.append(bottom)
    pPr.append(pBdr)


def _add_tab_stop(para, position_inches, alignment=WD_TAB_ALIGNMENT.RIGHT):
    """Add a tab stop to a paragraph for right-aligning dates."""
    pPr = para._p.get_or_add_pPr()
    tabs_el = pPr.find(qn("w:tabs"))
    if tabs_el is None:
        tabs_el = OxmlElement("w:tabs")
        pPr.append(tabs_el)
    tab = OxmlElement("w:tab")
    tab.set(qn("w:val"), "right")
    tab.set(qn("w:pos"), str(int(position_inches * 1440)))
    tabs_el.append(tab)


def add_name(doc, name):
    para = doc.add_paragraph()
    _set_spacing(para, after_pt=2.6)
    run = para.add_run(name)
    _set_font(run, name="Calibri Light", size_pt=30, bold=True, color=NAVY)


def add_contact_line(doc, contact):
    """contact = list of strings, joined with  ·  separators"""
    para = doc.add_paragraph()
    _set_spacing(para, after_pt=3.25)
    text = "  ·  ".join(contact)
    run = para.add_run(text)
    _set_font(run, size_pt=9.5, color=GREY)


def add_title(doc, title):
    para = doc.add_paragraph()
    _set_spacing(para, after_pt=2.25)
    run = para.add_run(title)
    _set_font(run, size_pt=12, color=BLUE)


def add_about(doc, text):
    para = doc.add_paragraph()
    _set_spacing(para, after_pt=2.75)
    run = para.add_run(text)
    _set_font(run, size_pt=9.5, italic=True, color=GREY)


def add_section_header(doc, text):
    para = doc.add_paragraph()
    _set_spacing(para, before_pt=7, after_pt=2)
    _add_bottom_border(para)
    run = para.add_run(text)
    _set_font(run, size_pt=9, bold=True, color=BLUE)
    # Letter spacing (w:spacing val="100")
    rPr = run._r.get_or_add_rPr()
    spacing = OxmlElement("w:spacing")
    spacing.set(qn("w:val"), "100")
    rPr.append(spacing)


def add_job_header(doc, title, company, date_str, page_width_inches=8.5, margin_inches=0.62):
    """Job title left, date right-aligned on same line. Company on next line."""
    content_width = page_width_inches - (2 * margin_inches)

    # Title + date line
    para = doc.add_paragraph()
    _set_spacing(para, before_pt=4.25, after_pt=0.6)
    _add_tab_stop(para, content_width)

    run_title = para.add_run(title)
    _set_font(run_title, size_pt=11, bold=True, color=NAVY)

    run_tab = para.add_run("\t")
    run_tab.font.name = "Calibri"
    run_tab.font.size = Pt(9)

    run_date = para.add_run(date_str)
    _set_font(run_date, size_pt=9, italic=True, color=GREY)

    # Company line
    para2 = doc.add_paragraph()
    _set_spacing(para2, after_pt=2)
    run_co = para2.add_run(company)
    _set_font(run_co, size_pt=9.5, italic=True, color=MID_BLUE)


def add_bullet(doc, text):
    para = doc.add_paragraph(style="List Paragraph")
    _set_spacing(para, before_pt=0.6, after_pt=0.6)

    # Use the docx list bullet numbering
    pPr = para._p.get_or_add_pPr()
    numPr = OxmlElement("w:numPr")
    ilvl = OxmlElement("w:ilvl")
    ilvl.set(qn("w:val"), "0")
    numId = OxmlElement("w:numId")
    numId.set(qn("w:val"), "1")
    numPr.append(ilvl)
    numPr.append(numId)
    pPr.insert(0, numPr)

    run = para.add_run(text)
    _set_font(run, size_pt=9.5, color=DARK)


def add_skill_row(doc, label, values):
    para = doc.add_paragraph()
    _set_spacing(para, before_pt=0.9, after_pt=0.9)
    run_label = para.add_run(label + ": ")
    _set_font(run_label, size_pt=9, bold=True, color=MID_BLUE)
    run_values = para.add_run(values)
    _set_font(run_values, size_pt=9, color=DARK)


def add_education(doc, degree, institution, date_str, courses=None):
    content_width = 8.5 - (2 * 0.62)
    para = doc.add_paragraph()
    _set_spacing(para, after_pt=0.8)
    _add_tab_stop(para, content_width)

    run_deg = para.add_run(degree)
    _set_font(run_deg, size_pt=10, bold=True, color=NAVY)
    para.add_run("\t")
    run_date = para.add_run(date_str)
    _set_font(run_date, size_pt=9, italic=True, color=GREY)

    para2 = doc.add_paragraph()
    _set_spacing(para2, after_pt=0)
    inst_text = institution
    if courses:
        inst_text += f"  ·  Courses: {courses}"
    run_inst = para2.add_run(inst_text)
    _set_font(run_inst, size_pt=9, color=GREY)


def add_languages(doc, text):
    para = doc.add_paragraph()
    _set_spacing(para, after_pt=0)
    run = para.add_run(text)
    _set_font(run, size_pt=9.5, color=DARK)


def add_project(doc, name, description):
    para = doc.add_paragraph()
    _set_spacing(para, before_pt=4.25, after_pt=0.6)
    run_name = para.add_run(name)
    _set_font(run_name, size_pt=11, bold=True, color=NAVY)

    para2 = doc.add_paragraph(style="List Paragraph")
    _set_spacing(para2, before_pt=0.6, after_pt=0.6)
    pPr = para2._p.get_or_add_pPr()
    numPr = OxmlElement("w:numPr")
    ilvl = OxmlElement("w:ilvl")
    ilvl.set(qn("w:val"), "0")
    numId = OxmlElement("w:numId")
    numId.set(qn("w:val"), "1")
    numPr.append(ilvl)
    numPr.append(numId)
    pPr.insert(0, numPr)
    run2 = para2.add_run(description)
    _set_font(run2, size_pt=9.5, color=DARK)


def _setup_bullet_numbering(doc):
    """Add bullet list numbering definition to the document."""
    numbering_part = doc.part.numbering_part
    if numbering_part is None:
        # Create numbering XML from scratch
        from docx.opc.part import Part
        from docx.opc.packuri import PackURI
        numbering_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:abstractNum w:abstractNumId="0">
    <w:multiLevelType w:val="hybridMultilevel"/>
    <w:lvl w:ilvl="0">
      <w:start w:val="1"/>
      <w:numFmt w:val="bullet"/>
      <w:lvlText w:val="&#x203A;"/>
      <w:lvlJc w:val="left"/>
      <w:pPr>
        <w:ind w:left="360" w:hanging="360"/>
      </w:pPr>
      <w:rPr>
        <w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/>
        <w:sz w:val="19"/>
      </w:rPr>
    </w:lvl>
  </w:abstractNum>
  <w:num w:numId="1">
    <w:abstractNumId w:val="0"/>
  </w:num>
</w:numbering>'''
        part = Part(
            PackURI("/word/numbering.xml"),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml",
            numbering_xml.encode("utf-8"),
            doc.part.package,
        )
        doc.part.relate_to(part, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering")
    else:
        # Add to existing numbering
        nsmap = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        root = numbering_part._element

        abstract = OxmlElement("w:abstractNum")
        abstract.set(qn("w:abstractNumId"), "99")
        mlt = OxmlElement("w:multiLevelType")
        mlt.set(qn("w:val"), "hybridMultilevel")
        abstract.append(mlt)

        lvl = OxmlElement("w:lvl")
        lvl.set(qn("w:ilvl"), "0")
        start = OxmlElement("w:start"); start.set(qn("w:val"), "1"); lvl.append(start)
        fmt = OxmlElement("w:numFmt"); fmt.set(qn("w:val"), "bullet"); lvl.append(fmt)
        txt = OxmlElement("w:lvlText"); txt.set(qn("w:val"), "\u203a"); lvl.append(txt)
        jc = OxmlElement("w:lvlJc"); jc.set(qn("w:val"), "left"); lvl.append(jc)
        pPr2 = OxmlElement("w:pPr")
        ind = OxmlElement("w:ind"); ind.set(qn("w:left"), "360"); ind.set(qn("w:hanging"), "360")
        pPr2.append(ind); lvl.append(pPr2)
        rPr2 = OxmlElement("w:rPr")
        fonts = OxmlElement("w:rFonts")
        fonts.set(qn("w:ascii"), "Calibri"); fonts.set(qn("w:hAnsi"), "Calibri")
        sz = OxmlElement("w:sz"); sz.set(qn("w:val"), "19")
        rPr2.append(fonts); rPr2.append(sz); lvl.append(rPr2)
        abstract.append(lvl)
        root.append(abstract)

        num = OxmlElement("w:num")
        num.set(qn("w:numId"), "1")
        aid = OxmlElement("w:abstractNumId"); aid.set(qn("w:val"), "99")
        num.append(aid)
        root.append(num)


def generate_cv(cv_data: dict, output_path: str):
    """
    Generate a tailored CV .docx file.

    cv_data keys:
        title (str)          — subtitle under name, e.g. "AI Engineer"
        about (str)          — 2-3 sentence about paragraph
        jobs (list)          — list of dicts:
                               { title, company, dates, bullets: [str] }
        skills (list)        — list of dicts: { label, values }
        projects (list)      — list of dicts: { name, description } — optional
        company_name (str)   — used in filename only, passed through
    """
    doc = Document()

    # ── Page setup ─────────────────────────────────────────────────────────
    section = doc.sections[0]
    section.page_width  = Inches(8.5)
    section.page_height = Inches(11)
    margin = Inches(0.62)
    section.top_margin    = margin
    section.bottom_margin = margin
    section.left_margin   = margin
    section.right_margin  = margin

    # ── Bullet numbering ───────────────────────────────────────────────────
    _setup_bullet_numbering(doc)

    # ── Header ─────────────────────────────────────────────────────────────
    add_name(doc, "Daniel Zaslavsky")
    add_contact_line(doc, [
        "052-5956-113",
        "dani.zaslavsky@gmail.com",
        "LinkedIn",
        "GitHub",
    ])
    add_title(doc, cv_data["title"])
    add_about(doc, cv_data["about"])

    # ── Experience ─────────────────────────────────────────────────────────
    add_section_header(doc, "EXPERIENCE")
    for job in cv_data["jobs"]:
        add_job_header(doc, job["title"], job["company"], job["dates"])
        for bullet in job["bullets"]:
            add_bullet(doc, bullet)

    # ── Projects (optional) ────────────────────────────────────────────────
    if cv_data.get("projects"):
        add_section_header(doc, "PROJECTS")
        for proj in cv_data["projects"]:
            add_project(doc, proj["name"], proj["description"])

    # ── Skills ─────────────────────────────────────────────────────────────
    add_section_header(doc, "SKILLS")
    for skill in cv_data["skills"]:
        add_skill_row(doc, skill["label"], skill["values"])

    # ── Education ──────────────────────────────────────────────────────────
    add_section_header(doc, "EDUCATION")
    add_education(
        doc,
        "BSc, Information Systems Engineering",
        "Ben-Gurion University of the Negev",
        "2020–2024",
        courses="Data Science, Algorithms, Information Retrieval, Data Structures",
    )

    # ── Languages ──────────────────────────────────────────────────────────
    add_section_header(doc, "LANGUAGES")
    add_languages(doc, "English and Hebrew: Native  ·  Russian: Intermediate")

    doc.save(output_path)
    return output_path