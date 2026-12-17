# RED SHOES · 이동 동선 잔상(피드백) 레이어를 TouchDesigner 네트워크에 추가
# render_paths → path_feedback(GLSL, 입력1 = path_feedback_loop) → scene 의 두 번째 입력
ROOT = r'C:/Users/sw321/Desktop/RED_SHOES_TD'
B = op('/project1/RED_SHOES')

def _menu(par, *cands):
    for c in cands:
        if c in par.menuNames:
            par.val = c
            return True
    for c in cands:
        for i, lab in enumerate(par.menuLabels):
            if c.lower() in lab.lower():
                par.val = par.menuNames[i]
                return True
    return False

rp = B.op('render_paths')
fd = B.op('path_feedback_pixel') or B.create(textDAT, 'path_feedback_pixel')
fd.nodeX, fd.nodeY = 300, -150
fd.text = open(ROOT + '/shaders/feedback_top.glsl', encoding='utf-8').read()
fg = B.op('path_feedback') or B.create(glslTOP, 'path_feedback')
fg.nodeX, fg.nodeY = 450, 0
fl = B.op('path_feedback_loop') or B.create(feedbackTOP, 'path_feedback_loop')
fl.nodeX, fl.nodeY = 300, 0
fl.inputConnectors[0].connect(rp)
fl.par.top = fg
fg.par.pixeldat = fd
fg.inputConnectors[0].connect(rp)
fg.inputConnectors[1].connect(fl)
_menu(fg.par.format, 'rgba16float', '16-bit float (rgba)', '16-bit float')
fg.seq.vec.numBlocks = 2
fg.par.vec0name = 'uFeedback'
fg.par.vec0valuex, fg.par.vec0valuey, fg.par.vec0valuew = 0.85, 0.002, 1.0
fg.par.vec1name = 'uFbTint'
fg.par.vec1valuex, fg.par.vec1valuey, fg.par.vec1valuez, fg.par.vec1valuew = 0.38, 0.40, 0.384, 0.035
sc = B.op('scene')
sc.inputConnectors[1].connect(fg)
print('FEEDBACK OK', fg.errors(), fl.errors())
