#!/usr/bin/env python3
"""One-page airflow report.

    python3 analysis/onepage/build.py        # template.html + impeller.jpg -> deliverables/AIRFLOW_onepage.html
    node analysis/onepage/print.js           # that page -> deliverables/AIRFLOW_onepage.pdf (needs Playwright with Chromium)

template.html is the page without <html>/<head>/<body>; its numbers are typed in from deliverables/AIRFLOW.md
(analysis/airflow_summary.json).  impeller.jpg is a crop of deliverables/renders/iso_top.png."""
import base64, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
img = base64.b64encode(open(os.path.join(HERE, "impeller.jpg"), "rb").read()).decode()
page = open(os.path.join(HERE, "template.html")).read().replace("{{IMG}}", img)
head = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<style>body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style>\n</head>\n<body>\n')
out = os.path.join(ROOT, "deliverables", "AIRFLOW_onepage.html")
open(out, "w").write(head + page + "</body>\n</html>\n")
print("wrote", os.path.relpath(out, ROOT))
if os.environ.get("ONEPAGE_FRAGMENT"):                     # the page alone, as published
    open(os.environ["ONEPAGE_FRAGMENT"], "w").write(page)
