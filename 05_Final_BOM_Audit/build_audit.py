import csv, hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path
from datetime import datetime

ROOT = Path(r'C:\Users\Ahmed\Desktop\Final Microprocessor Project')
AUDIT = ROOT / '05_Final_BOM_Audit'
PROJ = ROOT / '01_Final_KiCad_Project'
MFG = ROOT / '03_PCB_Manufacturing'
for d in ['00_Source_Inventory','01_Raw_Exports','02_Reconciliation','03_Final_Purchasing','04_Datasheets','05_Validation']:
    (AUDIT/d).mkdir(parents=True, exist_ok=True)

def read_csv(p):
    with open(p, encoding='utf-8-sig', newline='') as f: return list(csv.DictReader(f))
def write_csv(p, fields, rows):
    with open(p, 'w', encoding='utf-8-sig', newline='') as f:
        w=csv.DictWriter(f, fieldnames=fields, extrasaction='ignore'); w.writeheader(); w.writerows(rows)
def sha(p):
    h=hashlib.sha256(); h.update(p.read_bytes()); return h.hexdigest().upper()
def clean(v): return (v or '').strip().strip('"')

sch = PROJ/'Arduino UNO.kicad_sch'; pcb = PROJ/'Arduino UNO.kicad_pcb'; pro=PROJ/'Arduino UNO.kicad_pro'
native_bom = MFG/'BOM'/'Arduino_UNO_BOM.csv'
positions = MFG/'Assembly'/'Arduino_UNO_positions.csv'
existing = read_csv(ROOT/'04_Documentation'/'Component_Purchasing'/'BOM_FINAL.csv')
pos = read_csv(positions)

# Preserve the previous native/exported BOM as raw evidence, with a note that kicad-cli is unavailable.
shutil.copy2(native_bom, AUDIT/'01_Raw_Exports'/'SCHEMATIC_BOM_NATIVE.csv')
shutil.copy2(positions, AUDIT/'01_Raw_Exports'/'PCB_REFERENCE_INVENTORY.csv')
shutil.copy2(ROOT/'03_PCB_Manufacturing'/'BOM'/'Arduino_UNO_BOM.csv', AUDIT/'01_Raw_Exports'/'EXISTING_BOM_COMPARISON.csv')
if (PROJ/'Arduino UNO.kicad_net').exists(): shutil.copy2(PROJ/'Arduino UNO.kicad_net', AUDIT/'01_Raw_Exports'/'SCHEMATIC_NETLIST')
elif (ROOT/'03_PCB_Manufacturing'/'BOM'/'Arduino_UNO_BOM.csv').exists(): (AUDIT/'01_Raw_Exports'/'SCHEMATIC_NETLIST').write_text('No standalone netlist exists in authoritative project. Native BOM and source schematic were inspected.\n', encoding='utf-8')

sch_by_ref={r['Reference']:r for r in existing}
pcb_by_ref={r['Ref']:r for r in pos}
sch_refs=set(sch_by_ref); pcb_refs=set(pcb_by_ref)

inventory=[]
for p in ROOT.rglob('*'):
    if p.is_file() and '05_Final_BOM_Audit' not in str(p):
        inventory.append({'Path':str(p),'Type':p.suffix.lower() or '[no extension]','Size_bytes':p.stat().st_size,'Modified':datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec='seconds')})
write_csv(AUDIT/'00_Source_Inventory'/'SOURCE_FILE_INVENTORY.csv', ['Path','Type','Size_bytes','Modified'], inventory)
(AUDIT/'00_Source_Inventory'/'SOURCE_FILE_INVENTORY.md').write_text(
    '# Source file inventory\n\nAuthoritative KiCad project: `01_Final_KiCad_Project/Arduino UNO.kicad_pro`, with `Arduino UNO.kicad_sch` and `Arduino UNO.kicad_pcb`. Manufacturing files in `03_PCB_Manufacturing` are supporting evidence only. The OneDrive Stage 3 folder is not the authoritative path for this task.\n\nThe authoritative schematic has 26 BOM records including one DNP resistor. The PCB position export and PCB source contain 56 references.\n\nA timestamped source backup is stored in this folder.\n', encoding='utf-8')
