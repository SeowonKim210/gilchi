# TD 2025 파라미터 이름 확인용 (개발용)
import td
p = op('/project1')
for o in list(p.children):
    try:
        if o.valid and (o.name.startswith('probe') or o.name.startswith('pp_')):
            o.destroy()
    except Exception:
        pass
types = ['glslMAT', 'glslTOP', 'textTOP', 'renderTOP', 'cameraCOMP', 'geometryCOMP', 'fileinSOP', 'moviefileinTOP',
         'serialDAT', 'videodeviceinTOP', 'audiofileinCHOP', 'audiodeviceoutCHOP', 'windowCOMP', 'keyboardinCHOP',
         'bloomTOP', 'compositeTOP', 'levelTOP', 'blurTOP', 'resolutionTOP', 'toptoCHOP', 'scriptTOP', 'nullTOP',
         'overTOP', 'executeDAT', 'baseCOMP', 'textDAT', 'monochromeTOP', 'thresholdTOP', 'cropTOP', 'analyzeTOP',
         'timerCHOP', 'mathCHOP', 'webclientDAT', 'cacheTOP', 'differenceTOP', 'flipTOP', 'transformTOP', 'audiomovieCHOP', 'constantCHOP']
out = []
for t in types:
    cls = getattr(td, t, None)
    if cls is None:
        out.append('### %s MISSING' % t)
        continue
    try:
        o = p.create(cls, 'pp_' + t)
    except Exception as e:
        out.append('### %s CREATE FAIL %r' % (t, e))
        continue
    names = [pp.name for pp in o.pars()]
    out.append('### %s (%d)\n%s' % (t, len(names), ' '.join(names)))
    o.destroy()
c = p.create(cameraCOMP, 'pp_cam')
try:
    m = tdu.Matrix()
    m.lookat(tdu.Position(0, 0, 0), tdu.Position(0, 1, 0), tdu.Vector(0, 0, 1))
    out.append('lookat ok ' + str(m))
except Exception as e:
    out.append('lookat FAIL %r' % e)
try:
    c.setTransform(tdu.Matrix())
    out.append('setTransform ok')
except Exception as e:
    out.append('setTransform FAIL %r' % e)
try:
    out.append('serial ports: ' + str([r for r in td.op('/').__class__.__name__]))
except Exception:
    pass
c.destroy()
for n in ['probe_file', 'probe_dat', 'probe_glsl', 'probe_glsl_vertex', 'probe_glsl_pixel', 'probe_scr', 'probe_scr_callbacks']:
    o = p.op(n)
    try:
        if o and o.valid:
            o.destroy()
    except Exception:
        pass
open(r'C:/Users/sw321/Desktop/RED_SHOES_TD/tools/_probe2_out.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('probe2 done', len(out))
