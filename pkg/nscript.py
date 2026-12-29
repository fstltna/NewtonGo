"""A small NewtonScript interpreter, just big enough to test NewtonGo.

Names ignore case, only nil is false, `and`/`or` share one precedence level,
constants made by DefConst are read-only, and missing globals are errors, as
on the Newton.
"""
import re

class NSError(Exception): pass
class Ret(Exception):
    def __init__(s, v): s.v = v
class Sym(str):
    pass
_syms = {}
def sym(n):
    n = n.lower()
    return _syms.setdefault(n, Sym(n))
class Char(str): pass
class Frame(dict):
    ro = False
class Arr(list):
    ro = False
    __hash__ = object.__hash__
    def __eq__(a, b): return a is b
class Func:
    def __init__(s, params, body, env, rcv): s.params, s.body, s.env, s.rcv = params, body, env, rcv
Frame.__hash__ = object.__hash__
Frame.__eq__ = lambda a, b: a is b

TOK = re.compile(r'''\s+|//[^\n]*|/\*.*?\*/|
 (?P<num>0x[0-9a-fA-F]+|\d+\.\d+|\d+)|(?P<str>"(?:\\.|[^"\\])*")|
 (?P<chr>\$(?:\\[0-9a-fA-F]{2}|\\.|[^\\]))|(?P<sym>'\|[^|]*\|)|
 (?P<id>[A-Za-z_][A-Za-z0-9_]*)|(?P<op>:=|:\?|<=|>=|<>|&&|[-+*/&<>=.:;,(){}\[\]'@])''', re.X | re.S)
KW = set('begin end if then else for to by do foreach in while repeat until loop break return func '
         'local try onexception inherited self true nil not and or div mod exists native call with constant global'.split())

def lex(src):
    out, i = [], 0
    while i < len(src):
        m = TOK.match(src, i)
        if not m: raise NSError('bad character %r on line %d' % (src[i], src.count('\n', 0, i) + 1))
        if m.lastgroup:
            t, v = m.lastgroup, m.group()
            line = src.count('\n', 0, i) + 1 if False else i
            if t == 'id':
                v = v.lower()
                if v in KW: t = 'kw'
            out.append((t, v, line))
        i = m.end()
    out.append(('eof', '', i))
    return out

def unstr(s):
    s, out, i, uni = s[1:-1], '', 0, False
    while i < len(s):
        if s[i] == '\\':
            c = s[i + 1]; i += 2
            if c == 'u': uni = not uni
            elif c == 'n': out += '\n'
            elif c == 't': out += '\t'
            else: out += c
        elif uni: out += chr(int(s[i:i + 4], 16)); i += 4
        else: out += s[i]; i += 1
    return out

BIN = [('and', 'or'), None, ('<', '>', '<=', '>=', '=', '<>'), ('exists',), ('&', '&&'),
       ('+', '-'), ('*', '/', 'div', 'mod')]

