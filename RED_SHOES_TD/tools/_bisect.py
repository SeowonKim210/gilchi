# post 셰이더 단계별 확인 (개발용)
B = op('/project1/RED_SHOES')
R = B.par.Root.eval()
full = open(R + '/shaders/post_top.glsl', encoding='utf-8').read()
head, body = full.split('void main()')
lines = body.split('\n')
marks = ['vec3 col = s + bloom', 'col *= tint;', 'col = aces(col * 1.05);', 'col *= uFade.x;', 'col = col * (1.0 - hud.a) + hud.rgb;']
variants = []
for m in marks:
    out = []
    for l in lines:
        out.append(l)
        if m in l:
            out.append('\tfragColor = TDOutputSwizzle(vec4(col, 1.0)); return;')
            break
    out.append('}')
    variants.append(head + 'void main()' + '\n'.join(out))
B.store('bisect', variants)
B.store('bisect_i', 0)

def step():
    B = op('/project1/RED_SHOES')
    i = B.fetch('bisect_i')
    vs = B.fetch('bisect')
    if i > 0:
        B.op('post').save(B.par.Root.eval() + '/tools/snap/bisect_%d.png' % (i - 1))
        e = B.op('post').errors()
        open(B.par.Root.eval() + '/tools/snap/bisect_%d.txt' % (i - 1), 'w').write(str(e))
    if i < len(vs):
        B.op('post_pixel').text = vs[i]
        B.store('bisect_i', i + 1)
        run(step, delayFrames=8)
    else:
        B.op('post_pixel').text = open(B.par.Root.eval() + '/shaders/post_top.glsl', encoding='utf-8').read()
        print('bisect done')

run(step, delayFrames=1)
