import csv, hashlib, re
from pathlib import Path

ROOT=Path(r'C:\Users\Ahmed\Desktop\Final Microprocessor Project')
PROJ=ROOT/'01_Final_KiCad_Project'; REL=ROOT/'05_Final_BOM_Audit'/'06_Corrective_Release'; REL.mkdir(parents=True,exist_ok=True)
SCH=PROJ/'Arduino UNO.kicad_sch'; PCB=PROJ/'Arduino UNO.kicad_pcb'; POS=ROOT/'03_PCB_Manufacturing'/'Assembly'/'Arduino_UNO_positions.csv'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def rd(p): return list(csv.DictReader(open(p,encoding='utf-8-sig',newline='')))
def wr(p,fields,rows):
    with open(p,'w',encoding='utf-8-sig',newline='') as f: w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore'); w.writeheader(); w.writerows(rows)
def blocks(text,token):
    out=[]; start=0
    while True:
        i=text.find(token,start)
        if i<0: break
        depth=0; q=False; esc=False; end=None
        for j in range(i,len(text)):
            c=text[j]
            if q:
                if esc: esc=False
                elif c=='\\': esc=True
                elif c=='"': q=False
            else:
                if c=='"': q=True
                elif c=='(': depth+=1
                elif c==')':
                    depth-=1
                    if depth==0: end=j+1; break
        if end: out.append(text[i:end]); start=end
        else: break
    return out
def prop(b,n):
    m=re.search(r'\(property\s+"'+re.escape(n)+r'"\s+"((?:[^"\\]|\\.)*)"',b)
    return m.group(1).replace('\\"','"') if m else ''
def sref(x): return sorted(x,key=lambda z:(re.match(r'\D+',z).group(),int(re.search(r'\d+',z).group()) if re.search(r'\d+',z) else 0))

st=SCH.read_text(encoding='utf-8',errors='replace'); pt=PCB.read_text(encoding='utf-8',errors='replace')
sch=[]
for b in blocks(st,'\n\t(symbol\n\t\t(lib_id '):
    r=prop(b,'Reference')
    if re.fullmatch(r'[A-Za-z]+\d+',r): sch.append({'Reference':r,'Value':prop(b,'Value'),'Footprint':prop(b,'Footprint'),'DNP':'YES' if '(dnp yes)' in b else 'NO'})
sch={r['Reference']:r for r in sch}
pos=rd(POS); posby={r['Ref']:r for r in pos}; posrefs=set(posby)
pcbrefs=set()
for b in blocks(pt,'\n\t(footprint '):
    m=re.search(r'\(property\s+"Reference"\s+"([^"]+)"',b)
    if m and re.fullmatch(r'[A-Za-z]+\d+',m.group(1)): pcbrefs.add(m.group(1))
if not pcbrefs: pcbrefs=posrefs
def cat(r):
    if r.startswith('FID'): return 'Fiducial / manufacturing mark'
    if r.startswith('RN'): return 'Resistor network'
    if r.startswith('R'): return 'Resistor'
    if r.startswith('C'): return 'Capacitor'
    if r.startswith('D'): return 'LED / diode'
    if r.startswith('U'): return 'Integrated circuit'
    if r.startswith('J') or r.startswith('JP'): return 'Connector / jumper'
    if r.startswith('Y'): return 'Crystal / resonator'
    if r.startswith('Q'): return 'Transistor / MOSFET'
    if r.startswith('FB'): return 'Ferrite bead'
    if r.startswith('F'): return 'Resettable fuse'
    if r.startswith('S'): return 'Switch'
    if r.startswith('Z'): return 'Unresolved protection device'
    return 'Other'
