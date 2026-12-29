"""Reads a Newton package byte by byte and runs its compiled NewtonScript, so
the same tests can be played against NewtonGo.pkg itself."""
import struct
import nscript
from nscript import *

MP = {218: 'protostatictext', 226: 'prototextbutton', 166: 'protoclosebox', 478: 'protoinfobutton',
      180: 'protofloatngo', 164: 'protocheckbox', 189: 'protolabelinputline', 383: 'protobasicendpoint'}

class Code(Func):
    def __init__(s, f): s.f = f; s.rcv = (None, None)

class Package:
    def __init__(s, path, g):
        s.b, s.g, s.seen, s.strings, s.count = open(path, 'rb').read(), g, {}, [], 0
        b = s.b
        assert b[:8] == b'package0', b[:8]
        s.size, parts = struct.unpack('>I', b[28:32])[0], struct.unpack('>I', b[48:52])[0]
        dirsize = struct.unpack('>I', b[44:48])[0] if 0 else None
        u16 = lambda o: struct.unpack('>H', b[o:o + 2])[0]
        s.version = struct.unpack('>I', b[16:20])[0]
        hdr = struct.unpack('>I', b[44:48])[0]; nparts = struct.unpack('>I', b[48:52])[0]
        assert s.size == len(b), ('length in header', s.size, len(b)); assert nparts == 1
        var = 52 + 32 * nparts; o, l = u16(24), u16(26); s.name = b[var + o:var + o + l].decode('utf-16be').rstrip('\0')
        off, size, size2, kind, _, flags = struct.unpack('>IIIIII', b[52:76])
        assert size == size2 == len(b) - hdr - off and b[64:68] == b'form', (size, size2, len(b), hdr, off)
        top = s.ref(struct.unpack('>I', b[hdr + 12:hdr + 16])[0])       # a one-slot array holding the part frame
        s.part = top
    def ref(s, r):
        if r & 3 == 0: v = r >> 2; return v - (1 << 30) if v >> 29 else v
        if r & 3 == 1: return s.obj(r - 1)
        if r & 3 == 3:
            n = r >> 2; return s.g[MP[n]] if n in MP else ('magic', n)
        if r == 2: return None
        if r == 0x1a: return True
        if r & 15 == 6: return Char(chr(r >> 4))
        if r in (0x32, 0x132): return ('fn', r)
        if r == 0xfff2: return None
        raise NSError('odd reference %x' % r)
    def obj(s, o):
        if o in s.seen: return s.seen[o]
        assert o % 8 == 0 and o + 12 <= len(s.b), hex(o)
        h, _, c = struct.unpack('>III', s.b[o:o + 12]); size, fl = h >> 8, h & 3; s.count += 1
        assert h & 0x40 and o + size <= len(s.b), hex(o)
        data = s.b[o + 12:o + size]
        words = lambda: struct.unpack('>%dI' % (len(data) // 4), data)
        if fl == 0:
            if c == 0x55552:
                n = data[4:].split(b'\0')[0].decode('latin1'); v = sym(n)
                hs = sum(ord(x.upper()) for x in n) * 0x9E3779B9 & 0xffffffff
                assert hs == struct.unpack('>I', data[:4])[0], ('symbol hash', n)
            else:
                k = s.ref(c)
                if k == 'string':
                    v = data.decode('utf-16be'); assert v.endswith('\0') and '\0' not in v[:-1], v; v = v[:-1]; s.strings.append(v)
                elif k == 'real': v = struct.unpack('>d', data)[0]
                else: v = data
            s.seen[o] = v; return v
        if fl == 1:
            v = s.seen[o] = Arr(); v.extend(s.ref(x) for x in words()); v.ro = True; return v
        v = s.seen[o] = Frame(); v.ro = True
        keys = s.map(c - 1); assert len(keys) == len(words()), hex(o)
        for k, x in zip(keys, words()): v[k] = s.ref(x)
        cl = v.get(sym('class'))
        if cl == ('fn', 0x32) or cl == 'codeblock': v = s.seen[o] = Code(v)
        return v
    def map(s, o):
        h, _, c = struct.unpack('>III', s.b[o:o + 12]); w = struct.unpack('>%dI' % ((h >> 8) // 4 - 3), s.b[o + 12:o + (h >> 8)])
        return (s.map(w[0] - 1) if w[0] != 2 else []) + [s.ref(x) for x in w[1:]]

FREQ = ['+', '-', 'aref', 'setaref', '=', 'not', '<>', '*', '/', 'div', '<', '>', '>=', '<=', 'band', 'bor', 'bnot', 'newiter',
        'length', 'clone', 'setclass', 'addarrayslot', 'stringer', 'haspath', 'classof']
NEXT, PAR, IMPL = sym('_nextargframe'), PA, sym('_implementor')

class VM(Interp):
    def mp(s, b):
        assert b & 3 == 3, 'odd constant %x' % b
        return s.protos[MP[b >> 2]]
    def call(s, fn, args, rcv=None, impl=None):
        if not isinstance(fn, Code): return super().call(fn, args, rcv, impl)
        f = fn.f; n = f[sym('numargs')]; nargs, nloc = n & 0xffff, n >> 16
        if len(args) != nargs: raise NSError('wrong number of arguments: wants %d given %d' % (nargs, len(args)))
        # Two kinds of function, as on the Newton.  In a 'CodeBlock every variable
        # is in the argument frame.  In a 2.x function (class 0x32) variables live
        # on the stack, and the frame has only those that find-var must see.
        cb = f[sym('class')] == 'codeblock'
        L = Frame(f[sym('argframe')] or fast(0)); names = list(L)
        assert names[:3] == ['_nextargframe', '_parent', '_implementor'], names
        if cb:
            assert nloc == 0
            for k, a in zip(names[3:], args): L[k] = a
            V = None
        else: V = [None] * 3 + list(args) + [None] * nloc
        if rcv is not None: L[PAR], L[IMPL] = rcv, impl
        else: rcv, impl = L[PAR], L[IMPL]
        code, lit, pc, st, hand = f[sym('instructions')], f[sym('literals')], 0, [], []
        while 1:
            s.steps += 1
            op = code[pc]; pc += 1; a, b = op >> 3, op & 7
            if b == 7: b = code[pc] << 8 | code[pc + 1]; pc += 2
            try:
                if a == 0:
                    if b == 0: st.pop()
                    elif b == 1: st.append(st[-1])
                    elif b == 2: return st[-1]
                    elif b == 3: st.append(rcv)
                    elif b == 4:
                        g = Frame(st.pop().f)
                        if g[sym('argframe')] is None: s.noframe = getattr(s, 'noframe', 0) + 1
                        af = Frame(g[sym('argframe')] or fast(0)); af[NEXT], af[PAR], af[IMPL] = L, rcv, impl
                        g[sym('argframe')] = af; st.append(Code(g))
                    elif b == 5: st.pop().step()
                    elif b == 6: st.append(b2(st.pop().done()))
                    elif b == 7: hand.pop()
                    else: raise AssertionError('opcode')
                elif a == 3: st.append(lit[b])
                elif a == 4:
                    st.append((b >> 2) - (0x4000 if b & 0x8000 else 0) if b & 3 == 0 else None if b == 2 else True if b == 0x1a else Char(chr(b >> 4)) if b & 15 == 6 else s.mp(b))
                elif a == 5:
                    n = st.pop(); ar = pop(st, b)
                    if n not in s.fn: raise NSError('undefined global function: %s' % n)
                    st.append(s.fn[n](*ar))
                elif a == 6: fn2 = st.pop(); st.append(s.call(fn2, pop(st, b)))
                elif a in (7, 8): n = st.pop(); r = st.pop(); st.append(s.send(r, n, pop(st, b), a == 8))
                elif a in (9, 10):
                    n = st.pop(); ar = pop(st, b); p = impl.get(P) if impl else None
                    while p is not None and n not in p: p = p.get(P)
                    if p is None:
                        if a == 9: raise NSError('no inherited ' + n)
                        st.append(None)
                    else: st.append(p[n](rcv, *ar) if callable(p[n]) else s.call(p[n], ar, rcv, p))
                elif a == 11: pc = b
                elif a == 12: pc = b if st.pop() is not None else pc
                elif a == 13: pc = b if st.pop() is None else pc
                elif a == 14: st.append(s.find(L, rcv, lit[b]))
                elif a == 15: st.append(L[names[b]] if cb else V[b])
                elif a == 16:
                    m = st.pop(); v = Frame(); vals = pop(st, b)
                    for i, k in enumerate(m[1:]): v[k] = vals[i] if i < b else None
                    st.append(v)
                elif a == 17:
                    c = st.pop(); st.append(Arr(pop(st, b)))
                elif a == 18:
                    k = st.pop(); o = st.pop()
                    if o is None and b: raise NSError('path failed')
                    st.append(None if o is None else s.get(o, k))
                elif a == 19:
                    v = st.pop(); k = st.pop(); s.put(st.pop(), k, v)
                    if b: st.append(v)
                elif a == 20:
                    if cb: L[names[b]] = st.pop()
                    else: V[b] = st.pop()
                elif a == 21:
                    n, v, q = lit[b], st.pop(), L
                    while q is not None and n not in q: q = q.get(NEXT)
                    if q is not None: q[n] = v
                    else:
                        lvl, p = s.lookup(rcv, n, True)
                        if p is None: raise NSError('assignment to undeclared variable: ' + n)
                        s.put(lvl, n, v)
                elif a == 22:
                    if cb: L[names[b]] += st[-1]; st.append(L[names[b]])
                    else: V[b] += st[-1]; st.append(V[b])
                elif a == 23:
                    lim = st.pop(); i = st.pop(); inc = st.pop()
                    if not all(type(x) is int for x in (lim, i, inc)): raise NSError('for loop needs integers')
                    if (inc > 0 and i <= lim) or (inc < 0 and i >= lim): pc = b
                elif a == 24: s.freq(FREQ[b], st)
                elif a == 25:
                    prs = [(st.pop(), st.pop()) for _ in range(b)]; hand.append((prs, len(st)))
                else: raise AssertionError('opcode %d' % a)
            except (NSError, TypeError, IndexError, AttributeError) as x:
                if not hand: raise
                s.errors = getattr(s, 'errors', []) + [str(x)]
                prs, d = hand[-1]; del st[d:]; pc = prs[0][0]
    def find(s, L, rcv, n):
        q = L
        while q is not None:
            if n in q: return q[n]
            q = q.get(NEXT)
        if rcv is not None:
            _, p = s.lookup(rcv, n, True)
            if p is not None: return p[n]
        raise NSError('undefined variable: ' + n)
    def freq(s, o, st):
        B = lambda op, a, b: s.x_bin((0, op, ('lit', a), ('lit', b)), None, None)
        if o in ('not', 'length', 'clone', 'stringer', 'classof', 'bnot'):
            x = st.pop()
            r = b2(x is None) if o == 'not' else len(x) if o == 'length' else ''.join(txt(i) for i in x) if o == 'stringer' else s.fn['clone'](x)
        elif o == 'newiter': st.pop(); r = Iter(st.pop())
        elif o == 'setaref':
            v = st.pop(); i = st.pop(); x = st.pop()
            if not isinstance(x, Arr) or x.ro or type(i) is not int or not 0 <= i < len(x): raise NSError('bad array store %r [%r]' % (x, i))
            x[i] = r = v
        else:
            y = st.pop(); x = st.pop()
            if o == 'aref': r = x[y] if isinstance(x, Iter) else s.x_idx((0, ('lit', x), ('lit', y)), None, None)
            elif o == 'addarrayslot': r = s.fn['addarrayslot'](x, y)
            else: r = B(o, x, y)
        st.append(r)

def fast(n):
    d = {NEXT: None, PAR: None, IMPL: None}; d.update((sym('_v%d' % i), None) for i in range(n)); return d
def b2(x): return True if x else None
def pop(st, n):
    if not n: return []
    r = st[-n:]; assert len(r) == n; del st[-n:]; return r
class Iter:
    def __init__(s, o): s.it = list(o.items()) if isinstance(o, Frame) else list(enumerate(o)); s.i = 0
    def done(s): return s.i >= len(s.it)
    def step(s): s.i += 1
    def __getitem__(s, k): return s.it[s.i][k]
