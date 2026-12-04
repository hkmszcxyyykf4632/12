"""Author editable DOCX from the reviewed method text and evidence register."""
import json
import re
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT

ROOT=Path(__file__).resolve().parent
TITLE="峰弈分析、预测与复盘方法总纲"
OUT=ROOT/"峰弈分析预测与复盘方法总纲.docx"
MD=ROOT/"峰弈分析预测与复盘方法总纲.md"

def font_style(style, size=12, bold=None):
    style.font.name="Times New Roman"
    style.font.size=Pt(size)
    style.font.color.rgb=RGBColor(0,0,0)
    if bold is not None: style.font.bold=bold
    rp=style.element.get_or_add_rPr()
    f=rp.find(qn("w:rFonts"))
    if f is None: f=OxmlElement("w:rFonts"); rp.insert(0,f)
    for attr in list(f.attrib):
        if attr.endswith("Theme"): del f.attrib[attr]
    for k,v in (("ascii","Times New Roman"),("hAnsi","Times New Roman"),("cs","Times New Roman"),("eastAsia","SimSun")):
        f.set(qn("w:"+k),v)

def rich_text(p,text):
    pattern=re.compile(r"\[([^\]]+)\]\((https?://[^)]+)\)")
    pos=0
    for m in pattern.finditer(text):
        p.add_run(text[pos:m.start()])
        link=OxmlElement("w:hyperlink")
        link.set(qn("r:id"),p.part.relate_to(m.group(2),RT.HYPERLINK,is_external=True))
        r=OxmlElement("w:r"); prop=OxmlElement("w:rPr")
        color=OxmlElement("w:color"); color.set(qn("w:val"),"174D3A"); prop.append(color)
        under=OxmlElement("w:u"); under.set(qn("w:val"),"single"); prop.append(under)
        r.append(prop); t=OxmlElement("w:t"); t.text=m.group(1); r.append(t)
        link.append(r); p._p.append(link); pos=m.end()
    p.add_run(text[pos:])

def setup(doc):
    sec=doc.sections[0]
    sec.page_width=Inches(8.5); sec.page_height=Inches(11)
    sec.top_margin=sec.bottom_margin=sec.left_margin=sec.right_margin=Inches(1)
    sec.header_distance=sec.footer_distance=Inches(.45)
    for name in ["Normal","Title","Subtitle","Heading 1","Heading 2","Heading 3","List Bullet","List Number","Header","Footer","Caption","TOC Heading"]:
        if name in doc.styles: font_style(doc.styles[name])
    normal=doc.styles["Normal"]
    normal.paragraph_format.line_spacing=1.1
    normal.paragraph_format.space_after=Pt(6)
    normal.paragraph_format.widow_control=True
    for name,sz in [("Title",18),("Heading 1",15),("Heading 2",13),("Heading 3",12)]:
        s=doc.styles[name]; font_style(s,sz,True)
        s.paragraph_format.space_before=Pt(12)
        s.paragraph_format.space_after=Pt(6)
        s.paragraph_format.keep_with_next=True
        for b in s.element.xpath("./w:pPr/w:pBdr"): b.getparent().remove(b)
    for name in ["Header","Footer"]:
        font_style(doc.styles[name],9)
    hp=sec.header.paragraphs[0]; hp.text="峰弈方法规范　版本 1.0"; hp.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    fp=sec.footer.paragraphs[0]; fp.alignment=WD_ALIGN_PARAGRAPH.CENTER
    fp.add_run("第 ")
    fld=OxmlElement("w:fldSimple"); fld.set(qn("w:instr"),"PAGE"); fp._p.append(fld)
    fp.add_run(" 页")
    settings=doc.settings.element
    upd=OxmlElement("w:updateFields"); upd.set(qn("w:val"),"true"); settings.append(upd)
    doc.core_properties.title=TITLE
    doc.core_properties.subject="用户方法整理、证据索引和轻量模型微调准备"
    doc.core_properties.author="峰弈科技"
    doc.core_properties.keywords="赔率变化,预测,复盘,赛马,股票,微调"
    doc.core_properties.comments="方法规范与教学材料；不是已训练模型或预测效果证明。"

