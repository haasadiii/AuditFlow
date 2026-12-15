from auditflow.app.core import ROOT
from auditflow.app.portfolio import title, heading, p, pdf

lines = (ROOT / "docs/history/career_v4.md").read_text().splitlines()
story = title(
    "Interview and demonstration guide", "Hamid Asadi | Audit & Technology portfolio preparation"
)
for l in lines[1:]:
    if not l.strip():
        continue
    if l.startswith("## "):
        story.append(heading(l[3:]))
        continue
    text = l.replace("**", "").replace("`", "")
    story.append(p(text))
pdf(ROOT / "outputs_v4/interview_guide_v4.pdf", story)
