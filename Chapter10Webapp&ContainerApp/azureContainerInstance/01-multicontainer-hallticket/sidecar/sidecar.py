from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
import time
import datetime
import traceback

SHARED = Path("/shared")
POLL_SECONDS = 2

def create_pdf(output_path, name, batch, course):
    page_w, page_h = A4
    pdf = canvas.Canvas(str(output_path), pagesize=A4)
    navy = HexColor("#123b5d")
    red = HexColor("#c8102e")

    pdf.setStrokeColor(navy)
    pdf.setLineWidth(2)
    pdf.rect(35, 35, page_w - 70, page_h - 70)

    pdf.setFillColor(navy)
    pdf.rect(36, page_h - 125, page_w - 72, 88, fill=1, stroke=0)
    pdf.setFillColor(HexColor("#ffffff"))
    pdf.setFont("Helvetica-Bold", 19)
    pdf.drawCentredString(page_w / 2, page_h - 75, "DEMO INSTITUTE")
    pdf.setFont("Helvetica", 11)
    pdf.drawCentredString(page_w / 2, page_h - 98, "EXAMINATION CELL")

    pdf.setFillColor(red)
    pdf.setFont("Helvetica-Bold", 17)
    pdf.drawCentredString(page_w / 2, page_h - 165, "HALL TICKET")

    y = page_h - 235
    for label, value in [
        ("Candidate name", name),
        ("Batch", batch),
        ("Course", course),
        ("Exam", "End Semester Examination (Demo)"),
        ("Generated", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    ]:
        pdf.setFillColor(HexColor("#667788"))
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(75, y, label.upper())
        pdf.setFillColor(navy)
        pdf.setFont("Helvetica", 14)
        pdf.drawString(75, y - 22, value[:90])
        y -= 75

    pdf.setFillColor(HexColor("#333333"))
    pdf.setFont("Helvetica-Oblique", 9)
    pdf.drawString(75, 85, "Training demonstration only – not an official examination document.")
    pdf.save()

def process_request(request_file):
    lines = request_file.read_text(encoding="utf-8").splitlines()
    if len(lines) < 4:
        raise ValueError(f"Invalid request file: {request_file.name}")
    name, batch, course, output = lines[:4]
    create_pdf(Path(output), name, batch, course)
    print(f"Generated PDF for {name}; output={output}", flush=True)
    request_file.unlink(missing_ok=True)

print("PDF sidecar started; watching /shared for requests", flush=True)
while True:
    for request_file in SHARED.glob("*.txt"):
        try:
            process_request(request_file)
        except Exception:
            print(f"Failed processing {request_file}", flush=True)
            traceback.print_exc()
    time.sleep(POLL_SECONDS)
