"""Generate the operator, alphabet, limit and script proofs for math_ink.py.

Usage: python workshop/math_grid.py build/otf work/math
       python workshop/math_grid.py build/otf work/alphabets --alphabets
"""
import argparse
import json
import os
from pathlib import Path
import string
import subprocess


def basic():
    L = string.ascii_letters
    greek = '\\alpha \\beta \\gamma \\delta \\epsilon \\zeta \\eta \\theta \\iota \\kappa \\lambda \\mu \\nu \\xi o \\pi \\rho \\sigma \\tau \\upsilon \\phi \\chi \\psi \\omega \\varepsilon \\vartheta \\varphi \\varrho \\varpi \\Gamma \\Delta \\Theta \\Lambda \\Xi \\Pi \\Sigma \\Upsilon \\Phi \\Psi \\Omega \\partial \\nabla'.split()
    for op in '\\exp \\log \\ln \\lg \\sin \\cos \\tan \\arcsin \\arccos \\arctan \\sinh \\cosh \\tanh \\coth \\cot \\sec \\csc \\sup \\inf \\max \\min \\lim \\limsup \\liminf \\det \\dim \\ker \\hom \\gcd \\arg \\Pr \\deg \\operatorname{Spec} \\operatorname{Ext} \\operatorname{Tor} \\operatorname{Hom} \\operatorname{Aut} \\operatorname{rank}'.split():
        for style in ['display', 'text', 'script', 'scriptscript']:
            for delim in ['(x)', '\\bigl(x\\bigr)', '\\Bigl(x\\Bigr)', '\\left(x\\right)', '\\left(\\frac{t}{x}\\right)', '[t]', '\\{t\\}', '\\langle t\\rangle', ' x', ' f', ' t']:
                yield ('fn', '\\' + style + 'style' + op + delim)
    for a in [*L, *greek]:
        for b in [*L, *greek, '0', '1', '2', '3', '(', ')', '[', ']', '/', '|', ',', '.', '!']:
            yield ('inline', a + ' ' + b)
        for b in ('f', 't', 'j', 'k', 'x', 'm', 'g', 'l', 'W', 'T', 'A', 'V', 'J', '0', '1', '2', '\\alpha', '\\gamma', '\\lambda', '\\phi', '\\beta', '\\prime', '\\infty', '+', '-', '*'):
            for op in '_^':
                yield ('index', a + op + b)
        for b in ["'(t)", "''(x)", '_j^2(x)', '_{i_j}^{n^k}', "_k'(f)", '^f_\\beta', '_{t_i}^{t^t}', '_{n+1}^\\prime', '_f^f', '_{\\gamma_j}^{\\alpha^\\beta}']:
            yield ('joint', a + b)
        for acc in ['hat', 'tilde', 'vec', 'dot', 'bar', 'widehat', 'widetilde']:
            yield ('accent', '\\' + acc + '{' + a + '}^2_i(t)')
        for style in ['symbf', 'symbfit', 'symup']:
            for tail in ['^j', '_f', "'(t)", 't', 'f', 'V', 'J', '(', '/', '_i^n', '\\gamma', '_t^t']:
                yield ('alpha', '\\' + style + '{' + a + '}' + tail)
    for op in '\\sum \\prod \\coprod \\bigcup \\bigcap \\bigotimes \\bigoplus \\int \\iint \\iiint \\oint \\oiint \\intop'.split():
        for limits in ['', '_0^1', '_t^f', '_{j=1}^n', '_a^b', '_{\\gamma}^\\infty', '_{A_i}^{J^2}']:
            for lead in ['x', 'f(t)', 'V', 'J', '\\frac{1}{x}', '\\sqrt{t}', '\\exp(t)']:
                for style in ['text', 'display']:
                    yield ('ops', '\\' + style + 'style' + op + limits + ' ' + lead)
    for a in [*L, *greek]:
        for b in ['+', '-', '=', '\\times', '\\leq', '\\in', '\\colon', '\\to']:
            yield ('signs', a + b + ' ' + a)
        for p, q in [('(', ')'), ('[', ']'), ('\\{', '\\}'), ('\\langle ', '\\rangle'), ('|', '|')]:
            yield ('fence', p + a + q)
            yield ('fence', '\\left' + p + a + '_{i_j}^{k^2}\\right' + q)

