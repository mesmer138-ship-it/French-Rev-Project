# Clean Le Moniteur pages: HTML -> plain text
# Input: a folder of saved Le Moniteur .html pages (one page per file), SRC below.
# Output: one cleaned .txt file per page in DST, with the site's header up to the
# "recognition rate ...%" line removed and broken characters repaired (ftfy).
# Next step: the extraction script reads the .txt files.
import ftfy, glob, os, re
from bs4 import BeautifulSoup

SRC = os.path.expanduser("~/Downloads/le moniteur dataset")
DST = os.path.expanduser("~/Downloads/moniteur_clean")
os.makedirs(DST, exist_ok=True)

HEADER_END = re.compile(r"(recognition rate for this document is"
                        r"|taux de reconnaissance estimé pour ce document est de)\s*\d+\s*%\.?"
                       )
for path in sorted(glob.glob(os.path.join(SRC, "*.html"))):
  with open(path, encoding="utf-8", errors="replace") as f:
    html = f.read()
  text = BeautifulSoup(html, "html.parser").get_text(" ")
  text = re.sub(r"\s+", " ", text)
  m = HEADER_END.search(text)
  if m:
    text = text[m.end():]
  text = ftfy.fix_text(text).strip()
  name = os.path.splitext(os.path.basename(path))[0] + ".txt"
  with open(os.path.join(DST, name), "w", encoding="utf-8") as f:
    f.write(text)
print("done:", len(os.listdir(DST)),"files")