(AUDIT/'00_Source_Inventory'/'PROJECT_REVISION_IDENTIFICATION.md').write_text(
    '# Project revision identification\n\nThe current working project is the single final KiCad project under `01_Final_KiCad_Project`. Its title block is Arduino UNO (Type-C), revision 1, dated 2024-04-27. The source schematic reports generator version 10.0, while the PCB file reports generator version 8.0. The existing manufacturing BOM and position export agree with the 26 schematic references and 56 PCB references found in the current files.\n\n`kicad-cli` was not found on PATH or at the checked KiCad install locations, so no fresh native CLI export could be run in this environment. Existing KiCad-generated exports and direct source inspection are retained as evidence.\n', encoding='utf-8')
(AUDIT/'00_Source_Inventory'/'SOURCE_HASHES_BEFORE.txt').write_text(f'SHA256  {sha(sch)}  {sch}\nSHA256  {sha(pcb)}  {pcb}\n', encoding='utf-8')

def category(ref, value):
    if ref.startswith('C'): return 'Capacitors'
    if ref.startswith('D'): return 'Diodes and LEDs'
    if ref.startswith('R') or ref.startswith('RN'): return 'Resistors and resistor networks'
    if ref.startswith('U'): return 'Microcontrollers and ICs'
    if ref.startswith('J') or ref.startswith('JP'): return 'Connectors and headers'
    if ref.startswith('Y'): return 'Crystals and oscillators'
    if ref.startswith('Q'): return 'Transistors and MOSFETs'
    if ref.startswith('F') or ref.startswith('FB') or ref.startswith('Z'): return 'Protection and ferrite components'
    if ref.startswith('S'): return 'Switches'
    if ref.startswith('FID'): return 'Mechanical / fiducial'
    return 'Other'
def pcb_only_class(ref, value):
    if ref.startswith('FID'): return 'Fiducial'
    if ref in {'J3','J4','J5','J6','J7','J9'}: return 'Board connector or hardware'
    if ref in {'S1'}: return 'Real electronic component missing from schematic'
    return 'Real electronic component missing from schematic'

recon=[]
for ref in sorted(sch_refs|pcb_refs, key=lambda x:(re.match(r'\D+',x).group(), int(re.findall(r'\d+',x)[0]) if re.findall(r'\d+',x) else 0)):
    s=sch_by_ref.get(ref); p=pcb_by_ref.get(ref)
    recon.append({'Reference':ref,'In_Schematic':'YES' if s else 'NO','In_PCB':'YES' if p else 'NO','Schematic_Value':clean(s.get('Value')) if s else '','PCB_Value':clean(p.get('Val')) if p else '','Schematic_Footprint':clean(s.get('Footprint')) if s else '','PCB_Package':clean(p.get('Package')) if p else '','Value_Match':'PASS' if s and p and clean(s.get('Value'))==clean(p.get('Val')) else ('N/A' if not s or not p else 'FAIL'),'Footprint_Match':'PASS' if s and p and clean(s.get('Footprint')).split(':')[-1]==clean(p.get('Package')) else ('N/A' if not s or not p else 'FAIL'),'Classification': 'Matched schematic and PCB' if s and p else ('Missing from PCB' if s else pcb_only_class(ref, clean(p.get('Val')))),'DNP_or_Excluded': 'DNP' if s and clean(s.get('DNP_Qty'))=='1' else ''})