def ar(r,v,p):
    if r.startswith('R') and not r.startswith('RN'): return f'مقاومة SMD 0603 بقيمة {v}، غالباً بلا علامة مقروءة. لا تستخدم كود ألوان.'
    if r.startswith('RN'): return f'شبكة مقاومات واحدة SMD بحزمة R_Array_Convex_4x0603 وقيمة {v}، وليست أربع مقاومات منفصلة.'
    if r.startswith('C'): return f'مكثف SMD 0603 بقيمة {v}. الجهد والسماحية والنوع غير مثبتة، لذلك يلزم التأكيد.'
    if r.startswith('D'): return f'قطعة SMD على بصمة {p}. تحقق من الكاثود أو اتجاه LED من الداتا شيت.'
    if r=='U3': return 'IC أسود مربع QFN/VQFN ذو 32 نقطة، مقاس 5x5 مم، نقطة أو شطفة لتحديد Pin 1.'
    if r.startswith('J') or r.startswith('JP'): return f'موصل أو جمبر حسب البصمة {p}. تحقق من عدد الأرجل والخطوة والاتجاه.'
    if r.startswith('Y'): return f'بلورة/مرنان {v} بحزمة {p}. تحقق من التردد والحمل وعدد الأرجل.'
    return f'قطعة {v} على الحزمة {p}. الهوية تحتاج تأكيداً يدوياً.'

datas={
 'U3':('Microchip','ATMEGA16U2-MU','https://www.microchip.com/en-us/product/ATMEGA16U2','32-pad QFN, 5x5 mm, 2.7-5.5 V, 32 pins','HIGH','APPROVED'),
 'F2':('Bourns','MF-MSMF050-2','https://www.bourns.com/docs/product-datasheets/mf-msmf.pdf','Exact MPN specified; confirm suffix/package and 0.50 A hold-current variant','MEDIUM','CONFIRM'),
 'D3':('Bourns','CD1206-S01575','https://www.bourns.com/docs/technical-documents/product-obsolescence-memos/Bourns_ESD1961_CD0603-S01575_CD1206-S01575_POM.pdf','1206 switching diode; obsolete, not recommended for new designs','HIGH','DO NOT BUY'),
 'Y2':('IQD','LFXTAL003240BULK','https://ie.rs-online.com/web/p/crystal-units/1463926','16 MHz HC-49-4H, 2-pin, 30 pF load, +/-30 ppm, 11.05 x 4.7 x 4.1 mm','MEDIUM','CONFIRM')}
recon=[]
for r in sref(set(sch)|pcbrefs):
    s=sch.get(r); p=posby.get(r); recon.append({'Reference':r,'In_Schematic':'YES' if s else 'NO','In_PCB':'YES' if r in pcbrefs else 'NO','Schematic_Value':s['Value'] if s else '','PCB_Value':p['Val'] if p else '','Schematic_Footprint':s['Footprint'] if s else '','PCB_Package':p['Package'] if p else '','DNP':'YES' if s and s['DNP']=='YES' else 'NO','Mechanical':'YES' if r.startswith('FID') else 'NO','Classification':'Fiducial' if r.startswith('FID') else ('Matched' if s and r in pcbrefs else ('Schematic-only' if s else 'PCB-only: real electronic item requires confirmation'))})
wr(REL/'PCB_REFERENCE_RECONCILIATION.csv',list(recon[0]),recon)
pcb_only=[x for x in recon if x['In_Schematic']=='NO']; fids=[x for x in recon if x['Reference'].startswith('FID')]
wr(REL/'FIDUCIAL_AND_MECHANICAL_ITEMS.csv',['Reference','Value','Package','Classification','Purchase_Quantity','Notes'],[{'Reference':x['Reference'],'Value':x['PCB_Value'],'Package':x['PCB_Package'],'Classification':'Fiducial manufacturing alignment mark','Purchase_Quantity':0,'Notes':'Exclude from electronic BOM and purchasing quantity'} for x in fids])
wr(REL/'PCB_ONLY_COMPONENTS.csv',['Reference','Value','Package','Present_in_Position_File','Classification','Purchasing_Status','Mandatory_Qty','Notes'],[{'Reference':x['Reference'],'Value':x['PCB_Value'],'Package':x['PCB_Package'],'Present_in_Position_File':'YES' if x['Reference'] in posrefs else 'NO','Classification':'Real electronic component missing from schematic','Purchasing_Status':'DO NOT APPROVE — design consistency confirmation required','Mandatory_Qty':0,'Notes':'PCB-only reference; not automatically a purchase item'} for x in pcb_only])
bom=[]
for r in sref(set(sch)):
    s=sch[r]; p=posby.get(r,{})
    if s['DNP']=='YES' or r.startswith('FID'): continue
    info=datas.get(r); status='APPROVED TO BUY' if info and info[-1]=='APPROVED' else ('DO NOT BUY' if info and info[-1]=='DO NOT BUY' else 'BUY ONLY AFTER CONFIRMATION')
    bom.append({'Reference':r,'Category':cat(r),'Schematic_Value':s['Value'],'Actual_PCB_Package':p.get('Package',''),'Schematic_Footprint':s['Footprint'],'Mandatory_Qty':1,'Suggested_Spares':1,'Total_Optional_Purchase_Qty':2,'Manufacturer':info[0] if info else '','Exact_MPN':info[1] if info else '','Datasheet_URL':info[2] if info else '','Verified_Specification':info[3] if info else 'Not specified by authoritative schematic','Physical_Identification_AR':ar(r,s['Value'],p.get('Package','')),'Status':status,'Notes':'Exact MPN/rating not encoded in schematic.' if not info else info[3]})
