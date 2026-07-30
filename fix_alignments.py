import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH

doc_path = 'EV_Battery_Health_Certificate.docx'
doc = docx.Document(doc_path)

for t_idx, table in enumerate(doc.tables):
    for r_idx, row in enumerate(table.rows):
        for c_idx, cell in enumerate(row.cells):
            if '{{' in cell.text:
                for p in list(cell.paragraphs):
                    if '{{' in p.text:
                        # Clean the text
                        clean_text = p.text.strip().replace('\t', '').replace('\n', '')
                        # This wipes runs and replaces with a single plain run
                        p.text = clean_text
                        p.style = doc.styles['Normal']
                        
                        # Ensure no weird lines
                        for run in p.runs:
                            run.font.underline = False
                            run.font.strike = False
                            
                        # Align nicely in the middle of the box
                        if t_idx == 1 and c_idx == 2:  # Vehicle Info table, value column
                            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                            p.paragraph_format.tab_stops.clear_all()
                        elif t_idx == 2 and c_idx in [1, 2]: # Parameters table, value and status columns
                            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                            p.paragraph_format.tab_stops.clear_all()
                    else:
                        # If the paragraph does NOT contain Jinja tags, it is a hidden vector line/drawing!
                        # Burn it with fire.
                        pe = p._element
                        pe.getparent().remove(pe)
                        
doc.save(doc_path)
print("Formatting and alignments fixed.")