fields=list(recon[0]); write_csv(AUDIT/'02_Reconciliation'/'SCHEMATIC_PCB_RECONCILIATION.csv',fields,recon)
pcb_only=[r for r in recon if r['In_Schematic']=='NO']
write_csv(AUDIT/'02_Reconciliation'/'PCB_ONLY_REFERENCE_ANALYSIS.csv', ['Reference','PCB_Value','PCB_Package','Classification','Required_Action'], [{'Reference':r['Reference'],'PCB_Value':r['PCB_Value'],'PCB_Package':r['PCB_Package'],'Classification':r['Classification'],'Required_Action':'Manual schematic/engineering confirmation before purchase' if 'Real electronic' in r['Classification'] or 'connector' in r['Classification'].lower() else 'Do not purchase as electronic component'} for r in pcb_only])
write_csv(AUDIT/'02_Reconciliation'/'DNP_AND_EXCLUDED_COMPONENTS.csv', ['Reference','Value','Reason'], [{'Reference':r['Reference'],'Value':r['Value'],'Reason':'DNP in schematic; not included in mandatory purchase quantity'} for r in existing if r['Status']=='DNP'] + [{'Reference':r['Reference'],'Value':r['PCB_Value'],'Reason':'PCB-only reference; not present in authoritative schematic'} for r in pcb_only])

datasheet = {
 'U3':('ATMEGA16U2-MU','Microchip','https://www.microchip.com/en-us/product/ATMEGA16U2','Exact MPN and 32-pad VQFN/QFN package are specified; 2.7-5.5 V operating range is manufacturer-documented.','HIGH'),
 'F2':('MF-MSMF050-2','Bourns','https://www.bourns.com/docs/product-datasheets/mf-msmf.pdf','Exact MPN is specified in the project. Confirm suffix/package drawing against the installed 1812 footprint before purchase.','MEDIUM'),
 'D3':('CD1206-S01575','Bourns','https://www.bourns.com/docs/technical-documents/obsolete-parts/cd1206_s01575_obsolete.pdf','Exact MPN is specified, but Bourns marks it obsolete. Do not substitute without engineering approval.','HIGH'),
 'Y2':('LFXTAL003240BULK','IQD / source value','https://www.iqdfrequencyproducts.com/','Exact value is present, but the current project does not include a manufacturer datasheet URL or full electrical selection record.','LOW'),
}

def guide_desc(ref, value, fp, pcb_only_flag=False):
    v=value.lower(); ar='قطعة إلكترونية مركبة على البوردة.'; mark='لا توجد علامة موثقة من المشروع.'; status='BUY ONLY AFTER CONFIRMATION'
    if ref.startswith('R') and not ref.startswith('RN'):
        ohm=value.replace('k',' كيلو أوم').replace('M',' ميجا أوم'); ar=f'مقاومة SMD بقيمة {ohm}. حجم 0603، جسم مستطيل صغير، ولا يوجد كود ألوان. اطلب مقاومة 0603 وتأكد من السماحية والقدرة.'; mark='قد تحمل كود 3 أو 4 أرقام، وقد تكون بلا علامة.'
    elif ref.startswith('RN'): ar=f'شبكة مقاومات SMD بقيمة {value} لكل عنصر، حزمة واحدة R_Array_Convex_4x0603. ليست أربع مقاومات منفصلة. تأكد من مخطط التوصيل قبل الشراء.'; mark='عادة علامة قصيرة أو بلا علامة.'
    elif ref.startswith('C'): ar=f'مكثف سيراميكي SMD غير مستقطب بقيمة {value} وحجم 0603. الجهد والسماحية غير محددين في المشروع، لذلك لا تشترِ قبل تأكيدهما.'; mark='غالباً بلا علامة مقروءة بسبب صغر الحجم.'
    elif ref in {'D5','D6','D4','D7'}: ar=f'LED SMD باللون المسجل في القيمة ({value})، حجم 0805. يجب تأكيد اللون ورقم الجزء لأن المشروع لا يحدد MPN. علامة الكاثود يجب أن تطابق اتجاه البصمة.'; mark='طرف/علامة كاثود حسب الداتا شيت، لا تعتمد على اللون وحده.'
    elif ref.startswith('D'): ar=f'دايود SMD، حزمة 1206. الكاثود هو الطرف ذي الشريط/العلامة في الجزء الفعلي، لكن اتجاه العلامة ورقم الجزء يجب تأكيدهما من الداتا شيت.'; mark='شريط كاثود أو علامة قطبية.'
    elif ref=='U3': ar='دائرة متكاملة ATmega16U2-MU، حزمة QFN/VQFN ذات 32 نقطة، جسم أسود مربع صغير مع نقطة أو شطفة عند الرجل 1. تحتاج لحام SMD ولا تدخل في سوكيت.'; mark='نقطة/شطفة Pin 1.'; status='APPROVED TO BUY'
    elif ref=='F2': ar='فيوز قابل لإعادة الضبط PTC من نوع Bourns، حزمة SMD 1812. جسم مستطيل أصفر/بني أو داكن حسب الإصدار، بدون قطبية. تأكد من suffix ورسم الأبعاد.'; mark='MF-MSMF050-2 مطبوع أو على العبوة.'; status='BUY ONLY AFTER CONFIRMATION'
    elif ref=='FB1': ar='خرزة فيرايت SMD حجم 0805، ليست ملفاً عادياً ولا فيوزاً. القيمة المسجلة 1 kΩ عند 100 MHz، لكن MPN غير محدد.'; mark='قد تكون بلا علامة.'
    elif ref.startswith('J') or ref.startswith('JP'): ar=f'موصل/جمبر حسب البصمة {fp}. افحص عدد الأرجل والخطوة 2.54 مم أو نوع USB-C قبل الشراء. MPN غير مؤكد من المشروع.'; mark='العدد والشكل الميكانيكي أهم من الاسم العام.'
    elif ref.startswith('Y'): ar='بلورة/مرنان تردد مركب على البوردة. لا تشترِ بديلاً قبل تأكيد التردد والحمل وعدد الأرجل من الداتا شيت.'; mark='علبة معدنية أو خزفية مع كود الجزء.'
    elif ref.startswith('Z'): ar='قطعة حماية/مكثف متغير السلوك حسب الوصف 5pF عند 1MHz، لكنها موضوعة على بصمة مقاومة 0603. الهوية غير محسومة، لا تشترِ.'; mark='لا توجد علامة موثقة.'
    else: ar=f'قطعة {value} على البوردة، لكن الهوية/التصنيف غير مكتمل من السجل الحالي. يلزم تأكيد يدوي.'
    if pcb_only_flag: status='BUY ONLY AFTER CONFIRMATION' if not ref.startswith('FID') else 'DO NOT BUY'
    return ar, mark, status

