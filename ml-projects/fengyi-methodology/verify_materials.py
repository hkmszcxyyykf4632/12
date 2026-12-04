"""Verify preparation artifacts and render pages; no model evaluation is performed."""
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path
from docx import Document
from pypdf import PdfReader
import pypdfium2 as pdfium

ROOT=Path(__file__).resolve().parent
WORK=ROOT.parents[2]/"fengyi-methodology-check-20261204"
DOCX=ROOT/"峰弈分析预测与复盘方法总纲.docx"
PDF=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else WORK/"峰弈分析预测与复盘方法总纲.pdf"

def main():
    md=(ROOT/"峰弈分析预测与复盘方法总纲.md").read_text(encoding="utf-8")
    src=json.loads((ROOT/"user-method-evidence.json").read_text(encoding="utf-8"))["sources"]
    rules=json.loads((ROOT/"method-rules.json").read_text(encoding="utf-8"))["rules"]
    examples=[json.loads(x) for x in (ROOT/"teaching-examples.jsonl").read_text(encoding="utf-8").splitlines()]
    cases=json.loads((ROOT/"acceptance-cases.json").read_text(encoding="utf-8"))["cases"]
    sids={x["id"] for x in src}; rids={x["id"] for x in rules}
    assert len(sids)==len(src)==77
    assert len(rids)==len(rules)==67
    assert all(set(r["evidenceIds"])<=sids for r in rules)
    assert set(re.findall(r"\b(?:U\d{2}|A\d{1,3})\b",md))<=sids
    assert all(set(x["ruleIds"])<=rids for x in examples+cases)
    assert all(x["kind"]=="synthetic_rule_teaching" and not x["contains_real_event_outcomes"] for x in examples)
    assert all([m["role"] for m in x["messages"]]==["system","user","assistant"] for x in examples)
    assert len(examples)==24 and len(cases)==18
    with zipfile.ZipFile(DOCX) as z:
        assert z.testzip() is None
        xml=z.read("word/document.xml").decode()
        assert "TOC" in xml
        assert "w:hyperlink" in xml
        assert "numPr" in xml
    doc=Document(DOCX)
    paragraphs=[p.text for p in doc.paragraphs]
    for line in md.splitlines():
        if line.startswith("## "): assert line[3:] in paragraphs,line
        if line.startswith("### "): assert line[4:] in paragraphs,line
    assert len(doc.tables)==3
    # Independent arithmetic checks for the worked examples.
    assert 3*100*2+3*10*2==660
    assert 100/10*40-300==100
    assert 100/10*12+100/10*13-300==-50
    assert abs((1+1)/(1+9)-.2)<1e-12
    assert abs(50*(1.9-1)-45)<1e-9
    assert abs(10/30-1/3)<1e-12
    reader=PdfReader(PDF)
    page_text=[p.extract_text() or "" for p in reader.pages]
    assert all(len(t.strip())>20 for t in page_text)
    assert len(page_text)>=30
    joined="".join(page_text)
    assert re.search(r"8\.2\s*一份完整复盘的顺序\s*1\.\s*固定原预测",joined), "Review list must restart at one."
    for title in ["一、用户真正要建立的分析体系","十二、统计、命中率与模拟投注","十四、如何把本文件用于微调","附录三、用户原话索引"]:
        assert title in joined,title
    render_dir=WORK/"pages"; render_dir.mkdir(parents=True,exist_ok=True)
    pdf=pdfium.PdfDocument(PDF)
    for i in range(len(pdf)):
        page=pdf[i]
        bitmap=page.render(scale=96/72)
        im=bitmap.to_pil()
        im.save(render_dir/f"page-{i+1:02}.png")
        bitmap.close(); page.close()
    pdf.close()
    stats=[{"page":i+1,"text_characters":len(t),"first":t[:100].replace("\n"," "),"last":t[-80:].replace("\n"," ")}
           for i,t in enumerate(page_text)]
    (WORK/"page-review-index.json").write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding="utf-8")
    report={"status":"structural_and_arithmetic_checks_passed_visual_review_pending",
        "date":"2026-12-04","pages":len(page_text),
        "main_text_characters":len(md),"main_han_characters":sum("\u4e00"<=c<="\u9fff" for c in md),
        "word_text_characters":sum(len(t) for t in paragraphs)+sum(len(c.text) for tb in doc.tables for row in tb.rows for c in row.cells),
        "evidence_entries":len(src),"rules":len(rules),"teaching_examples":len(examples),"acceptance_cases":len(cases),
        "checks":{"evidence_and_rule_references":True,"synthetic_example_labels":True,"native_docx_structure":True,
                  "all_main_and_subheadings_present":True,"six_worked_arithmetic_examples":True,"pdf_nonempty_pages":True,
                  "toc_exported":True,"page_images_created":len(page_text)},
        "visual_review":{"all_pages":False,"notes":"Pending per-page image inspection."},
        "limitations":["No model was trained or evaluated.","Teaching cases are not an independent predictive test set.",
                       "Current user-history excerpts do not invent message dates.",
                       "External Macau settlement rules page could not be retrieved; arithmetic is marked generic."],
        "artifacts":{"docx_sha256":hashlib.sha256(DOCX.read_bytes()).hexdigest(),"pdf_sha256":hashlib.sha256(PDF.read_bytes()).hexdigest()}}
    (ROOT/"validation.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:report[k] for k in ["status","pages","main_text_characters","main_han_characters","word_text_characters","evidence_entries","rules","teaching_examples","acceptance_cases"]},ensure_ascii=False))
    print(json.dumps(stats,ensure_ascii=False))

if __name__=="__main__": main()