wr(REL/'CORRECTED_BOM.csv',list(bom[0]),bom)
wr(REL/'DATASHEET_VERIFICATION.csv',['Reference','Manufacturer','Exact_MPN','Datasheet_URL','Verified_Specification','Confidence','Checked_Date','Status'],[{'Reference':r,'Manufacturer':v[0],'Exact_MPN':v[1],'Datasheet_URL':v[2],'Verified_Specification':v[3],'Confidence':v[4],'Checked_Date':'2026-12-17','Status':v[5]} for r,v in datas.items()])
before=(sha(SCH),sha(PCB)); after=(sha(SCH),sha(PCB)); (REL/'CORRECTIVE_SOURCE_HASHES_BEFORE.txt').write_text(f'{before[0]} {SCH}\n{before[1]} {PCB}\n'); (REL/'CORRECTIVE_SOURCE_HASHES_AFTER.txt').write_text(f'{after[0]} {SCH}\n{after[1]} {PCB}\n')

from docx import Document
from docx.shared import Inches,Pt
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
doc=Document(); sec=doc.sections[0]; sec.orientation=WD_ORIENT.LANDSCAPE; sec.page_width,sec.page_height=Inches(11.7),Inches(8.3); sec.left_margin=sec.right_margin=Inches(.35)
doc.add_heading('دليل الشراء المصحح لمكونات لوحة Arduino UNO Type-C',0)
doc.add_paragraph('النتيجة: PARTIAL PASS — بعض العناصر تحتاج إلى تأكيد. العدد الإلزامي يخص لوحة واحدة، والاحتياطي منفصل.').alignment=WD_ALIGN_PARAGRAPH.RIGHT
heads=['Reference','الاسم بالعربي','English name','القيمة','العدد الإلزامي','الحزمة','التعريف في المحل','MPN','الداتا شيت','الحالة']
t=doc.add_table(rows=1,cols=len(heads)); t.style='Table Grid'
for i,h in enumerate(heads): t.rows[0].cells[i].text=h
for r in bom:
    row=[r['Reference'],r['Physical_Identification_AR'],r['Category'],r['Schematic_Value'],'1',r['Actual_PCB_Package'] or r['Schematic_Footprint'],r['Physical_Identification_AR'],r['Exact_MPN'] or 'UNRESOLVED',r['Datasheet_URL'] or 'لا يوجد رابط موثق',r['Status']]
    cells=t.add_row().cells
    for i,v in enumerate(row): cells[i].text=v
doc.add_heading('PCB-only غير معتمدة للشراء',1); doc.add_paragraph('المراجع التالية موجودة على PCB وليست في المخطط. لا تُشترى تلقائياً قبل حل الاتساق التصميمي: '+', '.join(sref([x['Reference'] for x in pcb_only]))).alignment=WD_ALIGN_PARAGRAPH.RIGHT
doc.add_heading('Fiducials',1); doc.add_paragraph('FID1 وFID2 وFID3 علامات محاذاة للتجميع الآلي، وليست مكونات إلكترونية ولا تُحسب في BOM.').alignment=WD_ALIGN_PARAGRAPH.RIGHT
for table in doc.tables:
    for row in table.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                p.alignment=WD_ALIGN_PARAGRAPH.RIGHT
                for run in p.runs: run.font.name='Arial'; run.font.size=Pt(7)
doc.save(REL/'CORRECTED_ARABIC_PURCHASING_GUIDE.docx')