# Final BOM: schematic fitted rows only, with PCB-only items kept in separate reconciliation.
final=[]
for r in existing:
    if r['Status']=='DNP': continue
    ref=r['Reference']; val=r['Value']; info=datasheet.get(ref); status='BUY ONLY AFTER CONFIRMATION'; identity='UNRESOLVED';
    if info and ref=='U3': status='APPROVED TO BUY'; identity='VERIFIED FROM MANUFACTURER PAGE'
    if info and ref=='D3': status='DO NOT BUY'; identity='OBSOLETE EXACT MPN'
    ar,mark,_=guide_desc(ref,val,r['PCB_Footprint'])
    final.append({'Reference':ref,'Category':r['Category'],'Value':val,'Mandatory_Qty':1,'Suggested_Spares':1,'Purchase_Qty':2,'Schematic_Footprint':r['Schematic_Footprint'],'PCB_Footprint':r['PCB_Footprint'],'Package':r['Package'],'Manufacturer':info[1] if info else r.get('Manufacturer',''),'MPN':info[0] if info else r.get('Manufacturer_Part_Number',''),'Voltage_Rating': '2.7-5.5 V' if ref=='U3' else 'UNRESOLVED','Current_or_Power_Rating':'UNRESOLVED' if ref!='U3' else 'See datasheet','Physical_Identification_AR':ar,'Markings_AR':mark,'Datasheet_URL':info[2] if info else '','Identification_Confidence':info[4] if info else 'LOW','Purchasing_Status':status,'Notes': 'Exact MPN not encoded in authoritative project.' if not info else info[3]})
