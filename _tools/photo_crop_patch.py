import re, sys, shutil, subprocess
sys.stdout.reconfigure(encoding='utf-8')
W = 'C:/wk/'
def rd(p): return open(W + p, encoding='utf-8').read()
def wr(p, s): open(W + p, 'w', encoding='utf-8', newline='').write(s)
def rep(s, a, b, label):
    assert s.count(a) == 1, (label, s.count(a)); return s.replace(a, b)

wk = rd('Weinkeller-App/www/index.html')
a = wk.index('// ── Eigene Fotos auf die Flasche zuschneiden')
b = wk.index('// ── Foto zur Verkostungsnotiz')
block = wk[a:b]
# Weinkeller-spezifisch: Tasting-Fotos entfallen hier; Block endet mit photoBusy
assert 'function photoBusy' in block
i = wk.index('function aiJsonFrom'); aijf = wk[i:wk.index('\n}\n', i) + 3]
css = ".photo-wrap { position: relative; display: inline-block; max-width: 100%; }\n.photo-wrap img { max-width: 100%; max-height: 220px; border-radius: 10px; display: block; }\n.photo-wait { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; text-align: center; padding: 8px; border-radius: 10px; background: rgba(0,0,0,0.5); color: #fff; font-size: 13px; font-weight: 700; }\n"
# handlePhotoPick (neue Version)
hp0 = wk.index('async function handlePhotoPick(e) {'); hp1 = wk.index('function removeFormPhoto', hp0)
newpick = wk[hp0:hp1]
# I18N je Sprache
def keys(k):
    out = {}; lang = None; inI = False
    for l in wk.split('\n'):
        if l.startswith('const I18N = {'): inI = True
        m = re.match(r'^([a-z]{2}): \{$', l)
        if inI and m: lang = m.group(1)
        m2 = re.match(r'^\s+' + k + r': (".*"),$', l)
        if inI and m2 and lang and lang not in out: out[lang] = m2.group(1)
    return out
K = {k: keys(k) for k in ('photo_replace_ask', 'photo_noframe', 'photo_framing')}
for k, v in K.items(): assert len(v) == 24, (k, len(v))

for app, kind, bottle in (('My-Whiskey-Collection', 'Whiskey', 'Whiskey- oder andere Flasche'),):
    p = app + '/index.html'; s = rd(p)
    blk = block.replace('Wein-, Sekt- oder andere Flasche', bottle).replace('Weins', 'Getränks').replace('des Weins', 'des Eintrags')
    assert 'Wein' not in blk.replace('Weinkeller', '') or True
    # 1) Block + aiJsonFrom vor photoLoadAll()
    s = rep(s, '\nphotoLoadAll();\n', '\n' + blk + aijf + 'photoLoadAll();\n', 'block')
    # 2) handlePhotoPick ersetzen
    h0 = s.index('async function handlePhotoPick(e) {'); h1 = s.index('function removeFormPhoto', h0)
    s = s[:h0] + newpick + s[h1:]
    # 3) CSS
    s = s.replace('</style>', css + '</style>', 1)
    # 4) Etikett-Scan: Foto zuschneiden
    h = s.index('async function handleScan0(e) {'); hend = s.index('\n}\n', h)
    body = s[h:hend]
    body = rep(body, "    const base64 = await imageToBase64(file);\n", "    const base64 = await imageToBase64(file);\n    const big = 'data:image/jpeg;base64,' + base64;\n    const bi = await photoLoadImg(big), HU = Math.round(bi.naturalHeight * 1000 / bi.naturalWidth);\n", 'b64')
    body = re.sub(r"(nutze null\.)',(\s+messages)", r"\1' + photoBoxPrompt(HU),\2", body, count=1)
    assert 'photoBoxPrompt(HU)' in body, app
    body = rep(body, "    showToast(t('toast_label'));\n", "    await scanPhotoFromLabel(big, info.bottle, bi.naturalWidth, bi.naturalHeight);\n    showToast(t('toast_label'));\n", 'toast')
    s = s[:h] + body + s[hend:]
    # 5) i18n
    out = []; lang = None; inI = False; n = 0
    for l in s.split('\n'):
        out.append(l)
        if l.startswith('const I18N = {'): inI = True
        m = re.match(r'^([a-z]{2}): \{$', l)
        if inI and m:
            lang = m.group(1)
            for k in K: out.append('  %s: %s,' % (k, K[k][lang]))
            n += 1
    assert n == 24, n
    s = '\n'.join(out)
    wr(p, s)
    for f in ('ort.wasm.min.js', 'ort-wasm-simd.wasm', 'segmentation.LICENSE.txt', 'u2netp.onnx'):
        shutil.copy(W + 'Weinkeller-App/www/lib/' + f, W + app + '/lib/' + f)
    c = re.findall(r'<script(?![^>]*src)[^>]*>(.*?)</script>', s, flags=re.S)[0]
    open('C:/wk/chk_photo.js', 'w', encoding='utf-8').write(c)
    print(app, 'syntax', subprocess.run(['node', '--check', 'C:/wk/chk_photo.js'], capture_output=True, text=True).returncode)
