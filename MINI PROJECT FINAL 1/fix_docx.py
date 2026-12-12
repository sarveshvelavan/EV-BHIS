import docx

doc_path = 'EV_Battery_Health_Certificate.docx'
doc = docx.Document(doc_path)

for table in doc.tables:
    for row in table.rows:
        for cell in row.cells:
            if '((' in cell.text or '))' in cell.text:
                # We need to replace text in paragraphs to keep formatting
                for p in cell.paragraphs:
                    if '((' in p.text:
                        p.text = p.text.replace('((', '')
                    if '))' in p.text:
                        p.text = p.text.replace('))', '')

doc.save(doc_path)
print("Fixed double parentheses in the template.")
