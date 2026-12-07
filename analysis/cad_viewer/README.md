# Interactive CAD viewer

`site/index.html` is the page published as a claude.ai artifact: the impeller mesh, the simulated air paths
(animated, riding with the impeller) and the seven saw-cut sections with their profiles.

Rebuild the data (run from the repo root; needs `analysis/flowviz/art/work/flow_paths.npz` from `trace_flow.py`):

    python3 analysis/cad_viewer/build_data.py

That writes the `.bin` meshes, their `.b64.txt` copies (the files the page loads), `flow.json` and `cuts.json`
into `site/`. The `.bin` and `.b64.txt` files are git-ignored. To view locally, serve `site/` over HTTP.
