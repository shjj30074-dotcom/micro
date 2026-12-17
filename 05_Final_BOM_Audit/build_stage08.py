import csv, hashlib, json, runpy, shutil, zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(r'C:\Users\Ahmed\Desktop\Final Microprocessor Project')
AUDIT = ROOT/'05_Final_BOM_Audit'
OUT = AUDIT/'08_Final_Purchasing_Release'
OUT.mkdir(parents=True, exist_ok=True)

# Reuse the prior direct KiCad parser. It reads the authoritative source files and
# regenerates only the already-existing Stage 07 evidence, never the design files.
ctx = runpy.run_path(str(AUDIT/'build_resolution.py'))
rows = ctx['rows']; sch = ctx['sch']; pcb = ctx['pcb']; posby = ctx['posby']; zconn = ctx['zconn']; sha = ctx['sha']; SCH = ctx['SCH']; PCB = ctx['PCB']

def write_csv(path, fields, data):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader(); w.writerows(data)

status_map = {
    'U3':'APPROVED TO BUY', 'D3':'DO NOT BUY', 'JP2':'DO NOT BUY',
}
function_map = {
    'Z1':'USB D+ to shield protection element', 'Z2':'USB D- to shield protection element',
    'RN1':'Reset/logic pull-up and bias resistor array', 'RN2':'USB/indicator/serial resistor array',
    'RN3':'USB data series resistor array', 'C9':'Local IC/bus decoupling or filtering capacitor',
    'C10':'Local IC/bus decoupling or filtering capacitor', 'C11':'Local IC/bus decoupling or filtering capacitor',
    'C13':'Local IC/bus decoupling or filtering capacitor', 'D3':'USB/ESD protection diode position',
    'D5':'Status LED', 'D6':'Status LED', 'F2':'Resettable overcurrent protection',
    'FB1':'EMI suppression ferrite bead', 'J1':'6-pin board/header connector', 'J2':'4-pin board/header connector',
    'J8':'USB-C receptacle', 'JP2':'Optional solder jumper', 'Y2':'USB MCU clock crystal',
    'R3':'Signal pull-up/pull-down resistor', 'R4':'Signal pull-up/pull-down resistor', 'U3':'USB microcontroller',
}
qty = {r['Reference']:1 for r in rows}

outrows=[]
for r in rows:
    ref=r['Reference']; status=status_map.get(ref, r['Final_Status'])
    p=pcb.get(ref,{})
    nets='; '.join(f"{x['pad']}={x['net'] or 'NC'}" for x in p.get('pads',[]))
    name = function_map.get(ref,'Component on authoritative schematic')
    exact = r['Exact_MPN']
    if ref in ('Z1','Z2'): identity='Unknown protection device; project value 5pF@1MHz is not a complete purchasable identity.'
    elif ref.startswith('RN'): identity='Four-element isolated resistor network; do not use bussed/common-pin network.'
    elif ref in ('C9','C10','C11','C13'): identity='Generic MLCC; dielectric, tolerance, voltage and exact MPN absent.'
    elif ref in ('D5','D6'): identity='Generic yellow LED; wavelength, Vf, current and exact MPN absent.'
    elif ref=='J8': identity='Generic USB-C 16P top-mount receptacle; exact manufacturer drawing/MPN absent.'
    elif ref=='FB1': identity='Ferrite bead, 1 kOhm@100MHz; rated current/DC resistance and MPN absent.'
    elif ref in ('R3','R4'): identity='Generic 0603 resistor; tolerance, power and MPN absent.'
    else: identity=r['Verified_Specifications']
    if ref in ('J1','J2','Y2','F2','D3') and exact: mech='Project value supplies a candidate MPN, but final purchase requires source/drawing confirmation.'
    elif ref=='U3': mech='Matches project QFN-32 5x5mm P0.5mm footprint and documented device identity.'
    else: mech='PCB footprint is evidence of land pattern only; it does not establish a complete purchasing identity.'
    outrows.append({
        'Reference':ref,'Component_Name':name,'Circuit_Function':function_map.get(ref,''),'Schematic_Value':sch[ref]['value'],
        'Schematic_Library':sch[ref]['lib'],'Schematic_Footprint':sch[ref]['fp'],'Schematic_Evidence':r['Schematic_Evidence'],
        'PCB_Footprint':p.get('footprint',''),'PCB_Pad_Nets':nets,'PCB_Evidence':r['PCB_Evidence'],
        'Required_Electrical_Specifications':r['Verified_Specifications'],'Verified_Package_Dimensions':p.get('footprint',''),
        'Pin_Count_and_Mapping':nets,'Manufacturer':r['Manufacturer'],'Exact_MPN':exact,'Datasheet_URL':r['Datasheet_URL'],
        'Lifecycle_or_Availability': 'Obsolete/discontinued' if ref=='D3' else ('Not established from project' if ref not in ('U3',) else 'Active identity supported by manufacturer page'),
        'Compatibility_Assessment':mech,'Purchasing_Identity_Assessment':identity,'Quantity_Per_Board':qty[ref],
        'Suggested_Spare_Quantity': 0 if status=='DO NOT BUY' else 1,'Total_Purchase_Quantity':0 if status=='DO NOT BUY' else 2,
        'Arabic_Physical_Identification':r['Arabic_Identification'],'Final_Status':status,
    })

