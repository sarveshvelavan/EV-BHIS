import docx

doc = docx.Document('EV_Battery_Health_Certificate.docx')
with open('debug_formatting.txt', 'w', encoding='utf-8') as f:
    for t_idx, table in enumerate(doc.tables):
        for r_idx, row in enumerate(table.rows):
            for c_idx, cell in enumerate(row.cells):
                if '{{' in cell.text:
                    f.write(f'Table {t_idx}, Row {r_idx}, Col {c_idx}:\n')
                    f.write(f'  Text: {repr(cell.text)}\n')
                    for p in cell.paragraphs:
                        f.write(f'  Paragraph Alignment: {p.alignment}\n')
                        for run in p.runs:
                            f.write(f'    Run Text: {repr(run.text)} | Underline: {run.underline} | Strike: {run.font.strike}\n')