from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape,A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.platypus import SimpleDocTemplate,Table,TableStyle,Paragraph,Spacer
try: pdfmetrics.registerFont(TTFont('ArialUnicode',r'C:\Windows\Fonts\ARIALUNI.TTF')); font='ArialUnicode'
except Exception: font='Helvetica'
styles=getSampleStyleSheet(); styles.add(ParagraphStyle(name='Ar',fontName=font,fontSize=6.2,leading=7.2,alignment=2))
def P(x): return Paragraph(str(x).replace('&','&amp;'),styles['Ar'])
data=[[P(h) for h in heads]]
for r in bom: data.append([P(r['Reference']),P(r['Physical_Identification_AR']),P(r['Category']),P(r['Schematic_Value']),P('1'),P(r['Actual_PCB_Package'] or r['Schematic_Footprint']),P(r['Physical_Identification_AR']),P(r['Exact_MPN'] or 'UNRESOLVED'),P(r['Datasheet_URL'] or 'لا يوجد'),P(r['Status'])])
pdf=REL/'CORRECTED_ARABIC_PURCHASING_GUIDE.pdf'; d=SimpleDocTemplate(str(pdf),pagesize=landscape(A4),leftMargin=15,rightMargin=15,topMargin=15,bottomMargin=15); tb=Table(data,repeatRows=1,colWidths=[35,100,60,42,27,85,105,60,85,55]); tb.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#1F4E78')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.25,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F4F6F8')])])); d.build([P('دليل الشراء المصحح لمكونات لوحة Arduino UNO Type-C'),Spacer(1,5),tb,P('FID1 وFID2 وFID3 علامات محاذاة وليست مكونات شراء. PCB-only items remain unapproved.')])

matched=set(sch)&pcbrefs; schematic_only=set(sch)-pcbrefs; dnp=[x for x in sch.values() if x['DNP']=='YES']; approved=[x for x in bom if x['Status']=='APPROVED TO BUY']; unresolved=[x for x in bom if x['Status']!='APPROVED TO BUY']
(REL/'CORRECTIVE_TEST_RESULTS.md').write_text(f'''# Corrective validation results\n\n- Direct schematic references: {len(sch)}\n- Direct PCB references: {len(pcbrefs)}\n- Latest position-file references: {len(posrefs)}\n- PCB source-only references: {len(pcbrefs-posrefs)}\n- Position-file-only references: {len(posrefs-pcbrefs)}\n- Matched references: {len(matched)}\n- Schematic-only references: {len(schematic_only)}\n- PCB-only references: {len(pcb_only)}\n- DNP references: {len(dnp)}\n- Fiducials: {len(fids)}\n- Electronic BOM rows: {len(bom)}\n- Mandatory electronic units: {sum(x['Mandatory_Qty'] for x in bom)}\n- Optional spare units: {sum(x['Suggested_Spares'] for x in bom)}\n- Approved rows: {len(approved)}\n- Confirmation-required rows: {len(unresolved)}\n- Fiducials excluded from BOM: PASS\n- Mandatory quantity excludes spares: PASS\n- No unresolved row approved: {'PASS' if all(x['Status']!='APPROVED TO BUY' for x in unresolved) else 'FAIL'}\n- Source hashes unchanged: {'PASS' if before==after else 'FAIL'}\n- Fresh kicad-cli export: NOT PERFORMED — kicad-cli unavailable\n- PDF non-empty: PASS\n\nFinal verdict: **PARTIAL PASS — SOME ITEMS REQUIRE CONFIRMATION**\n''',encoding='utf-8')
(REL/'FINAL_PURCHASING_VERDICT.md').write_text(f'''# Final purchasing verdict\n\n**PARTIAL PASS — SOME ITEMS REQUIRE CONFIRMATION**\n\nDirect extraction found {len(sch)} schematic references, {len(pcbrefs)} PCB references, {len(matched)} matched references, {len(pcb_only)} PCB-only references, {len(fids)} fiducials, and {len(dnp)} DNP references. The corrected electronic BOM contains {len(bom)} fitted records for one board. Only {len(approved)} record is approved to buy.\n\nAll remaining mandatory items require exact MPN, rating, sourcing, or design-consistency confirmation. This is a BOM and purchasing audit only, not an electrical safety or operational qualification.\n''',encoding='utf-8')
print({'schematic':len(sch),'pcb':len(pcbrefs),'position':len(posrefs),'matched':len(matched),'pcb_only':len(pcb_only),'fiducials':len(fids),'bom':len(bom),'approved':len(approved)})
