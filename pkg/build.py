"""Builds NewtonGo.pkg with tntk, without NTK.  See README.md.

    python3 pkg/build.py /path/to/tntk "/path/to/folder holding the Newton 2.1 platform file"

tntk has no DefConst, so this makes each constant a build-time global and also
a slot of the application view, where the methods find it by inheritance.  It
also joins split strings and rewrites the escapes tntk gets wrong.
"""
import os, re, subprocess, sys, tempfile, shutil, struct
from PIL import Image
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
tntk, platform = sys.argv[1:3]
src = open(root + '/GoGame.ns').read()
names = re.findall(r"^DefConst\('(\w+)", src, re.M)

def chop(t):                                        # tntk's parser needs short lines
    return ' &\n'.join('"%s"' % t[i:i + 80] for i in range(0, len(t), 80))
STR = r'"(?:[^"\\]|\\.)*"'
def fixstr(m):
    t = ''.join(x[1:-1] for x in re.findall(STR, m.group()))
    t = t.replace('\\n', '\\r')                     # a Newton line ends with CR
    t = re.sub(r'\\u([0-9A-F]*)(\\u|$)', lambda u: ''.join(
        {13: '\\r', 10: '\\n'}[int(u.group(1)[i:i + 4], 16)] for i in range(0, len(u.group(1)), 4)), t)
    return chop(t) if len(t) > 400 else '"' + t + '"'
src = '\n'.join(l if l.lstrip().startswith('//') else re.sub(r'(' + STR + r')|//.*', lambda m: m.group(1) or '', l) for l in src.split('\n'))
src = re.sub(r'^\s*//.*\n', '', src, flags=re.M)
src = re.sub(STR + r'(?:\s*' + STR + ')*', fixstr, src)

# things NTK takes from its platform file that tntk doesn't: RelBounds becomes a
# method of the application view, and protoCheckBox its system pointer number
src = src.replace('RelBounds(', ':GoRelBounds('); src = re.sub('protoCheckBox', '@164', src, flags=re.I)

def bits(im):
    im = im.convert('1'); d = struct.pack('>IHHhhhh', 0, 4, 0, 0, 0, 32, 32)
    for y in range(32): d += struct.pack('>I', sum(1 << (31 - x) for x in range(32) if im.getpixel((x, y)) == 0))
    return 'MakeBinaryFromHex(%s, \'bits)' % chop(d.hex().upper())
icon = Image.open(root + '/icon/NewtonGo-icon.png')

out = "DefGlobalFn('DefConst, func(s, v) DefGlobalVar(s, v));\nDefGlobalFn('vfPen, func(n) n * 256);\nDefConst('kAppSymbol, '|Go:fstltna|);\n" + src
slots = [n for n in names if n != 'kGoBase'] + ['kAppSymbol']
out += '\nlocal form := Clone(kGoBase);\n' + ''.join('form.%s := %s;\n' % (n, n) for n in slots)
out += 'form.GoRelBounds := func(l, t, w, h) {left: l, top: t, right: l + w, bottom: t + h};\n'
# functions made at build time remember the build script's variables; drop that
out += '''DefGlobalFn('Detach, func(x) begin
  if IsFunction(x) then begin
    if x.argFrame then begin
      x.argFrame._nextArgFrame := nil; x.argFrame._parent := nil; x.argFrame._implementor := nil;
    end;
  end
  else if IsFrame(x) or IsArray(x) then foreach v in x do Detach(v);
end);
Detach(form);
'''
out += "{app: kAppSymbol, text: \"Go\", theForm: form,\n icon: {bits: %s, mask: %s, bounds: {left: 0, top: 0, right: 32, bottom: 32}}}\n" % (
    bits(icon), bits(Image.new('1', (32, 32), 0)))
with tempfile.TemporaryDirectory() as t:
    open(t + '/main.newt', 'w').write(out)
    open(t + '/NewtonGo.nprj', 'w').write(
        '{parts: [{main: "main.newt", files: []}], name: "Go:fstltna", copyright: "(C) 2026 Marisa Giancarla", platform: "Newton 2.1"}\n')
    r = subprocess.run([os.path.abspath(tntk), '-c', '-P', platform, t + '/NewtonGo.nprj'], capture_output=True)
    log = (r.stdout + r.stderr).decode('latin-1')
    if r.returncode or 'xception' in r.stderr.decode('latin-1') or b'rror' in r.stderr or not os.path.exists(t + '/NewtonGo.pkg'):
        sys.exit(r.stderr.decode('latin-1') + log[-1500:])
    if '-v' in sys.argv: print(log)
    # an unpatched tntk produces functions that unbalance the Newton's stack
    if subprocess.run([sys.executable, here + '/pkgcheck.py', t + '/NewtonGo.pkg']).returncode:
        sys.exit('Not saved. Has newt0-fixes.patch been applied to tntk?')
    shutil.copy(t + '/NewtonGo.pkg', root + '/NewtonGo.pkg')
print('NewtonGo.pkg', os.path.getsize(root + '/NewtonGo.pkg'), 'bytes')
