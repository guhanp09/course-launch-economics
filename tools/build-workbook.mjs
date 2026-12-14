import fs from 'node:fs/promises';
import path from 'node:path';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';

const root = process.cwd();
const config = JSON.parse(await fs.readFile(path.join(root, 'data/assumptions.json'), 'utf8'));
const workbook = Workbook.create();
const view = workbook.worksheets.add('Decision');
const inputs = workbook.worksheets.add('Inputs');
const dark = '#193348';
const muted = '#496477';
const editable = '#005DA6';
const paper = '#F0F5F8';
const set = (s, address, value) => {
  if (typeof value === 'string' && value.startsWith('=')) s.getRange(address).formulas = [[value]];
  else s.getRange(address).values = [[value]];
};
const band = (s, range) => {
  s.getRange(range).format.fill = dark;
  s.getRange(range).format.font.color = '#FFFFFF';
  s.getRange(range).format.font.bold = true;
};
const money = '#,##0;[Red](#,##0);–';
const percent = '0.0%;[Red](0.0%);–';
for (const sheet of [view, inputs]) {
  sheet.showGridLines = false;
  sheet.getRange('A1:G31').format.font.name = 'Aptos';
  sheet.getRange('A1:G31').format.font.size = 10;
  sheet.getRange('A1:G31').format.rowHeight = 19;
  for (const [column, width] of Object.entries({ A:29, B:17, C:22, D:15, E:26, F:18, G:18 })) {
    sheet.getRange(column + ':' + column).format.columnWidth = width;
  }
}
function header(sheet, title, subtitle) {
  sheet.getRange('A1:G1').merge();
  set(sheet, 'A1', title);
  band(sheet, 'A1:G1');
  sheet.getRange('A1:G1').format.rowHeight = 29;
  sheet.getRange('A1').format.font.size = 16;
  sheet.getRange('A2:G2').merge();
  set(sheet, 'A2', subtitle);
  sheet.getRange('A2').format.font.color = muted;
}
header(inputs, 'Synthetic operating assumptions', 'INR excludes GST. Public catalogue sources are in data/benchmark.csv.');
const fields = [
  ['Price, INR', 'price'], ['Reference price, INR', 'reference_price'], ['Price elasticity', 'elasticity'],
  ['Seat cap', 'capacity'], ['Min. retained learners', 'minimum_retained'], ['Base refund rate', 'refund_rate'],
  ['Partner share', 'partner_share'], ['Payment processing', 'processing_rate'],
  ['Delivery per retained learner', 'delivery_per_retained'], ['Fixed launch cost, INR', 'fixed_cost'],
];
inputs.getRange('A4:C4').values = [['Driver', ...config.options.map(x => x.name)]];
band(inputs, 'A4:C4');
inputs.getRange('A5:C14').values = fields.map(([label, key]) => [label, ...config.options.map(x => x[key])]);
set(inputs, 'A15', 'Contribution margin hurdle');
set(inputs, 'B15', config.target_margin);
inputs.getRange('B5:C15').format.font.color = editable;
inputs.getRange('B10:C12').format.numberFormat = percent;
inputs.getRange('B15').format.numberFormat = percent;
inputs.getRange('B5:C6').format.numberFormat = money;
inputs.getRange('B13:C14').format.numberFormat = money;

inputs.getRange('A18:D18').values = [['Scenario', 'Lead cost ×', 'Pay rate ×', 'Refund change']];
band(inputs, 'A18:D18');
inputs.getRange('A19:D21').values = config.scenarios.map(c => [c.name, c.lead_cost_multiplier, c.pay_multiplier, c.refund_change]);
inputs.getRange('B19:D21').format.font.color = editable;
inputs.getRange('B19:C21').format.numberFormat = '0.00';
inputs.getRange('D19:D21').format.numberFormat = percent;

