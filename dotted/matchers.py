"""
Match ops: constants, patterns, and specials for key/value matching.
"""
import functools
import operator
import re
from collections import namedtuple

import pyparsing as pp

from . import base
from . import utils
from .base import MatchOp
from .utils import lazyprop
from .utypes import ANY


_MISSING = object()


class Const(MatchOp):
    def translated(self, translation, *args):
        return translation.const(self, *args)

    _match_from = ('Const',)

    @lazyprop
    def value(self):
        """
        The literal value; computed once and cached on the instance.
        """
        return self.args[0]
    def matches(self, vals):
        return (v for v in vals if self.value == v)
    def match_keys(self, node):
        """
        Same keys as matches(node.keys()), but a node that can answer
        membership is not scanned: a constant that is absent matches
        nothing, and one that is present matches as itself. The node's own
        key is equal to it, so it lands in the same slot; only a rendered
        path can tell them apart (1 for a key spelled 1.0).
        """
        if not hasattr(node, '__contains__'):
            return self.matches(node.keys())
        value = self.value
        try:
            if value not in node:
                return ()
        except TypeError:
            # unhashable constant
            return self.matches(node.keys())
        return (value,)


class Numeric(Const):
    def translated(self, translation, *args):
        return translation.numeric(self, *args)

    def is_int(self):
        try:
            return str(self.args[0]) == str(int(self.args[0]))
        except (ValueError, TypeError):
            return False
    @lazyprop
    def value(self):
        """
        The numeric value (int when possible); computed once and cached.
        """
        return int(self.args[0]) if self.is_int() else float(self.args[0])
    def __repr__(self):
        return f'{self.value}'
    def quote_top(self):
        """
        A negative number leading a path is written in its quoted form.
        """
        q = self.quote()
        if q.startswith('-'):
            return f"#'{self.value}'"
        return q


class NumericExtended(Numeric):
    """
    Numeric from extended literal forms: scientific notation (1e10, 1e-12),
    underscore separators (1_000), hex (0x1F), octal (0o17), binary (0b1010).
    Stores the converted numeric value (int when possible, float otherwise).
    """
    def __init__(self, *args, **kwargs):
        if len(args) == 3 and isinstance(args[2], pp.ParseResults):
            raw = args[2][0]
            stripped = raw.lstrip('-')
            if len(stripped) > 1 and stripped[0] == '0' and stripped[1] in 'xXoObB':
                val = int(raw, 0)
            else:
                f = float(raw.replace('_', ''))
                val = int(f) if f == int(f) else f
            super().__init__(args[0], args[1], pp.ParseResults([val]), **kwargs)
            self._raw = raw
        else:
            super().__init__(*args, **kwargs)
            self._raw = None

    def quote(self):
        """
        Return the original notation form of this extended numeric literal.
        """
        if self._raw is not None:
            return self._raw
        return repr(self)


class NumericQuoted(Numeric):
    def __repr__(self):
        if self.is_int():
            return super().__repr__()
        return f"#'{str(self.value)}'"


class Word(Const):
    def translated(self, translation, *args):
        return translation.word(self, *args)

    def __repr__(self):
        return f'{self.value}'

    def quote(self):
        """
        Return the dotted notation form of this word.
        """
        v = self.value
        if utils.is_numeric_str(v):
            return utils.quote_str(v)
        if utils.needs_quoting(v):
            return utils.quote_str(v)
        return v

    def quote_top(self):
        """
        A word starting with '-' is quoted when it leads a path.
        """
        q = self.quote()
        if isinstance(q, str) and q.startswith('-'):
            return utils.quote_str(q)
        return q


class String(Const):
    def translated(self, translation, *args):
        return translation.string(self, *args)

    def __repr__(self):
        return f'{repr(self.value)}'

    def quote(self):
        """
        Return the dotted notation form of this quoted string.
        """
        return utils.quote_str(self.value)