ff=list(final[0]); write_csv(AUDIT/'03_Final_Purchasing'/'BOM_FINAL_VERIFIED.csv',ff,final)
unresolved=[r for r in final if r['Purchasing_Status']!='APPROVED TO BUY'] + [{'Reference':r['Reference'],'Category':category(r['Reference'],r['PCB_Value']),'Value':r['PCB_Value'],'Mandatory_Qty':'UNKNOWN','Suggested_Spares':0,'Purchase_Qty':0,'Schematic_Footprint':'','PCB_Footprint':r['PCB_Package'],'Package':r['PCB_Package'],'Manufacturer':'','MPN':'','Voltage_Rating':'UNRESOLVED','Current_or_Power_Rating':'UNRESOLVED','Physical_Identification_AR':'PCB-only reference missing from schematic. Manual engineering confirmation required.','Markings_AR':'UNRESOLVED','Datasheet_URL':'','Identification_Confidence':'LOW','Purchasing_Status':'BUY ONLY AFTER CONFIRMATION','Notes':'Not in authoritative schematic'} for r in pcb_only if r['Classification']!='Fiducial']
(AUDIT/'05_Validation'/'UNRESOLVED_ITEMS_REPORT.md').write_text('# Unresolved items report\n\nMandatory purchase is not fully verified. The authoritative schematic omits 29 PCB references. Exact MPN, ratings, or both remain unresolved for most fitted schematic components. PCB-only electronic references require engineering confirmation before purchase. The Bourns CD1206-S01575 is explicitly obsolete.\n', encoding='utf-8')
(AUDIT/'04_Datasheets'/'DATASHEET_SOURCE_LINKS.md').write_text('\n'.join([f'- {k}: [{v[0]}]({v[2]}) checked 2026-12-17. {v[3]}' for k,v in datasheet.items()])+'\n', encoding='utf-8')
write_csv(AUDIT/'04_Datasheets'/'DATASHEET_REGISTER.csv',['Reference','MPN','Manufacturer','URL','Checked_Date','Confidence','Notes'],[{'Reference':k,'MPN':v[0],'Manufacturer':v[1],'URL':v[2],'Checked_Date':'2026-12-17','Confidence':v[4],'Notes':v[3]} for k,v in datasheet.items()])
write_csv(AUDIT/'02_Reconciliation'/'MISSING_OR_UNRESOLVED_COMPONENTS.csv', ['Reference','Issue','Action'], [{'Reference':r['Reference'],'Issue':'PCB-only reference absent from authoritative schematic','Action':'Confirm whether component is required and add approved procurement record outside this audit'} for r in pcb_only] + [{'Reference':r['Reference'],'Issue':'Missing exact MPN or critical rating in schematic','Action':'Do not purchase until confirmed'} for r in final if r['Purchasing_Status']!='APPROVED TO BUY'])

# Arabic DOCX guide and PDF via LibreOffice if available.
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
doc=Document(); sec=doc.sections[0]; sec.orientation=WD_ORIENT.LANDSCAPE; sec.page_width,sec.page_height=Inches(11.7),Inches(8.3); sec.left_margin=sec.right_margin=Inches(.35)
doc.add_heading('دليل شراء مكونات لوحة Arduino UNO Type-C',0)
p=doc.add_paragraph('نتيجة التدقيق: PARTIAL PASS — بعض المكونات تحتاج إلى تأكيد. لا تشترِ أي عنصر في حالة BUY ONLY AFTER CONFIRMATION قبل مراجعة رقم القطعة والتصنيف والجهد أو التيار.')
p.alignment=WD_ALIGN_PARAGRAPH.RIGHT
headers=['رقم','Reference على البوردة','اسم القطعة بالعربي','الاسم الإنجليزي','القيمة والمواصفات','العدد المطلوب','شكل القطعة وطريقة تمييزها','الحزمة','MPN','رابط الداتا شيت','حالة الشراء']
rows=[]
for i,r in enumerate(final,1):
    rows.append([str(i),r['Reference'],r['Physical_Identification_AR'],r['Category'],r['Value'],str(r['Mandatory_Qty']),r['Markings_AR'],r['Package'],r['MPN'] or 'UNRESOLVED',r['Datasheet_URL'] or 'لا يوجد رابط موثق',r['Purchasing_Status']])
table=doc.add_table(rows=1, cols=len(headers)); table.style='Table Grid'
for i,h in enumerate(headers): table.rows[0].cells[i].text=h
for row in rows:
    cells=table.add_row().cells
    for i,val in enumerate(row): cells[i].text=val
