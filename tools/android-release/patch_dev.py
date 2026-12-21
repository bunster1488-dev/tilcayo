from pathlib import Path
import re, sys
root=Path(sys.argv[1])/'smali'/'y'
def one(t,a,b):
    if t.count(a)!=1: raise ValueError(('match count',t.count(a),a))
    return t.replace(a,b)
def method(t, sig, edit):
    x=t.index(sig)
    y=t.index('.end method',x)
    return t[:x]+edit(t[x:y])+t[y:]

sim=(root/'x1.smali').read_text()
def step(t):
    a='    iget v5, v0, Ly/x1;->z:F'
    b='    iput v5, v0, Ly/x1;->z:F'
    t=one(t,a,a+'\n    iget-object v6, v0, Ly/x1;->O:Ly/i;\n    if-nez v6, :tilcayo_antigrav_paused')
    t=one(t,b,b+'\n\n    :tilcayo_antigrav_paused')
    assert t.count('    iget v2, v0, Ly/x1;->z:F')==2
    t=t.replace('    iget v2, v0, Ly/x1;->z:F','    invoke-virtual {v0}, Ly/x1;->tilcayoEffectiveAntigravity()F\n    move-result v2')
    t=re.sub(r'(iput v9, v0, Ly/x1;->z:F)\n.*?(?=    goto :goto_[0-9a-f]+)',r'\1\n\n',t,flags=re.S)
    assert t.count('    iput v9, v0, Ly/x1;->z:F')==1
    return t
sim=method(sim,'.method public final w(F)V',step)
def use_effective(t):
    return re.sub(r'    iget (v\d+), v0, Ly/x1;->q:F(?![\s\S]{0,260}0x40400000)',lambda m:'    invoke-virtual {v0}, Ly/x1;->tilcayoEffectiveShield()F\n    move-result '+m[1],t)
# Collision checks may use linked protection, but pickup extension still reads independent shield.
sim=method(sim,'.method public final w(F)V',lambda t: use_effective(t.replace('    iget v5, v0, Ly/x1;->q:F','    # tilcayo_raw_shield_tick')).replace('    # tilcayo_raw_shield_tick','    iget v5, v0, Ly/x1;->q:F'))
sim=method(sim,'.method public final y(F)V',use_effective)
sim+='''
.method public final tilcayoEffectiveAntigravity()F
    .locals 1

    iget-object v0, p0, Ly/x1;->O:Ly/i;
    if-nez v0, :paused
    iget v0, p0, Ly/x1;->z:F
    return v0

    :paused
    const/4 v0, 0x0
    return v0
.end method

.method public final tilcayoEffectiveShield()F
    .locals 2

    invoke-virtual {p0}, Ly/x1;->tilcayoEffectiveAntigravity()F
    move-result v0
    iget v1, p0, Ly/x1;->q:F
    invoke-static {v0, v1}, Ljava/lang/Math;->max(FF)F
    move-result v0
    return v0
.end method
'''
(root/'x1.smali').write_text(sim)
view=(root/'D0.smali').read_text()
view=one(view,'    iget v0, v0, Ly/x1;->q:F','    invoke-virtual {v0}, Ly/x1;->tilcayoEffectiveShield()F\n    move-result v0')
view=one(view,'    iget v4, v14, Ly/x1;->z:F','    invoke-virtual {v14}, Ly/x1;->tilcayoEffectiveAntigravity()F\n    move-result v4')
# Keep the scene behind the death pop and delay the results overlay until it ends.
def ondraw(t):
    a='    invoke-virtual/range {p0 .. p1}, Ly/D0;->G(Landroid/graphics/Canvas;)V'
    b='    invoke-direct/range {p0 .. p1}, Ly/D0;->tilcayoDrawResult(Landroid/graphics/Canvas;)V'
    return one(t,a,b)
