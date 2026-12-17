# probe TD capabilities: OBJ import (uvw), GLSL MAT compile, Script TOP numpy
import os
root = r'C:/Users/sw321/Desktop/RED_SHOES_TD/tools'
p = op('/project1')
for n in ['probe_file','probe_dat','probe_glsl','probe_info','probe_scr']:
    o = p.op(n)
    if o: o.destroy()
f = p.create(fileinSOP, 'probe_file'); f.par.file = root + '/_probe.obj'; f.nodeX = 0; f.nodeY = -600
d = p.create(soptoDAT, 'probe_dat'); d.par.sop = f.path; d.par.extract = 'vertices'; d.nodeX = 200; d.nodeY = -600
out = []
out.append('prims=%d pts=%d' % (f.numPrims, f.numPoints))
try:
    out.append('primtypes=' + ','.join(type(pr).__name__ + str(len(pr)) for pr in f.prims))
except Exception as e:
    out.append('primerr %r' % e)
try:
    out.append('vattrs=' + ','.join(a.name + str(a.size) for a in f.vertexAttribs))
    out.append('pattrs=' + ','.join(a.name + str(a.size) for a in f.pointAttribs))
    out.append('uv0=' + str(tuple(f.prims[0][0].uv)))
except Exception as e:
    out.append('attrerr %r' % e)
out.append('dat rows=%d' % d.numRows)
out.append(' | '.join(str(c.val) for c in d.row(0)) if d.numRows else '')
out.append(' | '.join(str(c.val) for c in d.row(1)) if d.numRows > 1 else '')
g = p.create(glslMAT, 'probe_glsl'); g.nodeX = 400; g.nodeY = -600
out.append('glsl vdat=' + str(g.par.vdat.val) + ' pdat=' + str(g.par.pdat.val))
s = p.create(scriptTOP, 'probe_scr'); s.nodeX = 600; s.nodeY = -600
out.append('scriptTOP callbacks=' + str(s.par.callbacks.val))
open(root + '/_probe_out.txt', 'w').write('\n'.join(out))
print('\n'.join(out))
