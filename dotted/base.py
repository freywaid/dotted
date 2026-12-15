"""
Base classes, sentinels, and infrastructure for the dotted element system.
"""
import collections
import pyparsing as pp

from . import utils
from .utypes import marker, ANY, BRANCH_CUT, BRANCH_SOFTCUT, resolve_types  # noqa: F401


# Generator safety (data): keep lazy things lazy as long as possible. Avoid needlessly consuming
# the user's data when it is a generator/iterator (e.g. a sequence at some path, or values from
# .items()/.values()). Only materialize (list/tuple) when we must iterate multiple times or
# mutate-during-iterate. Use has_any(gen) for "any match?", any(True for _ in gen) for "is empty?",
# next(gen, sentinel) when only the first item is needed. Keeps get_multi(obj, path_iterator)
# lazy-in/lazy-out and avoids pulling large or infinite streams into memory.


def branches_only(branches):
    """
    Yield branch tuples from OpGroup.branches, skipping BRANCH_CUT and BRANCH_SOFTCUT.
    """
    for b in branches:
        if b not in (BRANCH_CUT, BRANCH_SOFTCUT):
            yield b


def path_overlaps(softcut_paths, path):
    """
    Return True if path overlaps with any softcut path — i.e. one is a prefix of the other.
    """
    for sp in softcut_paths:
        n = min(len(sp), len(path))
        if all(sp[j].match(path[j], specials=True) for j in range(n)):
            return True
    return False


def has_any(gen):
    """
    Return True if gen yields at least one item, without consuming the rest.
    """
    return any(True for _ in gen)


def match_ops(pats, path_ops, partial, strict=False):
    """
    Match a list of pattern ops against a list of path ops.
    Returns a list of (ops, is_pattern) capture pairs on success, None
    on failure: ops are the path ops one pattern segment matched, as the
    path writes them.  Dispatch is per-op on both sides: a variadic op at
    the head of the path (group, recursive) decides how the pattern must
    cover it via do_match_path; otherwise the head pattern op decides
    how many path segments it consumes via do_match.  Under strict, a
    segment matches only one read the same way (see same_access).
    """
    if path_ops and path_ops[0].is_variadic():
        return path_ops[0].do_match_path(list(pats), list(path_ops[1:]), partial, strict)
    if pats:
        return pats[0].do_match(pats[1:], path_ops, partial, strict)
    if not path_ops:
        return []
    if partial:
        return leftover(path_ops)
    return None


def leftover(path_ops):
    """
    The captures of what a partial match leaves of the path: one capture
    with no pattern segment of its own, which joins the capture before it
    (see capture).
    """
    return [(tuple(path_ops), None)]


def capture(path_ops, is_pat, rest):
    """
    The captures `rest` with a capture of `path_ops` first: the path ops
    one pattern segment matched.  A partial match's leftover at the head
    of `rest` joins it, so the last capture runs to the end of the path.
    """
    ops = tuple(path_ops)
    if rest and rest[0][1] is None:
        return [(ops + rest[0][0], is_pat)] + rest[1:]
    return [(ops, is_pat)] + rest


def same_access(pat, op):
    """
    True if pattern op `pat` and path op `op` read a node the same way,
    as strict mode asks: a key only a key, a slot only a slot, an attr
    only an attr.  An op with no access of its own (a group) passes.
    """
    a = pat.access_kind()
    b = op.access_kind()
    return a is None or b is None or a == b


class MatchResult:
    def __init__(self, val):
        self.val = val
    def __bool__(self):
        return True


# Each MatchOp class's _match_from with its forward references resolved,
# kept here because a compiled class cannot be given a new attribute.
_MATCH_FROM = {}


def match_from(cls):
    """
    The types cls accepts as match targets; its _match_from, resolved once.
    """
    accept = _MATCH_FROM.get(cls)
    if accept is not None:
        return accept
    accept = cls._match_from
    if any(isinstance(t, str) for t in accept):
        accept = resolve_types(vars(matchers), accept)
    _MATCH_FROM[cls] = accept
    return accept


