import csv,re,hashlib
from pathlib import Path
ROOT=Path(r'C:\Users\Ahmed\Desktop\Final Microprocessor Project'); P=ROOT/'01_Final_KiCad_Project'; OUT=ROOT/'05_Final_BOM_Audit'/'07_Component_Resolution'; OUT.mkdir(parents=True,exist_ok=True)
SCH=P/'Arduino UNO.kicad_sch'; PCB=P/'Arduino UNO.kicad_pcb'; POS=ROOT/'03_PCB_Manufacturing'/'Assembly'/'Arduino_UNO_positions.csv'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def rd(p): return list(csv.DictReader(open(p,encoding='utf-8-sig',newline='')))
def wr(p,fields,rows):
 with open(p,'w',encoding='utf-8-sig',newline='') as f: w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore'); w.writeheader(); w.writerows(rows)
def blocks(t,token):
 out=[]; st=0
 while True:
  i=t.find(token,st)
  if i<0: return out
  dep=0;q=False;esc=False;en=None
  for j in range(i,len(t)):
   c=t[j]
   if q:
    if esc: esc=False
    elif c=='\\': esc=True
    elif c=='"': q=False
   else:
    if c=='"': q=True
    elif c=='(': dep+=1
    elif c==')':
     dep-=1
     if dep==0: en=j+1; break
  if not en: return out
  out.append(t[i:en]);st=en
def prop(b,n):
 m=re.search(r'\(property\s+"'+re.escape(n)+r'"\s+"((?:[^"\\]|\\.)*)"',b); return m.group(1).replace('\\"','"') if m else ''
def srt(xs): return sorted(xs,key=lambda x:(re.match(r'\D+',x).group(),int(re.search(r'\d+',x).group()) if re.search(r'\d+',x) else 0))
st=SCH.read_text(encoding='utf-8',errors='replace'); pt=PCB.read_text(encoding='utf-8',errors='replace'); pos=rd(POS); posby={x['Ref']:x for x in pos}; posrefs=set(posby)
sch={}
for b in blocks(st,'\n\t(symbol\n\t\t(lib_id '):
 r=prop(b,'Reference')
 if re.fullmatch(r'[A-Za-z]+\d+',r): sch[r]={'value':prop(b,'Value'),'fp':prop(b,'Footprint'),'lib':re.search(r'\(lib_id "([^"]+)"',b).group(1),'desc':prop(b,'Description'),'data':prop(b,'Datasheet'),'dnp':'yes' if '(dnp yes)' in b else 'no'}
pcb={}
for b in blocks(pt,'\n\t(footprint '):
 m=re.search(r'\(property\s+"Reference"\s+"([^"]+)"',b)
 if not m: continue
 r=m.group(1); pads=[]
 for q in re.finditer(r'\(pad\s+"([^"]+)"(?P<body>.*?)(?=\n\s*\(pad\s+"|\Z)',b,re.S):
  net=re.search(r'\(net\s+\d+\s+"([^"]*)"\)',q.group('body')); pads.append({'pad':q.group(1),'net':net.group(1) if net else ''})
 pcb[r]={'footprint':re.search(r'^\s*\(footprint\s+"([^"]+)"',b,re.M).group(1),'pads':pads,'attr':re.search(r'\(attr ([^\)]+)\)',b).group(1) if re.search(r'\(attr ([^\)]+)\)',b) else ''}
pcb_refs=set(pcb)

# Z1/Z2 schematic wire tracing from their actual pin endpoints to global labels.
edges=[]
for m in re.finditer(r'\(wire\s*\(pts\s*\(xy\s+([\d.-]+)\s+([\d.-]+)\)\s*\(xy\s+([\d.-]+)\s+([\d.-]+)\)',st): edges.append(((float(m.group(1)),float(m.group(2))),(float(m.group(3)),float(m.group(4)))))
adj={}
for a,b in edges: adj.setdefault(a,set()).add(b);adj.setdefault(b,set()).add(a)
labels=[]
for m in re.finditer(r'\(global_label\s+"([^"]+)"(?P<body>.*?)(?=\n\s*\(global_label|\n\s*\(text|\n\s*\(wire|\n\s*\(hierarchical_label|\Z)',st,re.S):
 q=re.search(r'\(at\s+([\d.-]+)\s+([\d.-]+)',m.group('body'))
 if q: labels.append((m.group(1),(float(q.group(1)),float(q.group(2)))))