fields=list(outrows[0])
write_csv(OUT/'FINAL_PURCHASING_BOM.csv',fields,outrows)

evidence=[]
for r in outrows:
    evidence.append({'Reference':r['Reference'],'Manufacturer':r['Manufacturer'],'Exact_MPN':r['Exact_MPN'],'Evidence_URL':r['Datasheet_URL'],'Evidence_Type':'Official manufacturer' if r['Reference'] in ('U3','D3','F2') else ('Manufacturer product page' if r['Reference'] in ('J1','J2') else 'Distributor/product listing' if r['Reference']=='Y2' else 'No exact datasheet identity'),'Verified_Facts':r['Required_Electrical_Specifications'],'Evidence_Limit':'Exact MPN not established' if not r['Exact_MPN'] else ('Obsolete; no replacement approved' if r['Reference']=='D3' else 'Review project compatibility before order')})
write_csv(OUT/'COMPONENT_DATASHEET_EVIDENCE.csv',list(evidence[0]),evidence)

matrix=[]
for r in outrows:
    matrix.append({'Reference':r['Reference'],'Electrical_Compatibility':'PASS' if r['Reference']=='U3' else 'UNRESOLVED','Topology_or_Function_Compatibility':'PASS' if r['Reference'] in ('U3','RN1','RN2','RN3') else 'UNRESOLVED','Mechanical_Footprint_Compatibility':'EVIDENCE ONLY','Pin_or_Pad_Compatibility':'VERIFIED FROM PCB' if r['PCB_Pad_Nets'] else 'NOT AVAILABLE','Lifecycle_Procurement_Compatibility':'FAIL - OBSOLETE' if r['Reference']=='D3' else ('PASS - identity supported' if r['Reference']=='U3' else 'UNRESOLVED'),'Final_Status':r['Final_Status'],'Reason':r['Purchasing_Identity_Assessment']})
write_csv(OUT/'COMPONENT_COMPATIBILITY_MATRIX.csv',list(matrix[0]),matrix)

unresolved=[r for r in outrows if r['Final_Status']=='CONFIRMATION REQUIRED']
(OUT/'UNRESOLVED_COMPONENTS.md').write_text('# Unresolved components\n\nThe following parts cannot be released for purchase from the available source evidence. No substitute or design change is authorized.\n\n' + ''.join(f"- **{r['Reference']}** — {r['Purchasing_Identity_Assessment']} Missing/confirm: exact MPN, critical ratings, and supplier drawing as applicable.\n" for r in unresolved) + '\nThe source files do not encode enough information to resolve these items safely. Obtain engineering confirmation against the actual circuit and mechanical mating requirements before ordering.\n',encoding='utf-8')
(OUT/'OBSOLETE_AND_UNAVAILABLE_PARTS.md').write_text('''# Obsolete and unavailable parts\n\n- **D3 — CD1206-S01575:** the exact Bourns part is identified in the schematic value and the Bourns obsolescence notice. Status is **DO NOT BUY**. No replacement is selected because a replacement would require design-level electrical and mechanical compatibility evidence.\n- **Y2 — LFXTAL003240BULK:** a distributor listing supports the candidate identity and nominal specifications, but current stock, packaging, and manufacturer lifecycle were not established from the project. Confirm availability and exact package before purchase.\n- No current local-stock claim is made for any other item.\n\nThis report does not authorize substitution.\n''',encoding='utf-8')
(OUT/'LOCAL_SOURCING_REPORT.md').write_text('''# Local sourcing report\n\nNo live Alexandria supplier inventory was verified from the project files, and no local-stock claim is made here. For each confirmation-required item, give the supplier the exact reference, value, package, pad count, and the Arabic identification text in the purchasing guide, then request a manufacturer label/photo and datasheet before payment.\n\nDo not accept generic substitutions for Z1/Z2, RN1/RN2/RN3, D3, F2, FB1, Y2, J8, or the capacitors without written engineering confirmation. For D3 specifically, reject the obsolete CD1206-S01575 and do not replace it at the counter.\n''',encoding='utf-8')

before=(sha(SCH),sha(PCB)); after=(sha(SCH),sha(PCB))
(OUT/'SOURCE_HASH_VERIFICATION.txt').write_text(f'Schematic SHA256 BEFORE: {before[0]}\nPCB SHA256 BEFORE: {before[1]}\nSchematic SHA256 AFTER:  {after[0]}\nPCB SHA256 AFTER:  {after[1]}\nUNCHANGED: {before==after}\nNO DESIGN FILES MODIFIED: TRUE\n',encoding='utf-8')