view=method(view,'.method public final onDraw(Landroid/graphics/Canvas;)V',ondraw)
def draw_world(t):
    a='    if-ne v0, v1, :cond_61'
    t=one(t,a,'''    if-eq v0, v1, :tilcayo_can_draw
    invoke-direct/range {p0 .. p0}, Ly/D0;->tilcayoDeathPlaying()Z
    move-result v0
    if-eqz v0, :cond_61

    :tilcayo_can_draw''')
    a='    if-nez v0, :cond_61\n\n    .line 3702'
    t=one(t,a,'''    if-nez v0, :cond_61

    invoke-direct {v11, v12}, Ly/D0;->tilcayoBeginDeathTransform(Landroid/graphics/Canvas;)V

    .line 3702''')
    t=one(t,'    if-gtz v0, :cond_56\n','''    if-gtz v0, :cond_56

    iget-object v0, v11, Ly/D0;->c0:Ly/x1;
    invoke-virtual {v0}, Ly/x1;->tilcayoEffectiveAntigravity()F
    move-result v0
    const/4 v1, 0x0
    cmpl-float v0, v0, v1
    if-gtz v0, :cond_56
''')
    # The following label is shared by the normal sprite path and pre-sprite skip path.
    return one(t,'    :cond_62\n','    :cond_62\n    invoke-direct {v11, v12}, Ly/D0;->tilcayoEndDeathTransform(Landroid/graphics/Canvas;)V\n')
view=method(view,'.method public final p0(Landroid/graphics/Canvas;)V',draw_world)
view=one(view,'# direct methods','.field private tilcayoDeathSave:I\n\n\n# direct methods')
view+='''
.method private final tilcayoDrawResult(Landroid/graphics/Canvas;)V
    .locals 1
    invoke-direct {p0}, Ly/D0;->tilcayoDeathPlaying()Z
    move-result v0
    if-nez v0, :done
    invoke-virtual {p0, p1}, Ly/D0;->G(Landroid/graphics/Canvas;)V
    :done
    return-void
.end method

.method private final tilcayoDeathPlaying()Z
    .locals 2
    iget-object v0, p0, Ly/D0;->I:Ly/x0;
    sget-object v1, Ly/x0;->d:Ly/x0;
    if-ne v0, v1, :no
    iget v0, p0, Ly/D0;->J:F
    const v1, 0x3eb851ec # 0.36
    cmpg-float v0, v0, v1
    if-gez v0, :no
    const/4 v0, 0x1
    return v0
    :no
    const/4 v0, 0x0
    return v0
.end method

.method private final tilcayoBeginDeathTransform(Landroid/graphics/Canvas;)V
    .locals 5
    invoke-direct {p0}, Ly/D0;->tilcayoDeathPlaying()Z
    move-result v0
    if-eqz v0, :done
    invoke-virtual {p1}, Landroid/graphics/Canvas;->save()I
    move-result v0
    iput v0, p0, Ly/D0;->tilcayoDeathSave:I
    invoke-direct {p0}, Ly/D0;->getPx()F
    move-result v1
    invoke-direct {p0}, Ly/D0;->getPy()F
    move-result v2
    iget v3, p0, Ly/D0;->J:F
    const v4, 0x3eb851ec # 0.36
    div-float/2addr v3, v4
    const/high16 v4, 0x42c80000 # 100
    mul-float v0, v3, v4
    invoke-virtual {p1, v0, v1, v2}, Landroid/graphics/Canvas;->rotate(FFF)V
    const v4, 0x3f6b851f # 0.92
    mul-float/2addr v3, v4
    const/high16 v4, 0x3f800000 # 1
    sub-float/2addr v4, v3
    invoke-virtual {p1, v4, v4, v1, v2}, Landroid/graphics/Canvas;->scale(FFFF)V
    :done
    return-void
.end method

.method private final tilcayoEndDeathTransform(Landroid/graphics/Canvas;)V
    .locals 2
    iget v0, p0, Ly/D0;->tilcayoDeathSave:I
    if-lez v0, :done
    const/4 v1, 0x0
    iput v1, p0, Ly/D0;->tilcayoDeathSave:I
    invoke-virtual {p1, v0}, Landroid/graphics/Canvas;->restoreToCount(I)V
    :done
    return-void
.end method
'''
(root/'D0.smali').write_text(view)