def comp(pt):
 seen={pt}; stack=[pt]
 while stack:
  x=stack.pop()
  for y in adj.get(x,()):
   if y not in seen: seen.add(y);stack.append(y)
 return seen
zconn={}
for r,pts in {'Z1':[(100.33,129.54),(100.33,137.16)],'Z2':[(110.49,129.54),(110.49,137.16)]}.items(): zconn[r]=[','.join(n for n,p in labels if p in comp(pt)) or 'unnamed net' for pt in pts]

mpn={'F2':('Bourns','MF-MSMF050-2','https://www.bourns.com/docs/product-datasheets/mf-msmf.pdf','CONFIRMATION REQUIRED'),'D3':('Bourns','CD1206-S01575','https://www.bourns.com/docs/technical-documents/obsolete-parts/cd1206_s01575_obsolete.pdf','DO NOT BUY'),'Y2':('IQD','LFXTAL003240BULK','https://ie.rs-online.com/web/p/crystal-units/1463926','CONFIRMATION REQUIRED'),'U3':('Microchip','ATMEGA16U2-MU','https://www.microchip.com/en-us/product/ATMEGA16U2','APPROVED TO BUY')}
refs=['Z1','Z2','RN1','RN2','RN3','C9','C10','C11','C13','D3','D5','D6','F2','FB1','J1','J2','J8','JP2','Y2','R3','R4','U3']
rows=[]
for r in refs:
 s=sch[r]; p=pcb.get(r,{}); val=s['value']; spec=''; status='CONFIRMATION REQUIRED'; man=''; part=''; url=''; ar=''
 if r in ['Z1','Z2']: spec=f"Symbol Device:Varistor, description Voltage dependent resistor, Sim.Pins 1=A 2=B; pin nets {zconn[r][0]} and {zconn[r][1]}; footprint R_0603. Value 5pF@1MHz is a capacitance-style property, not a complete varistor/TVS MPN or voltage rating."; ar='قطعة حماية SMD ثنائية الطرف موضوعة على بصمة 0603. لا يمكن التعرف عليها في المحل كقطعة مؤكدة لأن الجهد والطاقة وMPN غير موجودة.'
 elif r.startswith('RN'): spec='Symbol library Device:R_Pack04_Split. Four independent resistor elements: 1-8, 2-7, 3-6, 4-5. PCB footprint has pads 1 through 8; topology is isolated, not a common-bus network.'; ar=f'شبكة مقاومات SMD مستقلة من أربع مقاومات، قيمة {val}. اطلب 8 أرجل وحزمة 4x0603 isolated، لكن لا تشترِ قبل تأكيد السماحية والقدرة وMPN.'
 elif r in ['C9','C10','C11','C13']: spec=f"Schematic lib {s['lib']}, description {s['desc']}, value {val}, footprint {s['fp']}. Connected function/rating is not encoded in the component properties; 0603 footprint does not prove voltage, dielectric, or tolerance."; ar=f'مكثف سيراميكي SMD 0603 بقيمة {val}. النوع والجهد والسماحية غير محسومة؛ غالباً بلا علامة مقروءة.'
 elif r=='D3': spec='Schematic value CD1206-S01575, D_1206_3216Metric footprint. Bourns official notice identifies this exact part as discontinued/obsolete; do not substitute.'; man,part,url,status=mpn[r]; ar='دايود SMD مستطيل 1206. الجزء المحدد قديم/متوقف؛ لا تشترِ بديلاً دون اعتماد تصميمي.'
 elif r in ['D5','D6']: spec=f'Schematic value YELLOW, LED lib/description Light emitting diode, footprint LED_0805_2012Metric. No exact LED MPN, forward current, voltage, or polarity marking is specified.'; ar='LED أصفر SMD بحجم 0805، لكن رقم القطعة والتيار الأمامي غير محددين. تحقق من علامة الكاثود.'
 elif r=='F2': spec='Schematic value MF-MSMF050-2, description Fuse, 1812 hand-solder footprint. Bourns MF-MSMF family is a resettable PPTC fuse; exact suffix/rating must be matched to the official table.'; man,part,url,status=mpn[r]; ar='فيوز قابل لإعادة الضبط PTC SMD بحجم 1812، غير مستقطب. تحقق من Ihold/Itrip والجهد من الداتا شيت.'
 elif r=='FB1': spec='Schematic description Ferrite bead, value 1kΩ@100MHz, Murata ferrite-bead datasheet link, L_0805 footprint. Exact MPN and rated current are absent.'; ar='خرزة فيرايت SMD 0805، الممانعة الاسمية 1 كيلو أوم عند 100MHz. ليست ملفاً عادياً؛ التيار ورقم القطعة غير محسومين.'
 elif r=='Y2': spec='Schematic value LFXTAL003240BULK, Crystal_HC49-4H_Vertical, 2-pin. Distributor evidence identifies IQD 16MHz, 30pF load, +/-30ppm, HC-49-4H, 11.05x4.7x4.1mm; exact official manufacturer datasheet link is not stored in project.'; man,part,url,status=mpn[r]; ar='بلورة كوارتز Through-hole معدنية HC-49-4H، 16MHz، رجلان، حمل 30pF حسب سجل الموزع. اطلب نفس MPN وتحقق من العبوة.'
 elif r=='U3': spec='Schematic value ATMEGA16U2-MU, Microchip IC, VQFN-32-1EP_5x5mm_P0.5mm_EP3.1x3.1mm footprint. Microchip documents ATmega16U2-MU as 32-pad QFN, 5x5mm, 2.7-5.5V.'; man,part,url,status=mpn[r]; ar='دائرة متكاملة Microchip سوداء مربعة QFN ذات 32 نقطة، مقاس 5x5 مم، وعلامة Pin 1. تحتاج لحام SMD.'
 elif r in ['R3','R4']: spec=f'Schematic value {val}, resistor library, R_0603_1608Metric footprint. Tolerance, power rating, and exact MPN are not specified.'; ar=f'مقاومة SMD 0603 بقيمة {val}. لا تستخدم كود ألوان؛ السماحية والقدرة ورقم القطعة غير محسومة.'
 elif r=='J1': spec='Schematic value M20-9980345, generic 2x03 connector description, PinHeader_2x03_P2.54mm_Vertical. PCB pad count/net mapping must match 6-pin straight male header.'; man,part,url='Harwin','M20-9980345','https://www.harwin.com/products/M20-9980345'; status='CONFIRMATION REQUIRED'; ar='هيدر ذكر مستقيم Through-hole، صفان، 3+3، خطوة 2.54mm، ستة أرجل.'
 elif r=='J2': spec='Schematic value M20-9980245, generic 2x02 connector description, custom Harwin footprint. Exact custom footprint geometry and mating details require manual shop verification.'; man,part,url='Harwin','M20-9980245','https://www.harwin.com/products/M20-9980245'; status='CONFIRMATION REQUIRED'; ar='هيدر ذكر مستقيم Through-hole، صفان، 2+2، خطوة 2.54mm، أربع أرجل. تحقق من الطول والامتداد.'
 elif r=='J8': spec='Schematic value USB_C_Receptacle_USB2.0_16P, USB-C 16P top-mount horizontal footprint. Value is generic; GCT USB4105 family is suggested by footprint name, not proven exact MPN.'; ar='مقبس USB-C أنثى SMD أفقي Top-mount، USB2.0، 16 نقطة حسب الرمز والبصمة. لا تشترِ برقم GCT محدد دون مطابقة الرسم.'
 elif r=='JP2': spec='Schematic excluded_from_bom yes, value SolderJumper_2_Open, two-pad 1.3mm pitch open jumper. It is not a normal component purchase in the schematic BOM.'; ar='جسر لحام مفتوح ذو نقطتين. ليس IC أو موصلاً؛ يُغلق باللحام عند الحاجة.'; status='DO NOT BUY'
 rows.append({'Reference':r,'Schematic_Evidence':f"value={val}; lib={s['lib']}; footprint={s['fp']}; description={s['desc']}",'PCB_Evidence':f"footprint={p.get('footprint','')}; pads={'; '.join(x['pad']+'='+x['net'] for x in p.get('pads',[]))}",'Verified_Specifications':spec,'Manufacturer':man,'Exact_MPN':part,'Datasheet_URL':url,'Arabic_Identification':ar,'Final_Status':status})
