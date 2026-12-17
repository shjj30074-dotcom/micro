import fs from 'node:fs/promises';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';

const outDir = 'C:/Users/Ahmed/Desktop/Final Microprocessor Project/05_Final_BOM_Audit/03_Final_Purchasing';
const bomPath = `${outDir}/BOM_FINAL_VERIFIED.csv`;
function parseCsv(s){
  const rows=[]; let row=[], field='', quoted=false;
  for(let i=0;i<s.length;i++){ const c=s[i], n=s[i+1];
    if(quoted){ if(c==='"' && n==='"'){field+='"'; i++;} else if(c==='"'){quoted=false;} else field+=c; }
    else if(c==='"') quoted=true; else if(c===','){row.push(field);field='';} else if(c==='\n'){row.push(field); rows.push(row); row=[]; field='';} else if(c!=='\r') field+=c;
  }
  if(field.length||row.length){row.push(field);rows.push(row);} return rows;
}
const rows=parseCsv(await fs.readFile(bomPath,'utf8'));
const wb=Workbook.create({defaultFont:'Helvetica Neue'}); wb.calculationSettings={...wb.calculationSettings,mode:'autoNoTable'};
const summary=wb.worksheets.add('Summary'); const bom=wb.worksheets.add('BOM'); const audit=wb.worksheets.add('PCB-only audit');
summary.showGridLines=false; bom.showGridLines=false; audit.showGridLines=false;
summary.getRange('B2:H2').values=[['Final purchasing reconciliation','','','','','','']]; summary.getRange('B3').values=[['Summary']]; summary.getRange('B5:C12').values=[
 ['Metric','Value'],['Schematic BOM records',26],['PCB references',54],['Matched by reference',25],['Fitted schematic purchase records',25],['Approved to buy',1],['Confirmation required',24],['Final verdict','PARTIAL PASS — SOME COMPONENTS REQUIRE CONFIRMATION']];
summary.getRange('B2:H2').format.font={name:'Helvetica Neue',size:14,bold:true}; summary.getRange('B5:C5').format={fill:'#1F4E78',font:{color:'#FFFFFF',bold:true}}; summary.getRange('B5:C12').format.font={name:'Helvetica Neue',size:10}; summary.getRange('B12:C12').format={fill:'#FCE4D6',font:{bold:true,color:'#9C0006'}}; summary.getRange('B5:C12').format.borders={preset:'outside',style:'thin'}; summary.getRange('B:B').format.columnWidth=30; summary.getRange('C:C').format.columnWidth=42;
bom.getRangeByIndexes(4,1,rows.length,rows[0].length).values=rows; bom.getRange('B2').values=[['BOM final verified']]; bom.getRange('B3').values=[['BOM']]; bom.getRangeByIndexes(4,1,1,rows[0].length).format={fill:'#1F4E78',font:{color:'#FFFFFF',bold:true}}; bom.getRangeByIndexes(4,1,rows.length,rows[0].length).format.font={name:'Helvetica Neue',size:9}; bom.getRangeByIndexes(4,1,rows.length,rows[0].length).format.wrapText=true; bom.freezePanes.freezeRows(5); bom.getRange('B:Z').format.columnWidth=18;
const auditCsv=parseCsv(await fs.readFile('C:/Users/Ahmed/Desktop/Final Microprocessor Project/05_Final_BOM_Audit/02_Reconciliation/PCB_ONLY_REFERENCE_ANALYSIS.csv','utf8')); audit.getRangeByIndexes(4,1,auditCsv.length,auditCsv[0].length).values=auditCsv; audit.getRange('B2').values=[['PCB-only reference analysis']]; audit.getRange('B3').values=[['PCB-only audit']]; audit.getRangeByIndexes(4,1,1,auditCsv[0].length).format={fill:'#1F4E78',font:{color:'#FFFFFF',bold:true}}; audit.getRangeByIndexes(4,1,auditCsv.length,auditCsv[0].length).format.font={name:'Helvetica Neue',size:10}; audit.getRangeByIndexes(4,1,auditCsv.length,auditCsv[0].length).format.wrapText=true; audit.freezePanes.freezeRows(5); audit.getRange('B:F').format.columnWidth=28;
for(const sh of [summary,bom,audit]){ sh.getRange('B2:Z2').format.borders={bottom:{style:'thin'}}; sh.getRange('B2:Z2').format.font.name='Helvetica Neue'; }
wb.recalculate(); const xlsx=await SpreadsheetFile.exportXlsx(wb); await xlsx.save(`${outDir}/BOM_FINAL_VERIFIED.xlsx`);
const preview=await wb.render({sheetName:'Summary',autoCrop:'all',scale:1,format:'png'}); await fs.writeFile(`${outDir}/BOM_FINAL_VERIFIED_preview.png`,new Uint8Array(await preview.arrayBuffer()));