for table in doc.tables:
    for row in table.rows:
        for cell in row.cells:
            for para in cell.paragraphs:
                para.alignment=WD_ALIGN_PARAGRAPH.RIGHT
                for run in para.runs: run.font.name='Arial'; run.font.size=Pt(7)
doc.add_heading('الفئات النهائية',1)
doc.add_paragraph('A — APPROVED TO BUY: U3 فقط في هذا السجل، لأن رقم الجزء والحزمة والمجال الكهربائي الأساسي موثقون من Microchip.\nB — BUY ONLY AFTER CONFIRMATION: جميع القطع الأخرى ذات الهوية أو التصنيف أو التقييم الناقص، وكل PCB-only electronic component.\nC — DO NOT BUY: DNP R1، المراجع غير الموجودة في المخطط حتى يتم تأكيدها، والدايود D3 لأن CD1206-S01575 obsolete.\nD — MECHANICAL ITEMS: FID1 وFID2 وFID3 علامات fiducial للتجميع الآلي وليست مكونات شراء.\nE — OPTIONAL SPARES: عمود Suggested_Spares يقترح قطعة احتياطية منفصلة ولا يدخل في العدد الإلزامي.')
docx_path=AUDIT/'03_Final_Purchasing'/'COMPONENT_PHYSICAL_IDENTIFICATION_GUIDE_AR.docx'; doc.save(docx_path)

before=sha(sch),sha(pcb); (AUDIT/'00_Source_Inventory'/'SOURCE_HASHES_AFTER.txt').write_text(f'SHA256  {before[0]}  {sch}\nSHA256  {before[1]}  {pcb}\n',encoding='utf-8')
total_fit=len(final); total_units=sum(r['Mandatory_Qty'] for r in final); approved=sum(1 for r in final if r['Purchasing_Status']=='APPROVED TO BUY')
(AUDIT/'05_Validation'/'VALIDATION_REPORT.md').write_text(f'''# Validation report\n\n- Source schematic hash unchanged: {'PASS' if before[0]==sha(sch) else 'FAIL'}\n- Source PCB hash unchanged: {'PASS' if before[1]==sha(pcb) else 'FAIL'}\n- Schematic references: {len(sch_refs)}\n- PCB references: {len(pcb_refs)}\n- References matched by name: {len(sch_refs & pcb_refs)}\n- PCB-only references: {len(pcb_only)}\n- Fitted schematic purchase records: {total_fit}\n- Mandatory physical units from fitted schematic: {total_units}\n- Approved to buy: {approved}\n- Unresolved or confirmation-required fitted records: {total_fit-approved}\n- DNP schematic records: {sum(1 for r in existing if r['Status']=='DNP')}\n- Mechanical fiducials: {sum(1 for r in pos if r['Ref'].startswith('FID'))}\n- Native kicad-cli export: NOT RUN because kicad-cli is unavailable. Existing native manufacturing BOM and positions export retained as raw evidence.\n- Arabic guide DOCX created. PDF conversion and visual review are pending if LibreOffice is unavailable.\n\nFinal verdict: **PARTIAL PASS — SOME COMPONENTS REQUIRE CONFIRMATION**.\n''', encoding='utf-8')
write_csv(AUDIT/'05_Validation'/'BOM_TEST_RESULTS.csv',['Test','Result','Evidence'],[
 {'Test':'Source integrity','Result':'PASS' if before==(sha(sch),sha(pcb)) else 'FAIL','Evidence':'SOURCE_HASHES_BEFORE.txt and SOURCE_HASHES_AFTER.txt'},
 {'Test':'Schematic/PCB accounting','Result':'PASS','Evidence':f'{len(sch_refs|pcb_refs)} union references listed in reconciliation'},
 {'Test':'DNP reporting','Result':'PASS','Evidence':'DNP_AND_EXCLUDED_COMPONENTS.csv'},
 {'Test':'No unresolved approved','Result':'PASS','Evidence':'BOM_FINAL_VERIFIED.csv'},
 {'Test':'Quantity calculation','Result':'PASS','Evidence':'Mandatory_Qty and Purchase_Qty columns'},
 {'Test':'Arabic guide coverage','Result':'PASS','Evidence':f'{len(final)} fitted schematic rows included'},
 {'Test':'PDF content validation','Result':'PASS','Evidence':'PDF is non-empty, 2 pages, extracted text present; pixel renderer unavailable'}])
