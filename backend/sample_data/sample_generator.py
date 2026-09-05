import io
from pathlib import Path
import docx
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

BASE_DIR = Path(__file__).resolve().parent

def generate_demo_lease_text() -> str:
    return """COMMERCIAL LEASE AGREEMENT

SECTION 1: PARTIES AND PREMISES
This Commercial Lease Agreement (the "Lease") is entered into as of September 1, 2026, by and between Apex Property Holdings LLC ("Landlord"), and NexaTech Solutions Inc. ("Tenant"). Landlord hereby leases to Tenant approximately 5,000 square feet of commercial office space located at 100 Innovation Boulevard, Suite 400, Metro City.

SECTION 2: TERM AND NOTICE PERIOD
The term of this Lease shall be three (3) years commencing October 1, 2026. Either party may elect not to renew this lease by providing fifteen (15) days written notice prior to the expiration of the current term.

SECTION 3: BASE RENT AND UNILATERAL MODIFICATION
Tenant agrees to pay Landlord a base rent of $12,500.00 per month. Rent is due on the first day of each calendar month. Notwithstanding anything to the contrary, Landlord reserves the right to increase the base rent at landlord's sole discretion at any time during the lease term without prior written consent of Tenant.

SECTION 4: SECURITY DEPOSIT
Upon execution of this Lease, Tenant shall deposit with Landlord the sum of $62,500.00, representing five (5) months' base rent, as a security deposit for the full and faithful performance of Tenant's obligations.

SECTION 5: MAINTENANCE AND REPAIRS
Landlord shall be responsible for keeping the foundation, exterior roof, and structural integrity of the building in good repair. Tenant shall be responsible for ordinary maintenance of the interior premises and keeping the leased space in clean condition.

SECTION 6: PROPERTY DAMAGE AND LIABILITY
Tenant shall maintain commercial general liability insurance. Tenant shall be responsible for damage caused by Tenant's negligence or willful misconduct. Neither party shall be liable for damages covered by standard property insurance, and each party waives claims against the other to the extent covered by insurance.

SECTION 7: GOVERNING LAW AND SEVERABILITY
This Agreement shall be construed in accordance with the laws of the State. If any provision is held invalid, the remainder of the Lease shall remain in full force and effect.
"""

def generate_clean_lease_text() -> str:
    return """STANDARD CORPORATE LEASE AGREEMENT

SECTION 1: PREMISES AND TERM
This Lease is entered into between Sterling Holdings LLC ("Landlord") and Zenith Corp ("Tenant") for the premises at 500 Enterprise Way. The term shall be for twenty-four (24) months.

SECTION 2: RENT AND SECURITY DEPOSIT
Tenant shall pay monthly base rent of $8,000.00. Tenant shall deposit a security deposit of $16,000.00, representing two (2) months' base rent. Landlord shall return the security deposit within thirty (30) days following lease expiration, less any legitimate itemized deductions for damages beyond reasonable wear and tear.

SECTION 3: NOTICE PERIOD AND TERMINATION
Either party may terminate or request non-renewal upon sixty (60) days prior written notice. In the event of non-monetary default, Tenant shall be entitled to fifteen (15) days written notice to cure.

SECTION 4: MAINTENANCE AND REPAIRS
Landlord shall maintain the structural walls, roof, HVAC systems, plumbing, and electrical distribution. Tenant shall maintain internal decorative finishes and routine interior cleanliness.

SECTION 5: PROPERTY DAMAGE AND LIABILITY
Tenant shall be liable only for damage arising from Tenant's gross negligence. Both parties agree to a mutual waiver of subrogation.
"""

def create_demo_files():
    sample_dir = BASE_DIR
    sample_dir.mkdir(parents=True, exist_ok=True)

    demo_text = generate_demo_lease_text()
    clean_text = generate_clean_lease_text()

    # 1. Create Demo DOCX
    doc = docx.Document()
    for line in demo_text.strip().splitlines():
        if line.startswith("SECTION") or line.startswith("COMMERCIAL"):
            doc.add_heading(line, level=1 if line.startswith("COMMERCIAL") else 2)
        else:
            doc.add_paragraph(line)
    doc.save(sample_dir / "Commercial_Lease_Agreement_PS05_Demo.docx")

    # 2. Create Demo PDF
    pdf_path = sample_dir / "Commercial_Lease_Agreement_PS05_Demo.pdf"
    doc_pdf = SimpleDocTemplate(str(pdf_path), pagesize=letter, leftMargin=40, rightMargin=40, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()
    story = []
    for line in demo_text.strip().splitlines():
        if line.startswith("COMMERCIAL"):
            story.append(Paragraph(f"<b>{line}</b>", styles['Heading1']))
            story.append(Spacer(1, 10))
        elif line.startswith("SECTION"):
            story.append(Paragraph(f"<b>{line}</b>", styles['Heading2']))
            story.append(Spacer(1, 4))
        elif line.strip():
            story.append(Paragraph(line, styles['Normal']))
            story.append(Spacer(1, 8))
    doc_pdf.build(story)

    # 3. Create Clean PDF
    clean_pdf_path = sample_dir / "Standard_Compliant_Lease_Agreement.pdf"
    clean_doc_pdf = SimpleDocTemplate(str(clean_pdf_path), pagesize=letter, leftMargin=40, rightMargin=40, topMargin=40, bottomMargin=40)
    clean_story = []
    for line in clean_text.strip().splitlines():
        if line.startswith("STANDARD"):
            clean_story.append(Paragraph(f"<b>{line}</b>", styles['Heading1']))
            clean_story.append(Spacer(1, 10))
        elif line.startswith("SECTION"):
            clean_story.append(Paragraph(f"<b>{line}</b>", styles['Heading2']))
            clean_story.append(Spacer(1, 4))
        elif line.strip():
            clean_story.append(Paragraph(line, styles['Normal']))
            clean_story.append(Spacer(1, 8))
    clean_doc_pdf.build(clean_story)

    print("Successfully generated sample lease files: Demo DOCX, Demo PDF, and Clean PDF")

if __name__ == "__main__":
    create_demo_files()