class Bytes(Const):
    """
    Byte string literal: b"..." or b'...'
    """
    def translated(self, translation, *args):
        return translation.bytes(self, *args)

    @property
    def value(self):
        return self.args[0].encode() if isinstance(self.args[0], str) else self.args[0]
    def __repr__(self):
        return repr(self.value)


class Boolean(Const):
    """
    Wrapper for True/False in filter values
    """
    def translated(self, translation, *args):
        return translation.boolean(self, *args)

    @property
    def value(self):
        return self.args[0].lower() == 'true'
    def __repr__(self):
        return str(self.value)


class NoneValue(Const):
    """
    Wrapper for None in filter values
    """
    def translated(self, translation, *args):
        return translation.none_value(self, *args)

    @property
    def value(self):
        return None
    def matches(self, vals):
        return (v for v in vals if v is None)
    def match_keys(self, node):
        """
        Matches by identity, not equality, so always go through matches().
        """
        return self.matches(node.keys())
    def __repr__(self):
        return 'None'


class Pattern(MatchOp):
    def translated(self, translation, *args):
        return translation.pattern(self, *args)

    def __repr__(self):
        return str(self.value)
    def is_pattern(self):
        """
        True — patterns (wildcards, regexes, etc.) are patterns.
        """
        return True


class Subst(MatchOp):
    """
    Substitution op: $0, $(name), $(0|transform), $(name|int), etc.
    Resolves against bindings via __getitem__: list for positional,
    dict for named or numeric keys.  Optional transforms applied
    after lookup.

    Not a Pattern subclass — substitutions resolve to a single key, not
    a set of keys. is_template() is the right check for "contains a
    substitution".
    """
    def translated(self, translation, *args):
        return translation.subst(self, *args)

    def __init__(self, *args, transforms=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.transforms = tuple(transforms)

    @property
    def value(self):
        return self.args[0]

    def is_template(self):
        """
        True — this is a substitution reference.
        """
        return True

    _match_from = ()

    def _apply_transforms(self, val):
        """
        Apply this op's transforms to a resolved value.
        """
        if not self.transforms:
            return val
        from .results import apply_transforms
        return apply_transforms(val, self.transforms)

    def _transform_suffix(self):
        """
        Render |transform1|transform2 suffix for quote/repr.
        """
        if not self.transforms:
            return ''
        return ''.join(f'|{t.operator()}' for t in self.transforms)

    def resolve(self, bindings, partial=False):
        """
        Resolve this substitution against bindings.

        For string names, honor dotted notation for nested lookup: `$(a.b)`
        resolves to `bindings['a']['b']` when present. Falls back to a
        literal `bindings[name]` lookup (preserves the rare case of a key
        that actually contains a dot). Integer names always use positional
        lookup via __getitem__.
        """
        name = self.value
        val = _MISSING
        if isinstance(name, str):
            from .api import get
            val = get(bindings, name, default=_MISSING)
        if val is _MISSING:
            try:
                val = bindings[name]
            except (KeyError, IndexError, TypeError):
                if partial:
                    return self
                raise
        return ResolvedValue(self._apply_transforms(val))

    def __repr__(self):
        suffix = self._transform_suffix()
        v = self.args[0]
        if isinstance(v, int) and not suffix:
            return f'${v}'
        return f'$({v}{suffix})'



class Reference(MatchOp):
    """
    Internal reference: $$(dotted.path) resolves against the root object
    during traversal.  Relative references use ^ prefixes:
      $$(^path)   — resolve against current node
      $$(^^path)  — resolve against parent node
      $$(^^^path) — grandparent, etc.
    """
    def translated(self, translation, *args):
        return translation.reference(self, *args)

    @property
    def value(self):
        return self.args[0]

    @property
    def depth(self):
        """
        Number of leading ^ characters.
        0 = root, 1 = current node, 2 = parent, 3 = grandparent, etc.
        """
        count = 0
        for ch in self.value:
            if ch != '^':
                break
            count += 1
        return count

    @property
    def inner_path(self):
        """
        The dotted path after stripping ^ prefixes.
        """
        return self.value.lstrip('^')

    def is_reference(self):
        """
        True — this is an internal reference.
        """
        return True

    def is_pattern(self):
        """
        True if the reference path is itself a pattern.
        """
        from .api import is_pattern
        path = self.inner_path
        return is_pattern(path) if path else False

    _match_from = ()

    def quote(self):
        """
        Return the dotted notation form of this reference.
        """
        return f'$$({self.args[0]})'

    def __repr__(self):
        return f'$$({self.args[0]})'


class Wildcard(Pattern):
    def translated(self, translation, *args):
        return translation.wildcard(self, *args)

    _match_from = (ANY,)

    @property
    def value(self):
        return '*'
    def matches(self, vals):
        return iter(v for v in vals if v is not base.NOP)


class WildcardFirst(Wildcard):
    def translated(self, translation, *args):
        return translation.wildcard_first(self, *args)

    _match_from = ('Const', 'Special', 'WildcardFirst', 'RegexFirst')

    @property
    def value(self):
        return '*?'
    def matches(self, vals):
        v = next(super().matches(vals), base.marker)
        return iter(() if v is base.marker else (v,))


class WildcardAligned(Wildcard):
    _match_from = ('Const', 'Special', 'WildcardAligned', 'RegexAligned')

    @property
    def value(self):
        return '*+'
    def is_aligned(self):
        return True


class Regex(Pattern):
    def translated(self, translation, *args):
        return translation.regex(self, *args)

    _match_from = ('Const', 'Special', 'Regex')

    @property
    def value(self):
        return f'/{self.args[0]}/'
    @property
    def pattern(self):
        return re.compile(self.args[0])
    def matches(self, vals):
        vals = (v for v in vals if v is not base.NOP)
        vals = {v if isinstance(v, (str, bytes)) else str(v): v for v in vals}
        iterable = (self.pattern.fullmatch(v) for v in vals)
        # we want to regex match numerics as strings but return numerics
        # unless they were transformed, of course
        for m in iterable:
            if not m:
                continue
            if m[0] != m.string:
                yield m[0]
            else:
                yield vals[m.string]


class RegexFirst(Regex):
    _match_from = ('Const', 'Special', 'RegexFirst')

    @property
    def value(self):
        return f'/{self.args[0]}/?'
    def matches(self, vals):
        iterable = super().matches(vals)
        v = next(iterable, base.marker)
        return iter(() if v is base.marker else (v,))


class RegexAligned(Regex):
    _match_from = ('Const', 'Special', 'RegexAligned')

    @property
    def value(self):
        return f'/{self.args[0]}/+'
    def is_aligned(self):
        return True


class Special(MatchOp):
    def translated(self, translation, *args):
        return translation.special(self, *args)

    @property
    def value(self):
        return self.args[0]
    def quote(self):
        """
        Return the dotted notation form of this special op.
        """
        return self.value
    def matches(self, vals):
        return (v for v in vals if v == self.value)


class Appender(Special):
    @property
    def value(self):
        return '+'
    def matches(self, vals):
        return (v for v in vals if self.value in v)


class AppenderUnique(Appender):
    @property
    def value(self):
        return '+?'


class ResolvedValue(Const):
    """
    Pre-resolved value from $N substitution.
    repr() returns the raw string so operator()/assemble() splices it verbatim.
    """
    def translated(self, translation, *args):
        return translation.resolved_value(self, *args)

    def __repr__(self):
        return str(self.value)


class Unresolved(MatchOp):
    """
    A guard or filter value that resolves to nothing, in a path resolved
    ahead of a traversal (see base.Ahead): no comparison with it holds.
    """
    def translated(self, translation, *args):
        return translation.unresolved(self, *args)

    def matches(self, vals):
        return iter(())


ConcatPart = namedtuple('ConcatPart', ['op', 'transforms'])


class Concat(MatchOp):
    """
    Concatenation of key parts using Python's native + operator.
    Each part is a ConcatPart(op, transforms) where op is a matcher
    and transforms are applied to that part's resolved value before
    the + reduction.

    str + str = concat, int + int = add, mixed = TypeError.
    """
    def translated(self, translation, *args):
        return translation.concat(self, *args)

    _match_from = ('Const',)

    def __init__(self, *parts):
        self._parts = tuple(parts)
        # MatchOp.__init__ expects args; store parts as args
        super().__init__(*[p.op for p in parts])

    @property
    def parts(self):
        """
        The ConcatPart tuple.
        """
        return self._parts

    def _apply_part_transforms(self, val, transforms, settings=base.SETTINGS, parents=()):
        """
        Apply per-part transforms to a value; a reference in a transform
        argument sees the part's value as ^ (see results.apply_transforms).
        """
        if not transforms:
            return val
        from .results import apply_transforms
        return apply_transforms(val, transforms, settings, parents)

    def _reduce(self, values):
        """
        Reduce values with Python's native + operator.
        """
        return functools.reduce(operator.add, values)

    @property
    def value(self):
        """
        Concrete value: reduce all parts' values with +.
        Only valid when all parts are concrete (Const).
        """
        vals = []
        for p in self._parts:
            v = self._apply_part_transforms(p.op.value, p.transforms)
            vals.append(v)
        return self._reduce(vals)

    def matches(self, vals):
        """
        Filter vals by equality with the concatenated value.
        """
        target = self.value
        return (v for v in vals if v == target)

    def is_template(self):
        """
        True if any part is a substitution reference.
        """
        return any(p.op.is_template() for p in self._parts)

    def is_reference(self):
        """
        True if any part is an internal reference.
        """
        return any(p.op.is_reference() for p in self._parts)

    def is_pattern(self):
        """
        Concat is not a pattern — it resolves to a single concrete key.
        """
        return False

    @property
    def depth(self):
        """
        Max depth of any Reference part (for _needs_parents).
        """
        d = 0
        for p in self._parts:
            if hasattr(p.op, 'depth'):
                d = max(d, p.op.depth)
        return d

    def resolve(self, bindings, partial=False):
        """
        Resolve substitution parts against bindings.
        If all parts become concrete after resolution, collapse via +.
        """
        new_parts = []
        all_concrete = True
        changed = False
        for p in self._parts:
            new_op = p.op.resolve(bindings, partial)
            if new_op is not p.op:
                changed = True
            new_parts.append(ConcatPart(new_op, p.transforms))
            if not isinstance(new_op, Const):
                all_concrete = False
        if not changed:
            return self
        if all_concrete:
            vals = [self._apply_part_transforms(p.op.value, p.transforms)
                    for p in new_parts]
            return ResolvedValue(self._reduce(vals))
        return Concat(*new_parts)

    def resolve_parts(self, settings, node=None, parents=()):
        """
        Resolve reference parts through the traversal's resolver, apply
        per-part transforms, reduce with +.
        """
        vals = []
        below = parents if type(parents) is base.Unread else (node,) + tuple(parents)
        for p in self._parts:
            if p.op.is_reference():
                v = settings.resolve(p.op, node, parents)
            else:
                v = p.op.value
            v = self._apply_part_transforms(v, p.transforms, settings, below)
            vals.append(v)
        return self._reduce(vals)

    def _transform_suffix(self, transforms):
        """
        Render |transform1|transform2 suffix for a part.
        """
        if not transforms:
            return ''
        return ''.join(f'|{t.operator()}' for t in transforms)

    def quote(self):
        """
        Return the dotted notation form: part1+part2+part3.
        """
        parts = []
        for p in self._parts:
            parts.append(p.op.quote() + self._transform_suffix(p.transforms))
        return '+'.join(parts)

    def __repr__(self):
        return self.quote()

    def __eq__(self, other):
        return isinstance(other, Concat) and self._parts == other._parts

    def __hash__(self):
        return hash(self._parts)