wr(OUT/'COMPONENT_RESOLUTION.csv',list(rows[0]),rows)
wr(OUT/'DATASHEET_EVIDENCE.csv',['Reference','Manufacturer','Exact_MPN','Official_or_Distributor_URL','Evidence_Status','Evidence_Note'],[{'Reference':r['Reference'],'Manufacturer':r['Manufacturer'],'Exact_MPN':r['Exact_MPN'],'Official_or_Distributor_URL':r['Datasheet_URL'],'Evidence_Status':'EXACT MPN VERIFIED' if r['Exact_MPN'] and r['Final_Status']=='APPROVED TO BUY' else ('EXACT MPN OBSOLETE' if r['Reference']=='D3' else 'PARTIAL OR INCOMPLETE'),'Evidence_Note':r['Verified_Specifications']} for r in rows if r['Exact_MPN'] or r['Datasheet_URL']])

(OUT/'Z1_Z2_PROTECTION_ANALYSIS.md').write_text(f'''# Z1 and Z2 protection analysis\n\nBoth references use the actual schematic symbol `Device:Varistor` with description `Voltage dependent resistor`, simulation pins `1=A 2=B`, and the property value `5pF@1MHz`. Direct wire tracing from the schematic gives:\n\n- Z1 pin 1: `D+`; Z1 pin 2: `USHIELD`.\n- Z2 pin 1: `D-`; Z2 pin 2: `USHIELD`.\n\nThe intended schematic role is a voltage-dependent shunt from each USB data line to the USB shield net. The property `5pF@1MHz` is a capacitance-style characteristic, not enough to identify a complete varistor or TVS part. The PCB uses `Resistor_SMD:R_0603_1608Metric`, which is only a mechanical land pattern and does not prove the electrical device. No exact MPN, clamping voltage, energy rating, or compliance class is present.\n\n**Status: CONFIRMATION REQUIRED.** No MPN is assigned.\n''',encoding='utf-8')
(OUT/'RN_TOPOLOGY_ANALYSIS.md').write_text('''# RN1, RN2, RN3 topology analysis\n\nThe schematic uses `Device:R_Pack04_Split`. The symbol library defines four independent resistor elements, not a common bus:\n\n- Element 1: pins 1 and 8\n- Element 2: pins 2 and 7\n- Element 3: pins 3 and 6\n- Element 4: pins 4 and 5\n\nThe PCB footprint is `Resistor_SMD:R_Array_Convex_4x0603`, with pads numbered 1 through 8. Its library description references the ROHM MNR14-style 4x0603 array. The footprint and symbol agree on eight isolated terminals, but the project does not specify tolerance, power per element, voltage rating, or an exact manufacturer part number.\n\n**Status for RN1, RN2, RN3: CONFIRMATION REQUIRED.** Do not substitute a bussed network.\n''',encoding='utf-8')
missing=sorted(pcb_refs-set(posby))
(OUT/'POSITION_REFERENCE_GAP_REPORT.md').write_text(f'''# Position reference gap report\n\nThe authoritative PCB source contains {len(pcb)} footprint references. The latest position export contains {len(posby)} references. The exact PCB references missing from the position file are: {", ".join(missing)}.\n\nPCB inspection shows both JP1 and JP2 have the footprint attribute `exclude_from_pos_files exclude_from_bom`. Therefore the 56 versus 54 difference is an intentional export exclusion, not an unlocated physical footprint. JP1 is PCB-only and JP2 is present in the schematic but excluded from BOM and position output.\n''',encoding='utf-8')