def add_table(doc, lines):
    rows=[[c.strip() for c in line.strip().strip("|").split("|")] for line in lines]
    rows=[r for r in rows if not all(re.fullmatch(r":?-+:?",c) for c in r)]
    n=len(rows[0]); widths=[1.2,2.65,2.65] if n==3 else [6.5/n]*n
    table=doc.add_table(rows=0, cols=n)
    table.alignment=WD_TABLE_ALIGNMENT.CENTER; table.autofit=False
    for col,w in zip(table.columns,widths): col.width=Inches(w)
    pr=table._tbl.tblPr
    borders=OxmlElement("w:tblBorders")
    for edge in ["top","left","bottom","right","insideH","insideV"]:
        b=OxmlElement("w:"+edge); b.set(qn("w:val"),"single"); b.set(qn("w:sz"),"4"); b.set(qn("w:color"),"D9D9D9"); borders.append(b)
    pr.append(borders)
    for ix,row in enumerate(rows):
        cells=table.add_row().cells
        trpr=cells[0]._tc.getparent().get_or_add_trPr()
        if ix==0:
            repeat=OxmlElement("w:tblHeader"); repeat.set(qn("w:val"),"true"); trpr.append(repeat)
        for j,txt in enumerate(row):
            cells[j].width=Inches(widths[j]); cells[j].vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.TOP
            p=cells[j].paragraphs[0]; p.paragraph_format.space_after=Pt(4); p.paragraph_format.space_before=Pt(3)
            p.paragraph_format.keep_with_next=ix==0
            rich_text(p,txt)
            if ix==0:
                for r in p.runs: r.bold=True
                sh=OxmlElement("w:shd"); sh.set(qn("w:fill"),"E7E9E8"); cells[j]._tc.get_or_add_tcPr().append(sh)
    doc.add_paragraph().paragraph_format.space_after=Pt(0)

def new_numbering(doc):
    root=doc.part.numbering_part.element
    abstract_ids=[int(x.get(qn("w:abstractNumId"))) for x in root.findall(qn("w:abstractNum"))]
    num_ids=[int(x.get(qn("w:numId"))) for x in root.findall(qn("w:num"))]
    aid=max(abstract_ids,default=-1)+1; nid=max(num_ids,default=0)+1
    abstract=OxmlElement("w:abstractNum"); abstract.set(qn("w:abstractNumId"),str(aid))
    nsid=OxmlElement("w:nsid"); nsid.set(qn("w:val"),f"{0x4F590000+aid:08X}"); abstract.append(nsid)
    kind=OxmlElement("w:multiLevelType"); kind.set(qn("w:val"),"singleLevel"); abstract.append(kind)
    lvl=OxmlElement("w:lvl"); lvl.set(qn("w:ilvl"),"0")
    for tag,val in [("start","1"),("numFmt","decimal"),("lvlText","%1."),("lvlJc","left")]:
        el=OxmlElement("w:"+tag); el.set(qn("w:val"),val); lvl.append(el)
    pp=OxmlElement("w:pPr"); indent=OxmlElement("w:ind")
    indent.set(qn("w:left"),"360"); indent.set(qn("w:hanging"),"360"); pp.append(indent); lvl.append(pp)
    abstract.append(lvl)
    first_num=root.find(qn("w:num"))
    root.insert(root.index(first_num) if first_num is not None else len(root),abstract)
    num=OxmlElement("w:num"); num.set(qn("w:numId"),str(nid))
    link=OxmlElement("w:abstractNumId"); link.set(qn("w:val"),str(aid)); num.append(link)
    override=OxmlElement("w:lvlOverride"); override.set(qn("w:ilvl"),"0")
    restart=OxmlElement("w:startOverride"); restart.set(qn("w:val"),"1")
    override.append(restart); num.append(override); root.append(num)
    return nid

