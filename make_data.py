"""Creates SYNTHETIC sample data: 24 JDs and a placement FAQ PDF."""
from pathlib import Path
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph

ROLES = [("Backend Developer","Java, Spring Boot, SQL, REST APIs, Docker"),
 ("Data Analyst","SQL, Excel, Python, Power BI, Statistics"),
 ("Cloud Engineer","Azure, Linux, Networking, Terraform, Kubernetes"),
 ("Frontend Developer","JavaScript, React, HTML, CSS, TypeScript"),
 ("ML Engineer","Python, PyTorch, Statistics, MLOps, SQL"),
 ("QA Engineer","Selenium, Java, SQL, Postman, Jenkins"),
 ("DevOps Engineer","Linux, Docker, Kubernetes, CI/CD, Ansible"),
 ("Security Analyst","Networking, Linux, SIEM, Python, OWASP")]
FIRMS = ["Acme Labs","Bluepeak","Cobalt Systems"]

Path("data/jds").mkdir(parents=True, exist_ok=True)
for i in range(24):
    role, skills = ROLES[i % 8]; firm = FIRMS[i // 8]
    cgpa = (6.0, 6.5, 7.0, 7.5)[(i + i // 8) % 4]
    branches = "CSE, IT" if i % 3 == 0 else "CSE, IT, ECE" if i % 3 == 1 else "CSE, IT, ECE, EEE"
    Path(f"data/jds/JD{i+1:02}.md").write_text(
        f"# JD{i+1:02}: {role} at {firm}\nMinimum CGPA: {cgpa}\nEligible branches: {branches}\n"
        f"Maximum active backlogs: {i % 2}\nRequired skills: {skills}\n"
        f"Responsibilities: Build, test and support {role.lower()} work with a mentored team.\n")

FAQ = [("Eligibility","Students of the 2027 graduating batch may register. Each job description sets its own CGPA, branch and backlog limits, and those limits apply."),
 ("Backlogs","An active backlog is a subject not yet cleared on the date of application. Cleared backlogs are not counted as active."),
 ("Offers","A student who accepts one offer may apply only to roles the placement cell marks as dream roles."),
 ("Documents","Carry a resume, college ID and all semester mark sheets to every selection round."),
 ("Process","Selection usually has an online assessment, a technical interview and an HR interview."),
 ("Preparation","For technical rounds, revise the required skills in the job description and be ready to explain one project in detail.")]
s = getSampleStyleSheet()
SimpleDocTemplate("data/faq.pdf").build([p for h, t in FAQ for p in (Paragraph(h, s["Heading2"]), Paragraph(t, s["Normal"]))])