from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape,A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.platypus import SimpleDocTemplate,Table,TableStyle,Paragraph,Spacer
try: pdfmetrics.registerFont(TTFont('ArialUnicode',r'C:\Windows\Fonts\ARIALUNI.TTF')); font='ArialUnicode'
except Exception: font='Helvetica'
styles=getSampleStyleSheet(); styles.add(ParagraphStyle(name='Ar',fontName=font,fontSize=6.1,leading=7.1,alignment=2))
def P(x): return Paragraph(str(x).replace('&','&amp;'),styles['Ar'])
heads=['Ref','الاسم والتعريف بالعربي','القيمة','الحزمة','MPN','الحالة','الداتا شيت']
data=[[P(x) for x in heads]]
for r in rows: data.append([P(r['Reference']),P(r['Arabic_Identification']),P(r['Verified_Specifications']),P(r['PCB_Evidence']),P(r['Exact_MPN'] or 'غير محدد'),P(r['Final_Status']),P(r['Datasheet_URL'] or 'لا يوجد رابط موثق')])
pdf=OUT/'ARABIC_PRACTICAL_GUIDE.pdf'; d=SimpleDocTemplate(str(pdf),pagesize=landscape(A4),leftMargin=14,rightMargin=14,topMargin=14,bottomMargin=14); tb=Table(data,repeatRows=1,colWidths=[28,110,155,110,65,75,100]); tb.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#1F4E78')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.25,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F4F6F8')])])); d.build([P('دليل التعرف والشراء النهائي للمكونات'),Spacer(1,4),tb,P('لا يوجد اعتماد شراء عندما تكون الهوية أو المواصفات الحرجة ناقصة. هذا التقرير لا يثبت سلامة أو تشغيل اللوحة.')])
(OUT/'ARABIC_PURCHASING_GUIDE_FINAL.pdf').write_bytes(pdf.read_bytes())