class Op:
    def __init__(self, *args, **kwargs):
        if len(args) == 3 and isinstance(args[2], pp.ParseResults):
            self.args = tuple(args[2].as_list())
            self.parsed = args
        else:
            self.args = tuple(args)
            self.parsed = kwargs.get('parsed', ())
    def __repr__(self):
        return f'{self.__class__.__name__}:{self.args}'
    def __hash__(self):
        return utils.hash_of(self.args)
    def __eq__(self, op):
        return self.__class__ == op.__class__ and self.args == op.args
    def resolve(self, bindings, partial=False):
        """
        Return a new op with all substitutions resolved.
        Default: return self (no substitutions).
        """
        return self
    def scrub(self, node):
        return node
    def access_kind(self):
        """
        How this op reads a node: 'key', 'slot' or 'attr', or None when it
        has no one way (a group, a recursive op).  Strict mode keeps the
        three apart (see same_access).
        """
        return None
    def match_target(self):
        """
        What a pattern matches this path op as: the op itself.  A
        decoration that narrows only the values a segment reaches, a
        value guard or a transform, plays no part (see wrappers).
        """
        return self
    def match_keys(self, node):
        """
        Keys of dict-like `node` that this op matches.
        """
        return self.matches(node.keys())
    def is_recursive(self):
        return False
    def is_slice(self):
        return False
    def is_aligned(self):
        """
        True if this op is an aligned (+) pattern: each of its matches
        yields at least one result, the default where the rest of the
        path finds nothing.
        """
        return False
    def is_variadic(self):
        """
        True if this op can consume a variable number of path segments when
        matching a path (recursive ops, groups).
        """
        return False
    def translated(self, translation, *args):
        """
        What `translation` makes of this op: each kind of op calls its
        own hook of `translation` with `args`, `translation.key` for a
        Key, `translation.value_guard` for a ValueGuard. This is the
        hook for an op of a kind with none.
        """
        return translation.other(self, *args)


class MetaNOP(type):
    def __repr__(cls):
        return '<NOP>'
    @property
    def value(cls):
        return cls


class NOP(metaclass=MetaNOP):
    @classmethod
    def matchable(cls, op, specials=False):
        return False
    @classmethod
    def matches(cls, vals):
        return ()
    @classmethod
    def match_keys(cls, node):
        return ()
    def is_slice(self):
        return False


# The positions a resolver may be offered plain tokens in, named in its
# literals: key, slot and attr segments, transform arguments, guard values
# and filter values.
LITERALS = ('segments', 'transforms', 'guards', 'filters')

# The positions a resolver's lex() may be offered a token in: a slot, a
# slice bound, a filter value, a guard value and a transform argument.
LEXED = ('slots', 'slices', 'filters', 'guards', 'transforms')


class Resolver:
    """
    What a reference means at run time. Every $$(path) a traversal meets,
    in an access position, a transform argument, a guard or a filter
    value, comes here with the traversal's Settings, the node it stands
    in and that node's ancestors. This default reads it as dotted does:
    a path against the root, or with ^ against the node, ^^ its parent,
    and so on. Raises UnresolvedReference when there is nothing there.
    Its lex() is the parse-time hook for tokens dotted cannot read.
    """

    # True to be offered every plain token in a var-permitting position as
    # well: key, slot and attr segments, transform arguments, guard and
    # filter values. A list or tuple of LITERALS names to be offered them in
    # those positions only, ('transforms', 'guards', 'filters') to leave
    # segments out. The host decides which are its variables; returning
    # ref.value leaves a token the literal it is. Set here, on a subclass,
    # or per instance with literals=.
    literals = False

    def __init_subclass__(cls, **kwargs):
        """
        Check a subclass's literals (see check_literals).
        """
        super().__init_subclass__(**kwargs)
        check_literals(cls.literals)

    def __init__(self, literals=None):
        """
        literals, when given, overrides the class's for this instance (see
        check_literals).
        """
        if literals is None:
            return
        check_literals(literals)
        self.literals = literals

    def lex(self, text, position):
        """
        The parse-time hook, offered a token dotted's grammar has no
        reading for: text as written, merged[k] offering 'k', and the
        position it stands in, one of LEXED. A dotted name is one token,
        merged[a.b] offering 'a.b'. It answers with dotted text to read
        in the token's place, '$$(k)' making the path merged[$$(k)], or
        None to leave the path unparsed (a transform argument, |sub:k,
        a plain string, as it was); raising fails the parse at the
        token. The text is read in that position as one token, and is
        not offered to lex() again. A token dotted reads is never
        offered: a host that means something else by one says so at run
        time, through literals. The default lexes nothing.
        """
        return None

    def fold(self, segments):
        """
        The path-level hook, called once with a path's segment strings
        before it is traversed, ('a', '$x', 'y', 'b') for a.$x.y.b. It
        answers with the runs it resolves: (start, stop, value) triples,
        each turning segments[start:stop] into one pre-resolved segment
        whose key is the value, so (1, 3, 'k') makes the path a.k.b. The
        last segment of a run keeps its guard, filter, transforms and ~;
        the others may carry none. A folded value is not offered to
        resolve() again. The default folds nothing.
        """
        return ()

    def resolve(self, ref, settings, node=None, parents=()):
        """
        The value of ref: a Reference, a Concat of them, or, for a
        resolver that takes literals, any other match op, whose own value
        is the default answer.
        """
        if hasattr(ref, 'resolve_parts'):
            return ref.resolve_parts(settings, node, parents)
        if not ref.is_reference():
            return ref.value
        if type(settings.root) is Unread:
            return Unread(ref)
        from .api import get
        d = ref.depth
        if d == 0:
            target = settings.root
        elif d == 1:
            target = node
        else:
            idx = d - 2
            if idx >= len(parents):
                raise UnresolvedReference(f'$$({ref.value}): not enough ancestors')
            target = parents[idx]
        path = ref.inner_path
        if not path:
            return target
        val = get(target, path, default=marker)
        if val is marker:
            raise UnresolvedReference(f'$$({ref.value}) not found')
        return val


