from pathlib import Path
from copy import deepcopy
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree as E
from docx import Document
import json, re, shutil

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parent / '數學' / '2026-27下學期進度表'
OUT.mkdir(exist_ok=True)
SRC = ROOT / 'sources' / '2025-26下學期'
SRC.mkdir(exist_ok=True)
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
M = 'http://schemas.openxmlformats.org/officeDocument/2006/math'
NS = {'w':W,'m':M}
cycles = {1:('18/1','26/1'),2:('27/1','18/2'),3:('19/2','26/2'),4:('1/3','16/3'),5:('17/3','8/4'),6:('9/4','19/4'),7:('20/4','28/4'),8:('29/4','6/5'),9:('7/5','18/5'),10:('19/5','26/5'),11:('27/5','10/6'),12:('11/6','18/6')}
files = [('p2','25-26二下數學進度-9ecceb8abfb7.docx','2026-27_二年級_下學期數學進度_草稿_v1.docx',2),('p6','2025-26 6數下學期進度(A冊)-694248995640.docx','2026-27_六年級_下學期數學進度_A冊_草稿_v1.docx',1),('p6','2025-26 6數下學期進度(B冊)-6e66dbf50a1b.docx','2026-27_六年級_下學期數學進度_B冊_草稿_v1.docx',1)]
fields = ['date','week','strand','unit','learningUnit','lesson','objectives','resources','periods','content','worksheets','notes']
def text(node):
    parts=[]
    for n in node.iter():
        if n.tag == '{'+W+'}t' or n.tag == '{'+M+'}t': parts.append(n.text or '')
        elif n.tag in ['{'+W+'}br','{'+W+'}cr']: parts.append('\n')
        elif n.tag == '{'+W+'}tab': parts.append('\t')
        elif n.tag == '{'+W+'}sym':
            code=n.get('{'+W+'}char'); parts.append({'F070':'π','F0B9':'≠'}.get(code,''))
        elif n.tag == '{'+M+'}f':
            pass
    return ''.join(parts)
def celltext(cell):
    parts=[]
    for p in cell._tc.findall('w:p',NS):
        cp=deepcopy(p)
        for f in cp.findall('.//m:f',NS):
            a=''.join(f.find('m:num',NS).itertext()); b=''.join(f.find('m:den',NS).itertext())
            t=E.Element('{'+W+'}t'); t.text='[[frac:'+a+':'+b+']]'; f.getparent().replace(f,t)
        parts.append(text(cp))
    return '\n'.join(parts).strip()
def setp(p,s):
    runs=p.findall('w:r',NS)
    r=runs[0] if runs else E.SubElement(p,'{'+W+'}r')
    for rr in runs:
        for child in list(rr):
            if child.tag!='{'+W+'}rPr': rr.remove(child)
    for i,line in enumerate(s.split('\n')):
        if i:E.SubElement(r,'{'+W+'}br')
        t=E.SubElement(r,'{'+W+'}t');t.text=line;t.set('{http://www.w3.org/XML/1998/namespace}space','preserve')
def setcell(c,s):
    ps=c._tc.findall('w:p',NS)
    setp(ps[0],s)
    for p in ps[1:]:c._tc.remove(p)
fixes=[]
def fixfields(root):
    for p in root.findall('.//w:p',NS):
        children=list(p); start=None
        for idx,ch in enumerate(children):
            types=ch.findall('.//w:fldChar',NS)
            if any(n.get('{'+W+'}fldCharType')=='begin' for n in types):start=idx
            if start is not None and any(n.get('{'+W+'}fldCharType')=='end' for n in types):
                group=children[start:idx+1]
                instr=''.join(n.text or '' for g in group for n in g.findall('.//w:instrText',NS))
                m=re.search(r'\\F\(([^,]+),([^\)]+)\)',instr,re.I)
                if m:
                    math=E.Element('{'+M+'}oMath');f=E.SubElement(math,'{'+M+'}f')
                    for tag,val in [('num',m[1]),('den',m[2])]:
                        sub=E.SubElement(f,'{'+M+'}'+tag);r=E.SubElement(sub,'{'+M+'}r');E.SubElement(r,'{'+M+'}t').text=val
                    p.insert(p.index(group[0]),math)
                    for g in group:p.remove(g)
                    fixes.append(instr)
                start=None
    for sym in root.findall('.//w:sym',NS):
        code=sym.get('{'+W+'}char')
        if code in ['F070','F0B9']:
            t=E.Element('{'+W+'}t');t.text={'F070':'π','F0B9':'≠'}[code]
            sym.getparent().replace(sym,t)
