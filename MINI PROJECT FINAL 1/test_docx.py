import docx

def read_docx(filename):
    doc = docx.Document(filename)
    with open("docx_output.txt", "w", encoding="utf-8") as f:
        f.write("--- Paragraphs ---\n")
        for para in doc.paragraphs:
            if para.text.strip():
                f.write(para.text + "\n")
        
        f.write("\n--- Tables ---\n")
        for b in doc.tables:
            for row in b.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        f.write("- " + cell.text.strip() + "\n")

if __name__ == "__main__":
    read_docx("EV_Battery_Health_Certificate.docx")