RESOLVER = Resolver()


def check_literals(literals):
    """
    Raise unless literals is True, False, or a list or tuple of LITERALS
    names.
    """
    if isinstance(literals, bool):
        return
    if not isinstance(literals, (list, tuple)):
        raise TypeError(f'literals is True, False or a list or tuple of {LITERALS}, not {literals!r}')
    unknown = [name for name in literals if name not in LITERALS]
    if unknown:
        raise ValueError(f'literals names {unknown}, not among {LITERALS}')


def takes_literals(resolver, position):
    """
    True if resolver takes plain tokens at position, one of LITERALS: its
    literals is True, or names it.
    """
    lit = resolver.literals
    if lit is True:
        return True
    if not lit:
        return False
    return position in lit


class Settings:
    """
    What holds for the whole of one traversal: the root node, the chain of
    parents when a reference needs it, strict, whether transforms apply,
    the resolver references go to, and whether it is a streaming read.
    Made once by the engine and passed down every call; see SETTINGS for
    calls made without one.
    """
    __slots__ = ('root', 'parents', 'strict', 'transforms', 'resolver', 'default', 'stream')

    def __init__(self, root, strict=False, parents=None, transforms=True, resolver=None, default=None, stream=False):
        self.root = root
        self.parents = parents
        self.strict = strict
        self.transforms = transforms  # False: apply_transforms=False, ops' transforms are skipped
        self.resolver = resolver  # None: the process default, RESOLVER, read when used
        self.default = default  # what an aligned (+) match yields when the rest of the path finds nothing
        # True: a streaming read (iget, ipluck, iexpand). A pattern reads a
        # node by iterating it, one match at a time, so a one-shot iterator
        # is read as it is drawn and never held
        self.stream = stream

    def below(self, node):
        """
        The settings one level down: the same, with node added to the
        parents when they are being tracked.
        """
        if self.parents is None:
            return self
        return Settings(self.root, self.strict, (node,) + self.parents, self.transforms, self.resolver, self.default, self.stream)

    def resolving(self):
        """
        The resolver in force: this traversal's, else the process default.
        """
        return RESOLVER if self.resolver is None else self.resolver

    def literals(self, position):
        """
        True if the resolver in force wants plain tokens at position, one
        of LITERALS, offered too.
        """
        return takes_literals(self.resolving(), position)

    def resolve(self, ref, node=None, parents=()):
        """
        The value of a reference met at node, through the resolver in force.
        """
        return self.resolving().resolve(ref, self, node, parents)


# For a traversal method called on its own, outside any traversal: no root,
# not strict, parents not tracked.
SETTINGS = Settings(None)


class UnreadError(Exception):
    """
    A path resolved ahead of any traversal (see Ahead) needs what only a
    traversal has, or has a segment that resolves to nothing.
    """


