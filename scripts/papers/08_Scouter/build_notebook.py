"""Build notebooks/08_Scouter.ipynb from nb_source.py (percent format). Run with rba-jupyter python."""
import re, sys, nbformat
src = open(sys.argv[1]).read(); out = sys.argv[2]
cells = []
for block in re.split(r'^# %%', src, flags=re.M)[1:]:
    head, _, body = block.partition('\n')
    if head.strip().startswith('[markdown]'):
        md = '\n'.join(l[2:] if l.startswith('# ') else ('' if l.strip() == '#' else l) for l in body.strip('\n').split('\n'))
        cells.append(nbformat.v4.new_markdown_cell(md))
    else:
        cells.append(nbformat.v4.new_code_cell(body.strip('\n')))
nb = nbformat.v4.new_notebook(cells=cells)
nb.metadata['kernelspec'] = {'name': 'rba-scouter', 'display_name': 'rba-scouter', 'language': 'python'}
nbformat.write(nb, out); print(len(cells), 'cells ->', out)