inputs.getRange('A24:G24').values = [['Channel', 'Budget, INR', 'Cost per lead, INR', 'Application rate', 'Qualification rate', 'Paid rate', 'Option']];
band(inputs, 'A24:G24');
inputs.getRange('A25:G30').values = config.options.flatMap((o, i) =>
  o.channels.map(c => [c.name, c.budget, c.cost_per_lead, c.application_rate, c.qualification_rate, c.pay_rate, i + 1]));
inputs.getRange('B25:F30').format.font.color = editable;
inputs.getRange('B25:C30').format.numberFormat = money;
inputs.getRange('D25:F30').format.numberFormat = percent;

header(view, 'Course launch economics', 'Independent work sample  •  Synthetic forecast  •  INR excludes GST  •  15 Dec 2026');
set(view, 'A4', 'Course  1 or 2'); set(view, 'B4', 1);
set(view, 'C4', '=INDEX(Inputs!B4:C4,1,B4)');
set(view, 'E4', 'Scenario  1 to 3'); set(view, 'F4', 2);
set(view, 'G4', '=INDEX(Inputs!A19:A21,F4,1)');
view.getRange('B4').format.fill = '#DDEEFE';
view.getRange('F4').format.fill = '#DDEEFE';
view.getRange('B4').format.font.color = editable;
view.getRange('F4').format.font.color = editable;
view.dataValidations.add({range:'B4', rule:{type:'whole', operator:'between', formula1:1, formula2:2}});
view.dataValidations.add({range:'F4', rule:{type:'whole', operator:'between', formula1:1, formula2:3}});
set(view, 'A6', 'Active assumptions');
set(view, 'E6', 'Cohort economics');
band(view, 'A6:B6'); band(view, 'E6:F6');
for (let i = 0; i < fields.length; i++) {
  set(view, 'A' + (i + 7), i === 5 ? 'Scenario refund rate' : fields[i][0]);
  const inputRow = i + 5;
  const refund = i === 5 ? '+INDEX(Inputs!D19:D21,F4,1)' : '';
  set(view, 'B' + (i + 7), '=INDEX(Inputs!B' + inputRow + ':C' + inputRow + ',1,B4)' + refund);
}
set(view, 'A17', 'Contribution margin hurdle'); set(view, 'B17', '=Inputs!B15');
set(view, 'A18', 'Lead cost multiplier'); set(view, 'B18', '=INDEX(Inputs!B19:B21,F4,1)');
set(view, 'A19', 'Pay rate multiplier'); set(view, 'B19', '=INDEX(Inputs!C19:C21,F4,1)');
view.getRange('B12:B14').format.numberFormat = percent;
view.getRange('B17').format.numberFormat = percent;
view.getRange('B7:B8').format.numberFormat = money;
view.getRange('B15:B16').format.numberFormat = money;
const outputs = [
  ['Booked seats', '=MIN(B10,SUM(G25:G27))'],
  ['Retained learners', '=F7*(1-B12)'],
  ['Gross billed tuition', '=F7*B7'],
  ['Refunds', '=F9*B12'],
  ['Net tuition', '=F9-F10'],
  ['University / partner share', '=F11*B13'],
  ['Processing on gross', '=F9*B14'],
  ['Variable delivery', '=F8*B15'],
  ['Acquisition spend', '=SUM(B25:B27)'],
  ['Fixed launch costs', '=B16'],
  ['Cohort contribution', '=F11-SUM(F12:F16)'],
  ['Contribution margin', '=IF(F11>0,F17/F11,"N/A")'],
  ['Net tuition per booked seat', '=B7*(1-B12)'],
  ['Contribution per booked seat', '=F19*(1-B13)-B7*B14-(1-B12)*B15'],
  ['Break-even booked seats', '=IF(F20>0,ROUNDUP(SUM(F15:F16)/F20,0),"N/A")'],
  ['Booked seats for margin hurdle', '=IF(F20>F19*B17,ROUNDUP(SUM(F15:F16)/(F20-F19*B17),0),"N/A")'],
  ['Commercial gate', '=IF(AND(F8>=B11,F11>0,F17>=F11*B17),"Pass","Hold")'],
];
for (let i = 0; i < outputs.length; i++) {
  set(view, 'E' + (i+7), outputs[i][0]);
  set(view, 'F' + (i+7), outputs[i][1]);
}
view.getRange('F7:F8').format.numberFormat = '0.0';
view.getRange('F9:F17').format.numberFormat = money;
view.getRange('F18').format.numberFormat = percent;
view.getRange('F19:F20').format.numberFormat = money;
for (const row of [8, 11, 17, 18, 23]) {
  view.getRange('E' + row + ':F' + row).format.fill = paper;
  view.getRange('E' + row + ':F' + row).format.font.bold = true;
}
view.getRange('A24:G24').values = [['First-touch channel', 'Spend, INR', 'Scenario CPL', 'Leads', 'Applications', 'Qualified', 'Paid intent']];
band(view, 'A24:G24');
for (let row = 25; row <= 27; row++) {
  const sourceRow = '($B$4-1)*3+' + (row-24);
  const input = column => 'INDEX(Inputs!' + column + '25:' + column + '30,' + sourceRow + ',1)';
  set(view, 'A' + row, '=' + input('A'));
  set(view, 'B' + row, '=' + input('B'));
  set(view, 'C' + row, '=' + input('C') + '*$B$18');
  set(view, 'D' + row, '=B' + row + '/C' + row);
  set(view, 'E' + row, '=D' + row + '*' + input('D'));
  set(view, 'F' + row, '=E' + row + '*' + input('E'));
  set(view, 'G' + row, '=F' + row + '*MIN(1,' + input('F') + '*$B$19*($B$7/$B$8)^(-$B$9))');
}
view.getRange('B25:C27').format.numberFormat = money;
view.getRange('D25:G27').format.numberFormat = '0.0';
view.getRange('A29:G29').merge();
set(view, 'A29', 'Pass applies to this scenario only. The launch decision also needs demand evidence and partner approval.');
view.getRange('A30:G30').merge();
set(view, 'A30', 'Edit blue controls and inputs. The CLI exports all comparative scenarios and price sensitivities.');
view.getRange('A29:G30').format.font.color = muted;
const forecastRows = (await fs.readFile(path.join(root, 'outputs/scenario_results.csv'), 'utf8')).trim().split(/\r?\n/);
const forecastFields = forecastRows.shift().split(',');
for (const record of forecastRows) {
  const row = Object.fromEntries(record.split(',').map((value, i) => [forecastFields[i], value]));
  set(view, 'B4', config.options.findIndex(option => option.name === row.option) + 1);
  set(view, 'F4', config.scenarios.findIndex(scenario => scenario.name === row.scenario) + 1);
  for (const [address, field] of [['F8','retained'], ['F11','net_tuition'], ['F17','contribution'], ['F18','margin']]) {
    const observed = view.getRange(address).values[0][0];
    if (typeof observed !== 'number' || Math.abs(observed - Number(row[field])) > 0.0001)
      throw new Error('Workbook differs from CLI at ' + row.option + ' ' + row.scenario + ' ' + address + ' (' + observed + ')');
  }
  if (view.getRange('F23').values[0][0] !== row.gate)
    throw new Error('Workbook gate differs from CLI at ' + row.option + ' ' + row.scenario);
}
set(view, 'B4', 1);
set(view, 'F4', config.scenarios.findIndex(scenario => scenario.name === config.base_case) + 1);
console.log('Verified 30 workbook results across all six option-scenario selections.');
const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(path.join(root, 'outputs/course_launch_model.xlsx'));
const preview = await workbook.render({sheetName:'Decision', range:'A1:G30', scale:1.2, format:'png'});
await fs.writeFile(process.argv[2], new Uint8Array(await preview.arrayBuffer()));
console.log(JSON.stringify({net:view.getRange('F11').values, contribution:view.getRange('F17').values, margin:view.getRange('F18').values, gate:view.getRange('F23').values}));