def _refused(self, *args, **kwargs):
    raise UnreadError('a resolver needs the data a path traverses, and there is none yet')


class Unread:
    """
    The data of a traversal that has not begun: what a resolver gets as
    the root, the node and its parents when a path is resolved ahead of
    one (see Ahead). Anything done with it raises UnreadError. dotted's
    own reading of a reference there is an Unread too, with the reference
    as its ref, for a resolver to hand back untouched.
    """
    __slots__ = ('ref',)

    def __init__(self, ref=None):
        self.ref = ref

    __getattribute__ = _refused
    __call__ = __getitem__ = __contains__ = __iter__ = __len__ = _refused
    __bool__ = __hash__ = __str__ = __format__ = __int__ = __float__ = __index__ = _refused
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = _refused
    __add__ = __radd__ = __sub__ = __rsub__ = __mul__ = __rmul__ = _refused
    __truediv__ = __rtruediv__ = __floordiv__ = __rfloordiv__ = _refused
    __mod__ = __rmod__ = __neg__ = __and__ = __rand__ = __or__ = __ror__ = _refused


class Deferred(Exception):
    """
    A resolver left ref to dotted's own reading, which waits for the data.
    """
    def __init__(self, ref):
        super().__init__(ref)
        self.ref = ref


class Ahead(Settings):
    """
    The settings for resolving a path with no object to traverse, as a
    translation does. Handed to an op's resolve() in the place of
    bindings, it puts a resolver's answers where a traversal would ask for
    them. A reference the resolver leaves to dotted stays in the path.
    """

    def __init__(self, resolver=None):
        super().__init__(Unread(), resolver=resolver)

    def resolve(self, ref, node=None, parents=()):
        """
        The resolver's answer for ref. Raises Deferred where that is
        dotted's own reading of a reference.
        """
        val = self.resolving().resolve(ref, self, self.root, self.root)
        if type(val) is not Unread:
            return val
        ref = object.__getattribute__(val, 'ref')
        if ref is None:
            _refused(val)
        raise Deferred(ref)

    def _deferred(self, op, ref):
        """
        What stays in op's place when ref waits for the data: ref, or all
        of op where ref is only a part of it.
        """
        return ref if isinstance(op, (matchers.Const, matchers.Reference)) else op

    def value(self, op, position):
        """
        What a guard or filter value compares with (see
        results.guard_matcher), Unresolved when it does not resolve.
        """
        if hasattr(op, 'is_template') and op.is_template():
            return op
        from .results import guard_matcher
        try:
            found = guard_matcher(op, self, position=position)
        except UnresolvedReference:
            return matchers.Unresolved()
        except Deferred as e:
            return self._deferred(op, e.ref)
        return matchers.ResolvedValue(found.value) if type(found) is matchers.Const else found

    def matcher(self, op):
        """
        The match op a reference or plain token in a segment stands for.
        """
        if op.is_template():
            return op
        try:
            val = self.resolve(op)
        except Deferred as e:
            return self._deferred(op, e.ref)
        except KeyError:
            raise UnreadError(f'{op} in a path does not resolve') from None
        if op.is_pattern():
            raise UnreadError(f'{op} in a path is a pattern, which may stand for several keys')
        return matchers.ResolvedValue(val)


def resolved(op, bindings, partial, position):
    """
    op, the value of a guard or filter (position 'guards' or 'filters'),
    with its substitutions resolved against bindings, or as a resolver
    answers it when bindings is an Ahead.
    """
    if isinstance(bindings, Ahead):
        return bindings.value(op, position)
    return op.resolve(bindings, partial) if hasattr(op, 'resolve') else op


class UnresolvedReference(KeyError):
    """
    A $$(reference) names a path that is not there, or reaches above the
    ancestors the traversal has. In an access position the reference then
    matches nothing; in a transform, guard or filter the value under test
    is not matched.
    """