class Parser:
    def __init__(s, src): s.src, s.t, s.i = src, lex(src), 0
    def pk(s): return s.t[s.i]
    def isv(s, *v): return s.t[s.i][0] in ('op', 'kw') and s.t[s.i][1] in v
    def nx(s): s.i += 1; return s.t[s.i - 1]
    def eat(s, v):
        if s.isv(v): return s.nx()
        s.fail('expected %r' % v)
    def fail(s, m):
        t = s.pk(); raise NSError('line %d: %s, found %r' % (s.src.count('\n', 0, t[2]) + 1, m, t[1]))
    def ident(s):
        t = s.nx()
        if t[0] == 'id': return t[1]
        s.i -= 1; s.fail('expected a name')
    def program(s):
        out = []
        while s.pk()[0] != 'eof':
            out.append(s.expr())
            if s.pk()[0] != 'eof': s.eat(';')
        return out
    def seq(s, *end):
        out = []
        while not s.isv(*end):
            if s.isv(';'): s.nx(); continue
            out.append(s.expr())
            if not s.isv(';', *end): s.fail('expected ; or %s' % '/'.join(end))
        return ('seq', out)
    def expr(s):
        if s.pk()[0] == 'kw':
            k = s.pk()[1]
            if k == 'local':
                s.nx(); out = []
                while 1:
                    n = s.ident(); e = None
                    if s.isv(':='): s.nx(); e = s.expr()
                    out.append((n, e))
                    if not s.isv(','): return ('local', out)
                    s.nx()
            if k == 'if':
                s.nx(); c = s.expr(); s.eat('then'); a = s.expr(); b = None
                if s.isv('else'): s.nx(); b = s.expr()
                return ('if', c, a, b)
            if k == 'for':
                s.nx(); n = s.ident(); s.eat(':='); a = s.expr(); s.eat('to'); b = s.expr(); st = ('lit', 1)
                if s.isv('by'): s.nx(); st = s.expr()
                s.eat('do'); return ('for', n, a, b, st, s.expr())
            if k == 'foreach':
                s.nx(); n = s.ident(); n2 = None
                if s.isv(','): s.nx(); n2 = s.ident()
                s.eat('in'); a = s.expr(); s.eat('do'); return ('foreach', n, n2, a, s.expr())
            if k == 'while':
                s.nx(); c = s.expr(); s.eat('do'); return ('while', c, s.expr())
            if k == 'return':
                s.nx()
                return ('return', None if s.isv(';', 'end', 'else', ',', '}', ')') else s.expr())
            if k == 'try':
                s.nx(); b = s.seq('onexception'); s.nx()
                if s.pk()[0] != 'sym' and not s.isv('|'): 
                    pass
                s.excname(); s.eat('do'); return ('try', b, s.expr())
        e = s.binary(0)
        if s.isv(':='):
            if e[0] not in ('var', 'dot', 'idx'): s.fail('bad assignment target')
            s.nx(); return ('set', e, s.expr())
        return e
    def excname(s):
        t = s.nx()
        if t[0] != 'exc': s.fail('expected |evt.xx|')
    def binary(s, lv):
        if lv == len(BIN): return s.unary()
        if BIN[lv] is None:
            if s.isv('not'): s.nx(); return ('not', s.binary(lv))
            return s.binary(lv + 1)
        a = s.binary(lv + 1)
        while s.isv(*BIN[lv]):
            op = s.nx()[1]
            if op == 'exists': a = ('exists', a)
            else: a = ('bin', op, a, s.binary(lv + 1))
        return a
    def unary(s):
        if s.isv('-'): s.nx(); return ('neg', s.unary())
        return s.postfix()
    def args(s):
        s.eat('('); out = []
        while not s.isv(')'):
            out.append(s.expr())
            if not s.isv(')'): s.eat(',')
        s.nx(); return out
    def postfix(s):
        if s.isv(':', ':?'):
            q = s.nx()[1] == ':?'; n = s.ident(); e = ('send', ('self',), n, s.args(), q)
        else: e = s.prim()
        while 1:
            if s.isv('.'):
                s.nx()
                if s.isv('('): s.nx(); k = s.expr(); s.eat(')')
                else: k = ('lit', sym(s.nx()[1]))
                e = ('dot', e, k)
            elif s.isv('['): s.nx(); k = s.expr(); s.eat(']'); e = ('idx', e, k)
            elif s.isv(':', ':?'):
                q = s.nx()[1] == ':?'; n = s.ident(); e = ('send', e, n, s.args(), q)
            else: return e
    def prim(s):
        t, v, _ = s.nx()
        if t == 'num': return ('lit', float(v) if '.' in v else int(v, 0))
        if t == 'str':
            v = unstr(v)
            while s.pk()[0] == 'str': v += unstr(s.nx()[1])
            return ('lit', v)
        if t == 'chr':
            c = v[1:]
            if c[0] == '\\': c = {'n': '\n', 't': '\t'}.get(c[1], c[1]) if len(c) == 2 else chr(int(c[1:], 16))
            return ('lit', Char(c))
        if t == 'sym': return ('lit', sym(v[2:-1]))
        if t == 'id':
            if s.isv('('): return ('call', v, s.args())
            return ('var', v)
        if v == "'": return ('lit', s.quoted())
        if v == 'true': return ('lit', True)
        if v == 'nil': return ('lit', None)
        if v == 'self': return ('self',)
        if v == 'inherited':
            q = s.nx()[1] == ':?'; n = s.ident(); return ('inh', n, s.args(), q)
        if v == '(': e = s.expr(); s.eat(')'); return e
        if v == 'begin': e = s.seq('end'); s.nx(); return e
        if v == '[':
            out = []
            while not s.isv(']'):
                out.append(s.expr())
                if not s.isv(']'): s.eat(',')
            s.nx(); return ('arr', out)
        if v == '{':
            out = []
            while not s.isv('}'):
                k = s.nx()[1]; s.eat(':'); out.append((sym(k), s.expr()))
                if not s.isv('}'): s.eat(',')
            s.nx(); return ('frame', out)
        if v == 'func':
            s.eat('('); ps = []
            while not s.isv(')'):
                ps.append(s.ident())
                if not s.isv(')'): s.eat(',')
            s.nx(); return ('func', ps, s.expr())
        s.i -= 1; s.fail('unexpected token')
    def quoted(s):
        if s.isv('['):
            s.nx(); out = Arr()
            while not s.isv(']'):
                out.append(s.quoted())
                if not s.isv(']'): s.eat(',')
            s.nx(); return out
        t = s.nx()
        return sym(t[1]) if t[0] in ('id', 'kw') else s.fail('bad quoted value')

