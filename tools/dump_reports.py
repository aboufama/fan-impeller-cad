#!/usr/bin/env python3
"""Copy every finished agent's structured report out of the Workflow journals into reports/ (so they survive the session)."""
import json, glob, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = '/root/.claude/projects/-home-user/9a8d36d3-71bf-50dc-a5eb-a0b93a9dc828/subagents/workflows'
OUT = os.path.join(ROOT, 'reports')


def main():
    if not os.path.isdir(BASE):
        return
    os.makedirs(OUT, exist_ok=True)
    n = 0
    for j in sorted(glob.glob(BASE + '/wf_*/journal.jsonl'), key=os.path.getmtime):
        if 'wf_d5513908' in j:      # obsolete first run (5-blade brief)
            continue
        labels = {}
        for l in open(j):
            try:
                d = json.loads(l)
            except Exception:
                continue
            if d.get('type') == 'started':
                labels[d.get('agentId')] = d.get('label')
            elif d.get('type') == 'result' and d.get('agentId') in labels:
                name = re.sub(r'[^A-Za-z0-9_.+-]+', '_', labels[d['agentId']])
                p = os.path.join(OUT, name + '.json')
                txt = json.dumps({'label': labels[d['agentId']], 'report': d.get('result')}, indent=1)
                if not os.path.exists(p) or open(p).read() != txt:
                    open(p, 'w').write(txt)
                n += 1
    print(n, 'agent reports in reports/')


if __name__ == '__main__':
    main()
