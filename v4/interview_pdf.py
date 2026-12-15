from pathlib import Path
from v4.core import ROOT
from v4.portfolio import title,heading,p,pdf
from reportlab.platypus import PageBreak,KeepTogether
import re
lines=(ROOT/'docs/career_v4.md').read_text().splitlines();story=title('Interview and demonstration guide','Hamid Asadi | Audit & Technology portfolio preparation')
for l in lines[1:]:
 if not l.strip():continue
 if l.startswith('## '):
  story.append(heading(l[3:]));continue
 text=l.replace('**','').replace('`','')
 story.append(p(text))
pdf(ROOT/'outputs_v4/interview_guide_v4.pdf',story)