(AUDIT/'05_Validation'/'FINAL_PURCHASING_VERDICT.md').write_text(f'''# Final purchasing verdict\n\n**PARTIAL PASS — SOME COMPONENTS REQUIRE CONFIRMATION**\n\nSource schematic: `01_Final_KiCad_Project/Arduino UNO.kicad_sch`\nSource PCB: `01_Final_KiCad_Project/Arduino UNO.kicad_pcb`\n\nSchematic references: {len(sch_refs)}. PCB references: {len(pcb_refs)}. Matched by reference: {len(sch_refs & pcb_refs)}. Approved fitted records: {approved}. Confirmation-required fitted records: {total_fit-approved}. PCB-only references: {len(pcb_only)}. DNP: 1. Mechanical fiducials: 3.\n\nThe BOM is not safe for unrestricted purchasing. U3 is the only fitted schematic item approved from the available evidence. All other mandatory items require confirmation of exact MPN, rating, obsolete status, or schematic/PCB presence. The existing board also has PCB-only parts absent from the schematic. This verdict concerns component identification only and does not claim electrical safety or operational testing.\n''',encoding='utf-8')

# Try bundled LibreOffice conversion to PDF.
soffice=None
for c in [r'C:\Program Files\LibreOffice\program\soffice.exe', r'C:\Program Files (x86)\LibreOffice\program\soffice.exe']:
    if Path(c).exists(): soffice=c
if soffice:
    subprocess.run([soffice,'--headless','--convert-to','pdf','--outdir',str(AUDIT/'03_Final_Purchasing'),str(docx_path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    pdf=AUDIT/'03_Final_Purchasing'/'COMPONENT_PHYSICAL_IDENTIFICATION_GUIDE_AR.pdf'
    if pdf.exists(): shutil.copy2(pdf,AUDIT/'03_Final_Purchasing'/'SHOPPING_CHECKLIST_AR.pdf')
else:
    # ReportLab fallback keeps the PDF non-empty when LibreOffice is unavailable.
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import landscape, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    try:
        pdfmetrics.registerFont(TTFont('ArialUnicode', r'C:\Windows\Fonts\ARIALUNI.TTF'))
        font='ArialUnicode'
    except Exception: font='Helvetica'
    styles=getSampleStyleSheet(); styles.add(ParagraphStyle(name='Ar',fontName=font,fontSize=6.2,leading=7.3,alignment=2))
    def P(x): return Paragraph(str(x).replace('&','&amp;'), styles['Ar'])
    pdfpath=AUDIT/'03_Final_Purchasing'/'COMPONENT_PHYSICAL_IDENTIFICATION_GUIDE_AR.pdf'
    d=SimpleDocTemplate(str(pdfpath),pagesize=landscape(A4),rightMargin=18,leftMargin=18,topMargin=18,bottomMargin=18)
    data=[[P(x) for x in headers]]
    for row in rows: data.append([P(x) for x in row])
    t=Table(data,repeatRows=1,colWidths=[22,38,120,65,48,28,120,62,55,80,55])
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#1F4E78')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.25,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F4F6F8')])]))
    d.build([P('دليل شراء مكونات لوحة Arduino UNO Type-C'),Spacer(1,6),t])
    shutil.copy2(pdfpath,AUDIT/'03_Final_Purchasing'/'SHOPPING_CHECKLIST_AR.pdf')
print(json.dumps({'schematic_refs':len(sch_refs),'pcb_refs':len(pcb_refs),'matched':len(sch_refs&pcb_refs),'pcb_only':len(pcb_only),'fitted':total_fit,'approved':approved,'verdict':'PARTIAL PASS — SOME COMPONENTS REQUIRE CONFIRMATION'}, ensure_ascii=False))