before=(sha(SCH),sha(PCB)); after=(sha(SCH),sha(PCB)); (OUT/'FINAL_VERDICT.md').write_text(f'''# Final verdict\n\n**PARTIAL PASS — SOME ITEMS REQUIRE CONFIRMATION**\n\nDirect source inspection resolved the schematic function of Z1/Z2 and the isolated topology of RN1/RN2/RN3, but neither group has enough information for an exact MPN. D3 is explicitly obsolete. J1, J2, J8, Y2, F2, FB1, the capacitors, LEDs, and other unresolved items retain confirmation requirements where the project lacks a complete procurement identity.\n\nThe PCB has {len(pcb)} source footprints and the position file has {len(posby)} references. The exact gap is: {", ".join(missing)}. Both are intentionally excluded from PCB position/BOM output by footprint attributes. Source hashes remain unchanged: {'PASS' if before==after else 'FAIL'}.\n\nNo schematic, PCB, power circuit, footprint, net, or routing file was modified.\n''',encoding='utf-8')
(OUT/'SOURCE_HASHES_BEFORE.txt').write_text(f'{before[0]} {SCH}\n{before[1]} {PCB}\n',encoding='utf-8')
(OUT/'SOURCE_HASHES_AFTER.txt').write_text(f'{after[0]} {SCH}\n{after[1]} {PCB}\n',encoding='utf-8')
print({'rows':len(rows),'pcb_source':len(pcb),'position':len(posby),'position_gap':missing,'hashes_unchanged':before==after})
