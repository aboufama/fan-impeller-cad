#!/usr/bin/env python3
"""Emit one line per finished workflow agent (label + first words of its summary)."""
import json, glob, time, sys, os
base = '/root/.claude/projects/-home-user/9a8d36d3-71bf-50dc-a5eb-a0b93a9dc828/subagents/workflows'
seen_file = '/home/user/fan-cad/workflows/.watch_seen'
seen = set(open(seen_file).read().split()) if os.path.exists(seen_file) else set()
t0 = time.time()
while time.time() - t0 < float(sys.argv[1]) if len(sys.argv) > 1 else 1700:
    for j in glob.glob(base + '/wf_*/journal.jsonl'):
        labels = {}
        try:
            lines = open(j).read().splitlines()
        except Exception:
            continue
        for l in lines:
            try:
                d = json.loads(l)
            except Exception:
                continue
            if d.get('type') == 'started':
                labels[d.get('agentId')] = d.get('label')
            elif d.get('type') in ('result', 'error', 'failed'):
                key = d.get('agentId', '') + ':' + d.get('type')
                if key in seen:
                    continue
                seen.add(key)
                open(seen_file, 'a').write(key + '\n')
                r = d.get('result')
                summ = (r.get('summary', '') if isinstance(r, dict) else str(r))[:160].replace('\n', ' ')
                print(f"{d['type'].upper()} {labels.get(d.get('agentId'), '?')} :: {summ}", flush=True)
    time.sleep(15)