class Frame:
    """
    Stack frame for the traversal engine. pending holds the transform ops
    whose transforms node has yet to pass through, innermost first: they
    run when the frame is popped (settle), so a lazy read transforms each
    match as it reaches it, not every match an op pushes.
    """
    __slots__ = ('ops', 'node', 'prefix', 'depth', 'seen_paths', 'settings', 'pending')

    def __init__(self, ops, node, prefix, depth=0, seen_paths=None, settings=SETTINGS, pending=()):
        self.ops = ops
        self.node = node
        self.prefix = prefix
        self.depth = depth
        self.seen_paths = seen_paths
        self.settings = settings
        self.pending = pending

    def settle(self):
        """
        Run the pending transforms on node, with its parents as the
        reference context. False when a reference in one does not
        resolve: the frame is then dropped, as a value whose reference
        does not resolve is left out.
        """
        node = self.node
        parents = self.settings.parents or ()
        try:
            for op in self.pending:
                node = op.apply(node, self.settings, parents)
        except UnresolvedReference:
            return False
        self.node = node
        self.pending = ()
        return True


class FrameSource:
    """
    The frames an op finds, drawn one at a time instead of all pushed at
    once: it sits on the stack in their place, and each time the engine
    pops it, it goes back under its next frame (engine.process). So **
    reaches its second match only after the rest of the path has run
    from its first.
    """
    __slots__ = ('frames',)

    def __init__(self, frames):
        self.frames = frames


def frames_of(matches, ops, settings):
    """
    A Frame for each (path, value, terminal) match, as a FrameSource
    draws them: a terminal match takes no further ops.
    """
    for cp, v, terminal in matches:
        yield Frame(() if terminal else ops, v, cp, settings=settings)


def passing(filters, pairs, settings):
    """
    The (key, value) pairs whose value passes every one of filters, as a
    generator chain: each pair is judged as it is drawn (FilterOp.passing).
    """
    for f in filters:
        pairs = f.passing(pairs, settings)
    return pairs


def child_frames(items, concrete, ops, prefix, paths, settings):
    """
    A Frame for each (key, value) item of an op, as a FrameSource draws
    them: a streaming read's children, found one at a time. concrete
    makes the path segment of a key.
    """
    for k, v in items:
        yield Frame(ops, v, prefix + (concrete(k),) if paths else prefix, settings=settings)


class DepthStack:
    """
    Stack of substacks, indexed by depth. Each depth level is a deque.
    OpGroups push a new level for branch isolation; simple ops push
    onto the current level.
    """
    __slots__ = ('_stacks', 'level', 'current')

    def __init__(self):
        self._stacks = collections.defaultdict(collections.deque)
        self.level = 0
        self.current = self._stacks[0]

    def push(self, frame):
        self.current.append(frame)

    def pop(self):
        return self.current.pop()

    def push_level(self):
        self.level += 1
        self.current = self._stacks[self.level]

    def pop_level(self):
        del self._stacks[self.level]
        self.level -= 1
        self.current = self._stacks[self.level]

    def __bool__(self):
        return bool(self._stacks)


class TraversalOp(Op):
    """
    Base for all ops that participate in traversal (walk/update/remove).
    Base class for ops that participate in stack-based traversal.
    Subclasses must implement push_children(stack, frame, paths).
    """
    def push_children(self, stack, frame, paths):
        """
        Push a frame for each match of this op in frame.node onto stack,
        and return this op's own results, if any.
        """
        raise NotImplementedError

    def update_items(self, node, settings=SETTINGS):
        """
        The items do_update should update in node, or None if this op finds
        node empty.
        """
        if self.is_empty(node):
            return None
        return self.items(node, settings=settings)

    @property
    def most_inner(self):
        """
        Return self — no wrapping to unwrap.
        """
        return self

    def to_branches(self):
        return [tuple([self])]

    def leaf_op(self):
        """
        Find the leaf traversal op for data-access (items, keys, update, pop).
        Simple ops return self; groups recurse into their first branch.
        """
        return self

    def is_template(self):
        """
        True if this op contains unresolved substitution references.
        """
        return False

    def is_reference(self):
        """
        True if this op contains an internal reference.
        """
        return False

    def covered_by(self, matcher):
        """
        True if *matcher* (a match op) matches every segment this op
        denotes when it appears on the path side.  Simple ops denote a
        single concrete segment; variadic ops override.
        """
        val = getattr(getattr(self, 'op', self), 'value', self)
        return has_any(matcher.matches((val,)))

    def do_match(self, rest_pats, path_ops, partial, strict=False):
        """
        Match this op against exactly one path segment, then continue with
        the remaining pattern ops.  Variadic ops (recursive, groups)
        override to consume a variable number of segments.
        """
        if not path_ops:
            return None
        target = path_ops[0].match_target()
        if strict and not same_access(self, target):
            return None
        if not self.match(target, specials=True):
            return None
        rest = match_ops(rest_pats, path_ops[1:], partial, strict)
        if rest is None:
            return None
        return capture(path_ops[:1], self.is_pattern(), rest)