def main():
    doc=Document(); setup(doc)
    doc.add_paragraph(TITLE,"Title")
    doc.add_paragraph("用户方法整理与 AI 微调规范","Subtitle")
    doc.add_paragraph("版本 1.0　2026年12月4日")
    doc.add_paragraph("预测要明确，复盘要取证；先实践，再让数据验证方法。")
    doc.add_paragraph("适用范围：足球、赛马、关注股票及相关市场研究；含统计、模拟、教学样例与原话索引。预测与复盘按轻量系统设计，视频制作另行安排。")
    doc.add_paragraph("本文保留用户要求与后续纠正，把研究假设、工程建议和未决参数分别标记。完成文档不等于完成模型训练，也不代表已证明预测有效。")
    doc.add_page_break()
    p=doc.add_paragraph("阅读目录")
    p.runs[0].bold=True; p.runs[0].font.size=Pt(15)
    p=doc.add_paragraph()
    field=OxmlElement("w:fldSimple"); field.set(qn("w:instr"),'TOC \\o "1-1" \\h \\z \\u')
    p._p.append(field)
    doc.add_page_break()
    lines=MD.read_text(encoding="utf-8").splitlines()
    i=0; list_id=None
    while i<len(lines):
        line=lines[i].strip()
        if not line or line.startswith("# ") or line=="用户方法整理与 AI 微调规范" or line.startswith("版本："):
            i+=1; continue
        if line.startswith("|"):
            block=[]
            while i<len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i]); i+=1
            add_table(doc,block); continue
        if line.startswith("## "):
            doc.add_paragraph(line[3:],"Heading 1")
        elif line.startswith("### "):
            doc.add_paragraph(line[4:],"Heading 2")
        elif line.startswith("- "):
            rich_text(doc.add_paragraph(style="List Bullet"),line[2:])
        elif re.match(r"^\d+\. ",line):
            ordinal,content=line.split(". ",1)
            if ordinal=="1" or list_id is None: list_id=new_numbering(doc)
            p=doc.add_paragraph()
            prop=p._p.get_or_add_pPr(); np=OxmlElement("w:numPr")
            level=OxmlElement("w:ilvl"); level.set(qn("w:val"),"0"); np.append(level)
            ni=OxmlElement("w:numId"); ni.set(qn("w:val"),str(list_id)); np.append(ni); prop.append(np)
            rich_text(p,content)
        else:
            rich_text(doc.add_paragraph(),line)
        i+=1
    doc.add_page_break()
    doc.add_paragraph("附录三、用户原话索引","Heading 1")
    doc.add_paragraph("U编号为本轮按主题建立的索引，没有伪造原消息号或日期；A编号为2026年11月20日导出的早期归档消息序号。以下为方法相关摘录，连续多条原话以换行区分；U72是选择题上下文，并非用户逐字发言。")
    sources=json.loads((ROOT/"user-method-evidence.json").read_text(encoding="utf-8"))["sources"]
    for s in sources:
        p=doc.add_paragraph()
        p.paragraph_format.keep_with_next=True
        p.add_run(s["id"]+"　"+s["topic"]).bold=True
        for q in s["excerpts"]:
            p=doc.add_paragraph()
            p.paragraph_format.left_indent=Inches(.15)
            p.paragraph_format.space_after=Pt(4)
            rich_text(p,"“"+q.replace("\n"," ")+"”")
        if s.get("timestamp"):
            p=doc.add_paragraph("原归档时间："+s["timestamp"]+"；消息序号："+str(s["message_index"])+"。")
            p.paragraph_format.space_after=Pt(8)
        if s["id"]=="U72": doc.add_paragraph(s["note"])
    doc.save(OUT)
    print(json.dumps({"docx":str(OUT),"paragraphs":len(doc.paragraphs),"tables":len(doc.tables),"source_entries":len(sources)},ensure_ascii=False))

if __name__=="__main__": main()