# |evt.ex| is lexed on its own because | is only used there and in '|..|
TOK = re.compile(TOK.pattern.replace('(?P<id>', r'(?P<exc>\|evt\.[a-z.]+\|)|(?P<id>'), re.X | re.S)

def freeze(v):
    if isinstance(v, (Frame, Arr)) and not v.ro:
        v.ro = True
        for x in (v.values() if isinstance(v, Frame) else v): freeze(x)
    return v

class Env:
    __slots__ = ('v', 'up')
    def __init__(s, up=None): s.v, s.up = {}, up
    def find(s, n):
        while s:
            if n in s.v: return s
            s = s.up

P, PA = sym('_proto'), sym('_parent')

class Interp:
    def __init__(s): s.g, s.fn, s.steps = {}, {}, 0
    # --- slots
    def lookup(s, f, n, parents):
        level = f
        while level is not None:
            p = level
            while p is not None:
                if n in p: return level, p
                p = p.get(P)
            level = level_parent(level) if parents else None
        return None, None
    def get(s, f, n):
        if f is None: raise NSError('nil.%s' % n)
        if not isinstance(f, Frame): raise NSError('not a frame: %r .%s' % (f, n))
        _, p = s.lookup(f, n, False)
        return p[n] if p is not None else None
    def put(s, f, n, v):
        if not isinstance(f, Frame): raise NSError('not a frame: .%s' % n)
        if f.ro: raise NSError('writing .%s to a read-only frame' % n)
        f[n] = v
    # --- calls
    def call(s, fn, args, rcv=None, impl=None):
        if callable(fn): return fn(*args)
        if not isinstance(fn, Func): raise NSError('not a function: %r' % (fn,))
        if len(args) != len(fn.params): raise NSError('wrong number of arguments: %s given %d' % (fn.params, len(args)))
        env = Env(fn.env); env.v.update(zip(fn.params, args))
        me = (rcv, impl) if rcv is not None else fn.rcv
        try: return s.ev(fn.body, env, me)
        except Ret as r: return r.v
    def send(s, f, name, args, quiet=False):
        n = sym(name)
        if not isinstance(f, Frame): raise NSError('message %s sent to %r' % (name, f))
        lvl, impl = s.lookup(f, n, True)
        if impl is None:
            if quiet: return None
            raise NSError('undefined method: %s' % name)
        fn = impl[n]
        if callable(fn): return fn(f, *args)
        return s.call(fn, args, f if lvl is f else lvl, impl) if lvl is f else s.call(fn, args, f, impl)
    def run(s, src):
        for e in Parser(src).program(): s.ev(e, Env(), (None, None))
    # --- evaluation
    def ev(s, e, env, me):
        s.steps += 1
        return getattr(s, 'x_' + e[0])(e, env, me)
    def x_lit(s, e, env, me): return e[1]
    def x_self(s, e, env, me): return me[0]
    def x_seq(s, e, env, me):
        v = None
        for x in e[1]: v = s.ev(x, env, me)
        return v
    def x_local(s, e, env, me):
        for n, x in e[1]: env.v[n] = s.ev(x, env, me) if x else None
    def x_if(s, e, env, me):
        if s.ev(e[1], env, me) is not None: return s.ev(e[2], env, me)
        return s.ev(e[3], env, me) if e[3] else None
    def x_for(s, e, env, me):
        a, b, st = (s.ev(x, env, me) for x in e[2:5])
        if not all(type(x) is int for x in (a, b, st)): raise NSError('for loop needs integers')
        while (a <= b) if st > 0 else (a >= b):
            env.v[e[1]] = a; s.ev(e[5], env, me); a += st
    def x_foreach(s, e, env, me):
        c = s.ev(e[3], env, me)
        if isinstance(c, Frame): it = list(c.items())
        elif isinstance(c, Arr): it = list(enumerate(c))
        elif c is None: it = []
        else: raise NSError('foreach over %r' % (c,))
        for k, v in it:
            if e[2]: env.v[e[1]] = k; env.v[e[2]] = v
            else: env.v[e[1]] = v
            s.ev(e[4], env, me)
    def x_while(s, e, env, me):
        while s.ev(e[1], env, me) is not None: s.ev(e[2], env, me)
    def x_return(s, e, env, me): raise Ret(s.ev(e[1], env, me) if e[1] else None)
    def x_try(s, e, env, me):
        try: return s.ev(e[1], env, me)
        except (NSError, TypeError, IndexError) as x:
            s.lasterr = x; s.errors = getattr(s, 'errors', []) + [str(x)]
            return s.ev(e[2], env, me)
    def x_var(s, e, env, me):
        n = e[1]; f = env.find(n)
        if f: return f.v[n]
        if me[0] is not None:
            _, p = s.lookup(me[0], sym(n), True)
            if p is not None: return p[sym(n)]
        if n in s.g: return s.g[n]
        raise NSError('undefined variable: %s' % n)
    def x_set(s, e, env, me):
        t, v = e[1], s.ev(e[2], env, me)
        if t[0] == 'var':
            f = env.find(t[1])
            if f: f.v[t[1]] = v; return v
            if me[0] is not None:
                lvl, p = s.lookup(me[0], sym(t[1]), True)
                if p is not None: s.put(lvl, sym(t[1]), v); return v
            raise NSError('assignment to undeclared variable: %s' % t[1])
        o, k = s.ev(t[1], env, me), s.ev(t[2], env, me)
        if t[0] == 'dot': s.put(o, k, v)
        else:
            if not isinstance(o, Arr): raise NSError('not an array: %r' % (o,))
            if o.ro: raise NSError('writing to a read-only array')
            if type(k) is not int or not 0 <= k < len(o): raise NSError('index %r out of range' % (k,))
            o[k] = v
        return v
    def x_dot(s, e, env, me): return s.get(s.ev(e[1], env, me), s.ev(e[2], env, me))
    def x_idx(s, e, env, me):
        o, k = s.ev(e[1], env, me), s.ev(e[2], env, me)
        if type(k) is not int or not isinstance(o, (Arr, str)) or not 0 <= k < len(o):
            raise NSError('bad index %r of %.60r' % (k, o))
        return Char(o[k]) if isinstance(o, str) else o[k]
    def x_exists(s, e, env, me): return True
    def x_not(s, e, env, me): return True if s.ev(e[1], env, me) is None else None
    def x_neg(s, e, env, me): return -s.ev(e[1], env, me)
    def x_bin(s, e, env, me):
        op = e[1]; a = s.ev(e[2], env, me)
        if op == 'and': return s.ev(e[3], env, me) if a is not None else None
        if op == 'or': return a if a is not None else s.ev(e[3], env, me)
        b = s.ev(e[3], env, me)
        if op in ('=', '<>'):
            both = isinstance(a, str) and isinstance(b, str) and not isinstance(a, (Sym, Char)) and not isinstance(b, (Sym, Char))
            if both: raise NSError('comparing strings with = ; use StrEqual')
            same = a is b if isinstance(a, (Arr, Frame, Func)) else (type(a) is type(b) and a == b)
            return True if same == (op == '=') else None
        if op in ('&', '&&'):
            return txt(a) + (' ' if op == '&&' else '') + txt(b)
        if op in ('<', '>', '<=', '>='):
            if type(a) is not type(b) or a is None: raise NSError('comparing %r %s %r' % (a, op, b))
            return {'<': a < b, '>': a > b, '<=': a <= b, '>=': a >= b}[op] or None
        for x in (a, b):
            if type(x) not in (int, float): raise NSError('arithmetic on %r' % (x,))
        if op in ('div', 'mod'):
            q = abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)
            return q if op == 'div' else a - q * b
        return {'+': a.__add__, '-': a.__sub__, '*': a.__mul__}[op](b) if op != '/' else a / b
    def x_arr(s, e, env, me): return Arr(s.ev(x, env, me) for x in e[1])
    def x_frame(s, e, env, me):
        f = Frame()
        for k, x in e[1]: f[k] = s.ev(x, env, me)
        return f
    def x_func(s, e, env, me): return Func(e[1], e[2], env, me)
    def x_call(s, e, env, me):
        a = [s.ev(x, env, me) for x in e[2]]
        if e[1] == 'defconst': s.g[a[0]] = freeze(a[1]); return None
        f = env.find(e[1])
        if f: return s.call(f.v[e[1]], a)
        if e[1] not in s.fn: raise NSError('undefined global function: %s' % e[1])
        return s.fn[e[1]](*a)
    def x_send(s, e, env, me):
        r = s.ev(e[1], env, me)
        return s.send(r, e[2], [s.ev(x, env, me) for x in e[3]], e[4])
    def x_inh(s, e, env, me):
        a = [s.ev(x, env, me) for x in e[2]]; p = me[1].get(P) if me[1] else None
        n = sym(e[1])
        while p is not None:
            if n in p: return p[n](me[0], *a) if callable(p[n]) else s.call(p[n], a, me[0], p)
            p = p.get(P)
        if e[3]: return None
        raise NSError('no inherited %s' % n)

def level_parent(f):
    while f is not None:
        if PA in f: return f[PA]
        f = f.get(P)

def txt(v):
    if v is None: return ''
    if isinstance(v, (str, int, float)) and v is not True: return str(v)
    raise NSError('cannot turn %r into text' % (v,))