def clean_notes(s):
    lines=s.splitlines(); kept=[]; skip=False
    for line in lines:
        z=line.strip()
        if re.search(r'\d\s*/\s*\d|進評|第二次考試|第三次考試|評核6|評核2|教師發展|搬遷|新校適應|English Reading|農曆新年|復活節|勞動節|佛誕|端午節|校慶日|送舊迎新',z):
            skip=True;continue
        if skip and (not z or re.match(r'^[\d\s、,\-至()上下AB冊課]+$',z) or '學期' in z or z in ['節及復活節假期','技能運用評估','(量度及貨幣)']):continue
        skip=False
        if z:kept.append(z)
    return '\n\n'.join(kept)
grades={code:{'id':code,'name':name,'source':[],'rows':[],'references':[]} for code,name in [('p2','二年級'),('p6','六年級')]}
audit=[]
for code,fn,oname,nt in files:
    src=Path('/home/.z/chat-uploads')/fn;shutil.copy2(src,SRC/fn)
    target=OUT/oname;shutil.copy2(src,target)
    with ZipFile(src) as z:root=E.fromstring(z.read('word/document.xml'))
    fixfields(root)
    for p in root.findall('./w:body/w:p',NS):
        s=''.join(n.text or '' for n in p.findall('.//w:t',NS))
        if '2025 至 2026' in s:
            s=s.replace('2025 至 2026','2026 至 2027')
            s=s.replace('王韋思','待核定').replace('薛健榮','待核定')
            nodes=p.findall('.//w:t',NS)
            offset=0
            for node in nodes:
                size=len(node.text or '')
                node.text=s[offset:offset+size]
                offset+=size
    title=root.find('./w:body/w:p',NS)
    if title is not None:
        nodes=title.findall('.//w:t',NS)
        if nodes:nodes[-1].text=(nodes[-1].text or '')+'【修訂草稿】'
    with ZipFile(src) as zin, ZipFile(target,'w',ZIP_DEFLATED) as zout:
        for item in zin.infolist():zout.writestr(item,E.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True) if item.filename=='word/document.xml' else zin.read(item.filename))
    if code=='p6' and 'B冊' in oname:
        firstrow=root.findall('.//w:tbl',NS)[0].findall('w:tr',NS)[1]
        for flag in firstrow.findall('w:trPr/w:cantSplit',NS):flag.getparent().remove(flag)
        with ZipFile(src) as zin, ZipFile(target,'w',ZIP_DEFLATED) as zout:
            for part in zin.infolist():zout.writestr(part,E.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True) if part.filename=='word/document.xml' else zin.read(part.filename))
    d=Document(target);g=grades[code];g['source'].append(oname)
    lastcycle=1
    for ti,t in enumerate(d.tables[:nt]):
        for ri,row in enumerate(t.rows[1:],2):
            cells=row.cells
            vals=[celltext(c) for c in cells]
            if not any(vals):continue
            lesson=re.search(r'第(\d+)課',vals[5]);n=int(lesson[1]) if lesson else None
            if n:
                lastcycle=({1:1,2:1,3:2,4:2,5:3,6:3,7:4,8:4,9:5,10:5,11:6,12:6,13:7,14:7,15:8,16:8,17:9,18:9,19:10,20:10,21:11} if code=='p2' else {1:1,2:1,3:2,4:2,5:3,6:4,7:5,8:5,9:6,10:6,11:7,12:7,13:8,14:8,15:9,16:9,17:10,18:10,19:11})[n]
            a,b=cycles[lastcycle]
            if code=='p2' and lastcycle==11:b='2/6'
            if code=='p6' and n==19:a,b='10/6','18/6'
            setcell(cells[0],a+'\n|\n'+b);setcell(cells[1],str(lastcycle))
            notes=clean_notes(vals[11])
            if n==1 or (code=='p6' and n==11):notes+='\n\n修訂草稿：課本版本、節數容量、校本評估日期及範圍待科組核定。日期按27/8/2026教師行事曆重排。'
            if code=='p2' and n==11:
                for p in cells[6].paragraphs:
                    for r in p.runs:
                        if '能製作象形圖' in r.text:r.text=r.text.replace('能製作象形圖','能製作方塊圖')
            if code=='p2' and n in [9,17]:
                notes+='\n\n銜接：上學期迪士尼主題學習已接觸象形圖及方向；本單元先診斷，再深化及遷移，非首次接觸。'
            if not n and '技能運用評估' in vals[11]:notes+='\n\n技能運用評估（量度及貨幣）：試後進行，日期待定。'
            setcell(cells[11],notes.strip())
            vals=[celltext(c) for c in cells]
            if vals[4].startswith('6M4\n`'):setcell(cells[4],vals[4].replace('`',''))
            vals=[celltext(c) for c in cells]
            item=dict(zip(fields,vals));item.update(id=f'{code}-lower-{len(g["rows"])+1}',sourceLocation=f'{oname} · 表{ti+1}／第{ri}列',dateLabel=a+' — '+b,kind='lesson' if n else 'note',duplicates=[])
            g['rows'].append(item)
    for ti,t in enumerate(d.tables[nt:],nt+1):
        first=' '.join(celltext(c) for c in t.rows[0].cells)
        title=('智慧' if code=='p2' and ti==3 else '堅毅' if code=='p2' and ti==4 else '喜樂')+'表現指標'
        ref={'title':title,'sourceLocation':oname+' · 表'+str(ti),'items':[[celltext(c) for c in r.cells] for r in t.rows]}
        if not any(x['title']==title and x['items']==ref['items'] for x in g['references']):g['references'].append(ref)
    with ZipFile(src) as zin, ZipFile(target,'w',ZIP_DEFLATED) as zout:
        for part in zin.infolist():
            zout.writestr(part,E.tostring(d.element,xml_declaration=True,encoding='UTF-8',standalone=True) if part.filename=='word/document.xml' else zin.read(part.filename))
    with ZipFile(src) as za,ZipFile(target) as zb:
        unchanged=[n for n in za.namelist() if n!='word/document.xml' and n in zb.namelist() and za.read(n)==zb.read(n)]
        changed=[n for n in za.namelist() if n!='word/document.xml' and (n not in zb.namelist() or za.read(n)!=zb.read(n))]
    audit.append({'file':oname,'sourceTables':len(Document(src).tables),'outputTables':len(d.tables),'unchangedParts':len(unchanged),'changedOtherParts':changed,'sectionsPreserved': all(a._sectPr.xml==b._sectPr.xml for a,b in zip(Document(src).sections,d.sections))})
for g in grades.values():g['source']='、'.join(g['source'])
lower={'title':'2026–27 數學科下學期教學進度（修訂草稿）','school':'郭怡雅神父紀念學校','status':'修訂草稿；校本評估日期、範圍及節數容量待核','calendarSource':'2026–27教師行事曆（27/8/2026修訂）','grades':list(grades.values())}
(ROOT/'data-lower.json').write_text(json.dumps(lower,ensure_ascii=False,indent=2)+'\n')
(OUT/'結構核對.json').write_text(json.dumps({'documents':audit,'recoveredFractionFields':fixes,'counts':{k:{'rows':len(g['rows']),'lessons':sum(r['kind']=='lesson' for r in g['rows']),'periods':sum(int(r['periods'].strip()) for r in g['rows'] if r['periods'].strip().isdigit())} for k,g in grades.items()}},ensure_ascii=False,indent=2))
print(json.dumps({'audit':audit,'fractions':len(fixes),'counts':{k:len(v['rows']) for k,v in grades.items()}},ensure_ascii=False))
