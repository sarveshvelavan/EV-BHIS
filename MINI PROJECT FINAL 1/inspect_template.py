from docx import Document

doc = Document('EV_Battery_Health_Certificate.docx')

with open('template_dump.txt', 'w', encoding='utf-8') as f:
    f.write("=== PARAGRAPHS ===\n")
    for i, p in enumerate(doc.paragraphs):
        f.write(f"P{i}: [{p.text}]\n")

    f.write("\n=== TABLES ===\n")
    for ti, t in enumerate(doc.tables):
        f.write(f"Table {ti}:\n")
        for ri, row in enumerate(t.rows):
            cells = [c.text for c in row.cells]
            f.write(f"  Row {ri}: {cells}\n")

print("Done! Saved to template_dump.txt")
