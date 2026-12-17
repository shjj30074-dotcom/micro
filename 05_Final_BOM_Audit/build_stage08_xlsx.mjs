import fs from 'node:fs/promises';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';
const d='C:/Users/Ahmed/Desktop/Final Microprocessor Project/05_Final_BOM_Audit/08_Final_Purchasing_Release';
function csv(s){const a=[];let r=[],f='',q=false;for(let i=0;i<s.length;i++){let c=s[i],n=s[i+1];if(q){if(c==='"'&&n==='"'){f+='"';i++;}else if(c==='"')q=false;else f+=c;}else if(c==='"')q=true;else if(c===','){r.push(f);f='';}else if(c==='\n'){r.push(f);a.push(r);r=[];f='';}else if(c!=='\r')f+=c;}if(f||r.length){r.push(f);a.push(r)}return a}
const bom=csv(await fs.readFile(`${d}/FINAL_PURCHASING_BOM.csv`,'utf8'));
const ev=csv(await fs.readFile(`${d}/COMPONENT_DATASHEET_EVIDENCE.csv`,'utf8'));
const rows=bom.slice(1); const h=bom[0];
const idx=Object.fromEntries(h.map((x,i)=>[x,i]));
const wb=Workbook.create({defaultFont:'Arial'}); wb.calculationSettings={...wb.calculationSettings,mode:'autoNoTable'};
function add(name,data,width=20){const sh=wb.worksheets.add(name);sh.getRangeByIndexes(4,1,data.length,data[0].length).values=data;sh.getRange('B2').values=[[name]];sh.getRangeByIndexes(4,1,1,data[0].length).format={fill:'#1F4E78',font:{color:'#FFFFFF',bold:true}};sh.getRangeByIndexes(4,1,data.length,data[0].length).format.wrapText=true;sh.getRange('B:AZ').format.columnWidth=width;sh.freezePanes.freezeRows(5);sh.showGridLines=false;return sh}
add('Complete BOM',bom,22);
add('Approved to Buy',[h,...rows.filter(r=>r[idx.Final_Status]==='APPROVED TO BUY')],22);
add('Confirmation Required',[h,...rows.filter(r=>r[idx.Final_Status]==='CONFIRMATION REQUIRED')],22);
add('Do Not Buy',[h,...rows.filter(r=>r[idx.Final_Status]==='DO NOT BUY')],22);
add('DNP and Mechanical', [['Reference','Classification','Evidence'],['R1','DNP','Excluded from fitted BOM in corrective release'],['JP1','Mechanical/PCB-only','Excluded from position/BOM by PCB attribute'],['JP2','Mechanical/optional jumper','Excluded from position/BOM by PCB attribute']],24);
add('Datasheet Evidence',ev,24);
const qs=[['Reference','Status','Per Board','Suggested Spare','Total Purchase Qty'],...rows.map(r=>[r[idx.Reference],r[idx.Final_Status],r[idx.Quantity_Per_Board],r[idx.Suggested_Spare_Quantity],r[idx.Total_Purchase_Quantity]])];add('Quantity Summary',qs,24);
wb.recalculate();const x=await SpreadsheetFile.exportXlsx(wb);await x.save(`${d}/FINAL_PURCHASING_BOM.xlsx`);
