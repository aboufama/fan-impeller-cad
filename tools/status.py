#!/usr/bin/env python3
"""Write STATUS.md: which stage outputs exist on disk (the signal that a stage finished)."""
import os, time, json, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGES = [
    ('Photo 01 metrology', ['work/scene01/scene.json', 'work/scene01/mask_fan.png', 'work/scene01/ruler.json']),
    ('Photo 02 metrology', ['work/scene02/scene.json', 'work/scene02/mask_fan.png']),
    ('Photo 05 metrology', ['work/scene05/scene.json', 'work/scene05/mask_fan.png']),
    ('Photo 01 verification', ['work/scene01/verify_report.json']),
    ('Photo 02 verification', ['work/scene02/verify_report.json']),
    ('Photo 05 verification', ['work/scene05/verify_report.json']),
    ('Video views', ['work/video/video_views.json', 'work/video/video_notes.json']),
] + [(f'Strip profile photo {n}', [f'work/profiles/p{n}.json']) for n in ('03', '04', '06', '07', '08', '09', '10', '11', '12', '13')] + [
    ('Sections reconciled', ['work/profiles/sections.json']),
    ('Hub profile (joint 3-photo fit)', ['work/hub/hub_profile.json']),
    ('Blade planform', ['work/planform/planform.json']),
    ('Interior edges photo 01', ['work/edges01/edges.json']),
    ('Interior edges photo 02', ['work/edges02/edges.json']),
    ('Interior edges photo 05', ['work/edges05/edges.json']),
    ('Harness built', ['harness/fanview.py', 'harness/score.py', 'harness/README.md', 'harness/baseline/score/score.json']),
    ('Harness adversarially tested', ['harness/tests']),
    ('Geometry kernel built', ['model/fanmodel.py', 'model/cad.py', 'model/README.md', 'model/default/params.json']),
    ('Geometry kernel adversarially tested', ['model/tests/review_*']),
    ('Master spec', ['measurements.json', 'MEASUREMENTS.md']),
    ('Fit A (measurement-first)', ['fit/A/params.json', 'fit/A/fit_report.json']),
    ('Fit B (image-first)', ['fit/B/params.json', 'fit/B/fit_report.json']),
] + [(f'Review round {r}', [f'review/r{r}/findings_*.json']) for r in (1, 2, 3)] + [
    (f'Fix round {r}', [f'fit/r{r}/params.json', f'review/r{r}/fix_report.json']) for r in (1, 2, 3)] + [
    ('Final CAD', ['deliverables/fan.step', 'deliverables/fan.stl']),
    ('Process clip', ['deliverables/process.mp4']),
]


def main():
    rows = []
    for name, pats in STAGES:
        have = [bool(glob.glob(os.path.join(ROOT, p))) for p in pats]
        state = 'done' if all(have) else ('partial' if any(have) else 'not started / in progress')
        missing = ', '.join(p for p, h in zip(pats, have) if not h)
        rows.append(f'| {name} | {state} | {missing} |')
    notes = ''
    np_ = os.path.join(ROOT, 'tools', 'status_notes.md')
    if os.path.exists(np_):
        notes = open(np_).read()
    txt = ('# Stage status\n\nGenerated ' + time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()) +
           ' by `tools/status.py` from the files on disk. "partial" or "in progress" stages may have had an agent '
           'running when this was written; re-run the stage if its deliverable never appeared (see HANDOFF.md §6).\n\n'
           '| Stage | State | Missing deliverables |\n|---|---|---|\n' + '\n'.join(rows) + '\n\n' + notes)
    open(os.path.join(ROOT, 'STATUS.md'), 'w').write(txt)
    print(txt[:200].splitlines()[0], '-', sum('| done |' in r for r in rows), 'of', len(rows), 'stages done')


if __name__ == '__main__':
    try:
        import dump_reports
        dump_reports.main()
    except Exception as e:
        print('dump_reports failed:', e)
    main()