class MatchOp(Op):
    """
    Base for ops that match values/keys (Const, Pattern, Special, Filter).
    These are used by TraversalOps for pattern matching but never appear
    directly in the ops list processed by the engine.

    Subclasses declare their matchability via _match_from:

    _match_from: tuple of types this op accepts as match targets, or None
        to use (type(self),) as default (meaning "accept my own kind").
        Use (ANY,) to accept everything.  Entries may be strings
        (forward references) which are resolved lazily against the
        declaring module's namespace on first access.
        Non-Const targets are only accepted when specials=True.
    """
    _match_from = None

    def matchable(self, op, specials=False):
        """
        Can this op match against *op*?

        Checks isinstance(op, t) for each type t in _match_from.
        When _match_from is None, accepts own type unconditionally
        ("same-kind" matching, no specials gate).
        When _match_from is explicit, Const targets are always accepted
        and non-Const targets require specials=True.
        """
        if self._match_from is None:
            return isinstance(op, type(self))
        accept = match_from(type(self))
        if any(isinstance(op, t) for t in accept):
            if isinstance(op, matchers.Const):
                return True
            return specials
        return False

    def is_pattern(self):
        """
        True if this op is a pattern (wildcard, regex, etc.).
        """
        return False

    def is_template(self):
        """
        True if this op is a substitution reference.
        """
        return False

    def is_reference(self):
        """
        True if this op is an internal reference ($(path)).
        """
        return False

    def quote(self):
        """
        Return the dotted notation form of this op.
        """
        return repr(self)

    def quote_top(self):
        """
        quote() for the first segment of a path. A path that starts with '-'
        is inverted, so a key that would be written with a leading '-' has
        to be written another way there.
        """
        return self.quote()

    def to_branches(self):
        from .access import Key
        return [tuple([Key(self)])]


class Transform(Op):
    """
    A named transform with optional parameters: |name or |name:param1:param2.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.name = self.args[0]
        self.params = self.args[1:]

    def __repr__(self):
        return self.operator()

    def __hash__(self):
        return utils.hash_of(('transform', self.name, self.params))

    def __eq__(self, other):
        return (isinstance(other, Transform)
                and self.name == other.name
                and self.params == other.params)

    def operator(self):
        """
        Render as name:param1:param2 (without leading |).
        """
        parts = [self.name]
        for p in self.params:
            if p is None:
                parts.append(':')
            elif isinstance(p, str):
                parts.append(':' + repr(p))
            else:
                parts.append(':' + repr(p))
        return ''.join(parts)

    def resolve(self, bindings, partial=False):
        """
        Resolve $N in transform params.
        """
        new_params = tuple(
            p.resolve(bindings, partial) if hasattr(p, 'resolve') else p
            for p in self.params)
        if all(np is op for np, op in zip(new_params, self.params)):
            return self
        return Transform(self.name, *new_params)

    def is_template(self):
        """
        True if a param is an unresolved substitution.
        """
        return any(hasattr(p, 'is_template') and p.is_template() for p in self.params)

    def is_reference(self):
        """
        True if a param is an internal reference.
        """
        return any(hasattr(p, 'is_reference') and p.is_reference() for p in self.params)

    def arguments(self, settings=None, node=None, parents=()):
        """
        The params as the values the transform function receives: a
        reference resolved through settings against node and parents,
        where node is the value being transformed (so $$(^x) looks x up
        in it) and parents its ancestors, nearest first; a parsed
        constant, such as a resolved substitution or null, unwrapped;
        anything else as parsed. Raises UnresolvedReference when a
        reference does not resolve.
        """
        if not self.params:
            return ()
        if settings is None:
            settings = SETTINGS
        literals = settings.literals('transforms')
        args = []
        for p in self.params:
            if isinstance(p, Op) and (p.is_reference() or (literals and isinstance(p, matchers.Const))):
                args.append(settings.resolve(p, node, parents))
                continue
            if isinstance(p, matchers.Const):
                args.append(p.value)
                continue
            args.append(p)
        return args


# matchers imports this module, so it can only be bound once the classes
# above exist.
from . import matchers  # noqa: E402