def extra():
    for op in '\\exp \\log \\inf \\liminf \\operatorname{Pf} \\operatorname{off} \\operatorname{Tr} \\operatorname{Ext} \\operatorname{Hom} \\operatorname{GL} \\operatorname{Ker} \\operatorname{Aut} \\Pr \\sin \\det \\mathrm{f} \\mathrm{Inf} \\operatorname{Tor} \\operatorname{End} \\operatorname{Diff} \\operatorname{Spec} \\operatorname{Sym} \\operatorname{V} \\operatorname{Y} \\operatorname{K} \\operatorname{T} \\operatorname{L} \\operatorname{J} \\operatorname{R} \\operatorname{A}'.split():
        for l, r in [('(', ')'), ('[', ']'), ('\\langle ', '\\rangle'), ('\\{', '\\}'), ('\\lfloor ', '\\rfloor'), ('\\lceil ', '\\rceil'), ('\\lVert ', '\\rVert'), ('\\lvert ', '\\rvert')]:
            for a, b in [('', ''), ('bigl', 'bigr'), ('Bigl', 'Bigr'), ('biggl', 'biggr'), ('Biggl', 'Biggr'), ('left', 'right')]:
                for style in ['\\displaystyle', '\\scriptstyle', '\\scriptscriptstyle']:
                    x = style + op + ('\\' + a if a else '') + l + 't' + ('\\' + b if b else '') + r
                    yield ('fn', x)
    for op in ['\\exp', '\\inf', '\\liminf', '\\operatorname{Pf}']:
        for l, r in [('(', ')'), ('[', ']'), ('\\langle ', '\\rangle'), ('\\{', '\\}'), ('\\lfloor ', '\\rfloor'), ('\\lceil ', '\\rceil'), ('\\lVert ', '\\rVert'), ('\\lvert ', '\\rvert')]:
            for t in ['\\frac{x}{y}', '\\frac{\\sum_i x_i}{\\sum_i t_i}', '\\dfrac{a}{\\dfrac{b}{d}}']:
                yield ('fn', '\\displaystyle' + op + '\\left' + l + t + '\\right' + r)
            for x in ['X^{%s}', '\\sqrt{%s}', '\\frac{%s}{x}', 'a_{x_{%s}}']:
                yield ('fn', x % (op + l + 't' + r))

def cases():
    yield from basic()
    yield from extra()
    for x in string.ascii_letters:
        for y in string.ascii_letters:
            yield ('name', '\\operatorname{' + x + y + '}')
    for x in ['f', 't', 'x', 'v', 'A', 'T', 'Q', 'g', 'q']:
        for y in 'bdfhijkltvxyAVWJ()[]|':
            for style in ['mathrm', 'mathbf', 'mathit', 'symit', 'symbfit', 'symup']:
                yield ('mix', '\\' + style + '{' + x + '}' + y)
    for f in ['exp', 'inf', 'liminf', 'log', 'sin', 'det', 'sup', 'operatorname{Diff}', 'operatorname{Tor}', 'operatorname{fib}']:
        for x in ['(t)', '[t]', '\\left[\\frac{x}{t}\\right]', '\\left(\\frac{1}{t}\\right)', '\\Bigl(t\\Bigr)', '\\Bigl[t\\Bigr]', '\\lVert t\\rVert']:
            for p in ['_i', '_j', '_{t_i}', '_{\\gamma}', '^2', "'", '_{i=1}^n']:
                for st in ['text', 'display', 'script']:
                    yield ('limits', '\\' + st + 'style' + '\\' + f + p + x)


def alphabet_cases():
    """Check individual alphabet choices, including the edge of a fence.

    Keep the unmatched closing delimiter in isolation to measure the
    tail of a letter without also picking up an opening delimiter.
    """
    alphabets = ('symbf', 'symbfit', 'symup', 'symit')
    families = (*alphabets, 'mathrm', 'mathit')
    closers = (')', ']', r'\}', r'\rangle', r'\rceil', r'\rfloor', r'\rVert', r'\rvert')
    for a in string.ascii_letters:
        for b in ('(', ')', '[', *closers[1:]):
            for family in families:
                yield 'closing', r'\displaystyle' + '\\' + family + '{' + a + '}' + b
    for a in string.ascii_letters:
        for b in string.ascii_letters:
            for family in alphabets:
                yield 'pair', '\\' + family + '{' + a + b + '}'
    for a in 'fQTVJPFbdtlijyvw':
        for b in closers:
            for family in families:
                for size in ('script', 'scriptscript'):
                    yield 'small', '\\' + size + 'style\\' + family + '{' + a + '}' + b