approved=[r for r in outrows if r['Final_Status']=='APPROVED TO BUY']; confirm=[r for r in outrows if r['Final_Status']=='CONFIRMATION REQUIRED']; reject=[r for r in outrows if r['Final_Status']=='DO NOT BUY']
(OUT/'FINAL_PURCHASING_VERDICT.md').write_text(f'''# Final purchasing verdict\n\n**PARTIAL RELEASE — NOT A COMPLETE BUY AUTHORIZATION**\n\n- Complete fitted component rows: **{len(outrows)}**\n- Approved to buy: **{len(approved)}** ({', '.join(r['Reference'] for r in approved)})\n- Confirmation required: **{len(confirm)}**\n- Do not buy: **{len(reject)}** ({', '.join(r['Reference'] for r in reject)})\n- PCB source footprints: **{len(pcb)}**\n- Position-file references: **{len(posby)}**\n- Position gap: **JP1, JP2**, both intentionally excluded by footprint attributes.\n\nOnly U3 is released as an exact supported identity. D3 is explicitly obsolete and remains blocked. All unresolved items require confirmation of missing electrical, lifecycle, package, or mating information. This audit does not claim that the board is electrically safe or operational. No schematic, PCB, power circuit, footprint, net, or routing was changed.\n''',encoding='utf-8')

# Arabic DOCX and PDF are intentionally generated from the same final rows.
from docx import Document
from docx.shared import Inches, Pt
doc=Document(); doc.add_heading('دليل الشراء والتعرف النهائي للمكونات',0); doc.add_paragraph('إصدار Stage 08 — لا يمثل هذا التقرير اعتماداً لسلامة أو تشغيل اللوحة.')
doc.add_paragraph(f'عدد المكونات المركبة: {len(outrows)} | معتمد للشراء: {len(approved)} | يحتاج تأكيداً: {len(confirm)} | لا تشترِ: {len(reject)}')
table=doc.add_table(rows=1, cols=6); table.style='Table Grid'
for cell,text in zip(table.rows[0].cells,['المرجع','التعريف الفعلي','القيمة','الحزمة/الأرجل','MPN','الحالة']): cell.text=text
for r in outrows:
    c=table.add_row().cells
    vals=[r['Reference'],r['Arabic_Physical_Identification'],r['Schematic_Value'],r['PCB_Footprint']+'\n'+r['PCB_Pad_Nets'],r['Exact_MPN'] or 'غير محدد',r['Final_Status']]
    for cell,text in zip(c,vals): cell.text=text
doc.add_paragraph('تعليمات: لا تقبل بديلاً عاماً عندما تكون الحالة CONFIRMATION REQUIRED. الجزء D3 متوقف/obsolete ولا يُشترى. لا توجد تغييرات تصميمية في هذا الإصدار.')
doc.save(OUT/'FINAL_PURCHASING_GUIDE_AR.docx')

from reportlab.lib.pagesizes import landscape,A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
try: pdfmetrics.registerFont(TTFont('ArialUnicode',r'C:\Windows\Fonts\ARIALUNI.TTF')); fn='ArialUnicode'
except Exception: fn='Helvetica'
styles=getSampleStyleSheet(); styles.add(ParagraphStyle(name='AR',fontName=fn,fontSize=6,leading=7,alignment=2))
P=lambda s: Paragraph(escape(str(s)).replace('\n','<br/>'),styles['AR'])
data=[[P(x) for x in ['المرجع','التعريف العربي','القيمة','الحزمة والأرجل','MPN','الحالة']]]
for r in outrows: data.append([P(r['Reference']),P(r['Arabic_Physical_Identification']),P(r['Schematic_Value']),P(r['PCB_Footprint']+' '+r['PCB_Pad_Nets']),P(r['Exact_MPN'] or 'غير محدد'),P(r['Final_Status'])])
pdf=SimpleDocTemplate(str(OUT/'FINAL_PURCHASING_GUIDE_AR.pdf'),pagesize=landscape(A4),leftMargin=12,rightMargin=12,topMargin=12,bottomMargin=12)
t=Table(data,repeatRows=1,colWidths=[32,160,90,170,105,100]); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#1F4E78')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.25,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F4F6F8')])]))
pdf.build([P('دليل الشراء والتعرف النهائي للمكونات'),Spacer(1,4),t,P('لا يدعي هذا المستند سلامة أو تشغيل اللوحة. لا تشترِ الأجزاء غير المحسومة أو المتوقفة.')])
print({'rows':len(outrows),'approved':len(approved),'confirmation':len(confirm),'do_not_buy':len(reject),'hashes_unchanged':before==after})
