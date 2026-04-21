import PyPDF2
from langchain.tools import tool

def extract_text(file_path: str) -> str:
    """
    Extracts raw text from a PDF file.
    Used by the GUI for medical report processing.
    """
    text = ""
    try:
        with open(file_path, "rb") as file:
            reader = PyPDF2.PdfReader(file)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        
        # Simple cleaning to help the LLM
        clean_text = " ".join(text.split())
        return clean_text if clean_text else "No readable text found in PDF."
        
    except Exception as e:
        return f"Error reading PDF: {str(e)}"

# --- THE FIX: Create the alias for workflow.py ---
read_medical_pdf = extract_text

@tool
def pdf_analyzer_tool(file_path: str) -> str:
    """
    Useful for when you need to answer questions about a medical report PDF.
    """
    return extract_text(file_path)