def cramped_cases():
    """Scripts under a rule or radical can descend further than in open math."""
    families = ('symbfit', 'symbf', 'symit', 'symup')
    tests = (r'\symsfit{p}',r'\symsfit{f}',r'\symsfit{j}',r'\symbfit{p}',
             r'\symbfit{j}',r'\symbf{f}',r'\symbf{j}', r'\symbf{p}',
             r'\gamma', r'\phi', r'\prime', 'j', 'f', 'p', 'g', '2')
    for family in families:
        for a in string.ascii_letters:
            root = '\\'+family+'{'+a+'}'
            for expr in tests:
                yield ('cramped',r'\sqrt{'+root+'^{'+expr+'}}')
            for expr in tests[:6]:
                yield ('cramped sub',r'\overline{'+root+'_{'+expr+'}}')
    for a in 'FLJPTRXWfihtsvwy':
        for b in ('p','j','f','g','y','2','t'):
            for cmd in (r'\symbfit', r'\symsfit', r'\symbf'):
                yield ('two levels',r'\sqrt{\symbfit{'+a+'}^{'+cmd+'{'+b+'}}_{'+b+'}}')


def alternate_cases():
    letters = list(string.ascii_letters)
    greek = r'\Gamma \Phi \Pi \Psi \Delta \rho \alpha \iota \beta \kappa \nu \epsilon \varepsilon'.split()
    for a in letters + greek:
        root = r'\symbfit{'+a+'}'
        for b in letters+greek:
            yield ('alternate', root + r'\symbfit{'+b+'}')
        for b in ['f', 'p', 'k', 'g', '2', 'j', 'T', 'W', r'\beta', r'\phi', r'\prime', r'\symsfit{p}']:
            for tail in ('_', '^'):
                yield ('script', root+tail+'{'+b+'}')
            yield ('cramped',r'\sqrt{'+root+'^{'+b+'}}')
        for acc in ['hat','tilde','dot','vec']:
            yield ('accent','\\'+acc+'{'+root+'}^{2}')
        for b in [r'\alpha','F','J','K','p','j']:
            yield ('script pair',r'\scriptstyle'+root+r'\symbfit{'+b+'}')
        yield ('nested',root+'_{i_j}^{n^k}')


PREAMBLE = r"""\documentclass[10pt]{amsart}
\usepackage[paperwidth=WIDTHpt,paperheight=HEIGHTpt,margin=SIZEpt,noheadfoot]{geometry}
\tracinglostchars=3
\def\IntreccioFontPath{OTFDIR/}
\usepackage[CUTmath]{intreccio}
\pagestyle{empty}
\begin{document}
\fontsize{SIZE}{SIZE}\selectfont
\offinterlineskip\topskip=0pt\parindent=0pt
\def\c#1{\hbox to 10em{$#1$\hss}}
"""


def main(folder, dest, alphabets=False, cramped=False, weight=None):
    folder = folder.resolve()
    dest.mkdir(parents=True, exist_ok=True)
    source = alternate_cases if weight else cramped_cases if cramped else alphabet_cases if alphabets else cases
    forms = list(source())
    (dest / 'cases.json').write_text(json.dumps(forms))
    for cut, size in [('Body',10), ('Caption',7.5), ('Subhead',16), ('Display',28)]:
        text = PREAMBLE.replace('SIZE', str(size)).replace('WIDTH', str(82*size))
        text = text.replace('HEIGHT', str(122*size)).replace('CUT', cut.lower())
        if weight:
            load = (r'\makeatletter\setmathfont[Path=\IntreccioFontPath,StylisticSet='
                    + str(weight) + r']{\intreccio@mathfile}\makeatother')
            text = text.replace(r'\pagestyle',load+'\n'+r'\pagestyle')
        rows = [text.replace('OTFDIR', folder.as_posix())]
        for i in range(0, len(forms), 8):
            if i and i % 160 == 0:
                rows.append(r'\newpage')
            cells = ''.join(r'\c{'+expr+'}' for _,expr in forms[i:i+8])
            rows.append(r'\vbox to 6em{\vss\hbox{'+cells+r'}\vss}')
        rows.append(r'\end{document}')
        (dest / (cut+'.tex')).write_text('\n'.join(rows))
        env = dict(os.environ, TEXINPUTS=str(folder)+os.pathsep)
        with (dest / (cut+'.out')).open('w') as log:
            subprocess.run(['lualatex','-halt-on-error','-interaction=nonstopmode',cut+'.tex'],
                           env=env, stdout=log, cwd=dest, check=True)
        print(cut,len(forms),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fonts', type=Path)
    parser.add_argument('work', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--alphabets', action='store_true')
    mode.add_argument('--cramped', action='store_true')
    mode.add_argument('--weight',type=int,choices=[4,5])
    args = parser.parse_args()
    main(args.fonts, args.work, args.alphabets, args.cramped, args.weight)
