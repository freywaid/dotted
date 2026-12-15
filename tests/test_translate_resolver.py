"""
Tests for resolver= in sqlize and sparkize: a ReferenceResolver answers in
a translation what it answers in get.
"""
import pytest

import dotted
from dotted import TranslationError


MISSING = object()

STORE = {'lots': {'taken': 3}, 'field': 'age', 'n': 2, 'sel': 'bob', 'none': None, 'many': [1, 2]}


class Upper(dotted.ReferenceResolver):
    """
    Every literal offered, in upper case.
    """

    def resolve(self, ref, settings, node=None, parents=()):
        if ref.is_reference():
            return super().resolve(ref, settings, node, parents)
        return ref.value.upper()


class Host(dotted.ReferenceResolver):
    """
    $$(path) reads STORE, $$(data...) dotted's own root; a $name literal is
    STORE's name.
    """

    def resolve(self, ref, settings, node=None, parents=()):
        if not ref.is_reference():
            if isinstance(ref.value, str) and ref.value.startswith('$'):
                return STORE[ref.value[1:]]
            return ref.value
        if hasattr(ref, 'parts') or ref.inner_path.startswith('data'):
            return super().resolve(ref, settings, node, parents)
        val = dotted.get(STORE, ref.inner_path, default=MISSING)
        if val is MISSING:
            raise dotted.UnresolvedReference(ref.inner_path)
        return val


class Reading(dotted.ReferenceResolver):
    """
    A reference answered by read(ref, settings, node, parents, own), own
    being dotted's reading.
    """

    def __init__(self, read):
        super().__init__()
        self.read = read

    def resolve(self, ref, settings, node=None, parents=()):
        own = super().resolve(ref, settings, node, parents)
        return self.read(settings, node, parents, own)


@pytest.fixture(autouse=True)
def default_resolver():
    """
    Every test starts and ends with dotted's own resolver in force.
    """
    dotted.set_resolver()
    yield
    dotted.set_resolver()


def sql(path, resolver=None, root='column', bindings=None):
    """
    The path's sqlize Resolver, for psycopg2.
    """
    return dotted.sqlize(path, driver='psycopg2', root=root, resolver=resolver, bindings=bindings)


def where(path, resolver=None, root='column', bindings=None):
    """
    The path's where, built.
    """
    r = sql(path, resolver, root, bindings)
    return r.build(r.where)


def test_filter_literal_is_answered():
    """
    A filter value is hoisted as the resolver answers it, as get compares it.
    """
    r = Upper(literals=('filters',))
    rows = {'t': [{'k': 'A'}, {'k': 'a'}]}
    assert dotted.get(rows, 't[*&k="a"]', resolver=r) == ({'k': 'A'},)
    assert where('t[*&k="a"]', r, 'table') == ('k = %(_p1)s', {'_p1': 'A'})
    assert where('t[*&k="a"]', None, 'table') == ('k = %(_p1)s', {'_p1': 'a'})


def test_literals_names_the_positions():
    """
    Only the positions literals names are offered.
    """
    assert where('k="a"', Upper(literals=('filters',))) == ('k = %(_p1)s', {'_p1': 'a'})
    assert where('k="a"', Upper(literals=('guards',))) == ('k = %(_p1)s', {'_p1': 'A'})
    assert where('k="a"', Upper(literals=('segments',))) == ('"K" = %(_p1)s', {'_p1': 'a'})


def test_filter_key_literal_is_not_offered():
    """
    A filter's key is no path segment: only a reference there is resolved.
    """
    h = Host(literals=True)
    assert where('t[*&$field=1]', h, 'table') == ('"$field" = %(_p1)s', {'_p1': 1})
    assert where('t[*&$$(field)=1]', h, 'table') == ('age = %(_p1)s', {'_p1': 1})


def test_bound_value_is_offered():
    """
    A substitution's binding is offered as a literal is, as in get.
    """
    r = Upper(literals=('filters',))
    path = 't[*&k=$(v)]'
    assert dotted.get({'t': [{'k': 'A'}]}, path, bindings={'v': 'a'}, resolver=r) == ({'k': 'A'},)
    assert where(path, r, 'table', {'v': 'a'}) == ('k = %(_p1)s', {'_p1': 'A'})


def test_unbound_substitution_stays_unbound():
    """
    A resolver leaves an unresolved substitution for build.
    """
    r = sql('k=$(v)', Host(literals=True))
    assert list(r.unbound.values()) == ['v']


def test_host_reference_is_hoisted():
    """
    A reference the host answers without the data has a value.
    """
    assert where('amt=$$(lots.taken)', Host()) == ('amt = %(_p1)s', {'_p1': 3})
    assert where('t[*&amt=$$(lots.taken)]', Host(), 'table') == ('amt = %(_p1)s', {'_p1': 3})


def test_host_reference_in_segments_and_bounds():
    """
    A key, a row index and a slice bound take the host's answer.
    """
    r = sql('data.$$(field)', Host())
    assert r.build(r.select) == ("data #>> '{age}'", {})
    r = sql('data.$$(field)+"x"', Host())
    assert r.build(r.select) == ("data #>> '{agex}'", {})
    r = sql('t[$$(n)]', Host(), 'table')
    assert (r.offset, r.limit) == (2, 1)
    r = sql('t[0:$$(n)]', Host(), 'table')
    assert (r.offset, r.limit) == (0, 2)


def test_reference_left_to_dotted_translates():
    """
    A reference the resolver hands to super() is dotted's own, a dynamic key.
    """
    r = sql('data.$$(data.k)', Host())
    assert r.build(r.select) == ("data ->> (data #>> '{k}')", {})


@pytest.mark.parametrize('path', ['a=$$(data.k)', 'a=$$(^data)', 'data.$$(^data)', 'data.$$(data.k)+"x"'])
def test_reference_needing_the_data_raises(path):
    """
    dotted's own reading of a reference has no value before the traversal.
    """
    with pytest.raises(TranslationError):
        sql(path, Host())


@pytest.mark.parametrize('read', [
    lambda settings, node, parents, own: own * 2,
    lambda settings, node, parents, own: str(own),
    lambda settings, node, parents, own: settings.root,
    lambda settings, node, parents, own: settings.root['a'],
    lambda settings, node, parents, own: dotted.get(settings.root, 'a'),
    lambda settings, node, parents, own: dotted.get(node, 'a.*'),
    lambda settings, node, parents, own: isinstance(node, dict),
    lambda settings, node, parents, own: parents[0] if parents else None,
])
def test_resolver_reading_the_data_raises(read):
    """
    A resolver that works on data there is none of is refused, never
    answered for with something else.
    """
    for path in ('a=$$(x)', 'data.$$(x)'):
        with pytest.raises(TranslationError):
            sql(path, Reading(read))


def test_unresolved_value_matches_nothing():
    """
    A value that does not resolve compares with nothing, guard or filter;
    a filter's != is ='s negation, so it passes every row.
    """
    h = Host()
    rows = {'t': [{'k': 1}]}
    assert dotted.get(rows, 't[*&k=$$(nope)]', resolver=h) == ()
    assert dotted.get(rows, 't[*&k!=$$(nope)]', resolver=h) == ({'k': 1},)
    assert dotted.get(rows, 't[*].k!=$$(nope)', resolver=h) == ()
    assert where('t[*&k=$$(nope)]', h, 'table') == ('FALSE', {})
    assert where('t[*&k!=$$(nope)]', h, 'table') == ('(FALSE) IS NOT TRUE', {})
    assert where('k!=$$(nope)', h) == ('FALSE', {})


@pytest.mark.parametrize('path', ['data.$$(nope)', 'data.$$(many.*)'])
def test_segment_without_one_key_raises(path):
    """
    A segment that stands for no key, or for several, is not translated.
    """
    with pytest.raises(TranslationError):
        sql(path, Host())


def test_none_compares_as_null():
    """
    A value that resolves to None is None, from a binding or a resolver.
    """
    for kw in ({'bindings': {'v': None}}, {'resolver': Host(literals=True)}):
        v = '$(v)' if 'bindings' in kw else '$none'
        assert where(f'k={v}', **kw) == ('k IS NULL', {})
        assert where(f'k!={v}', **kw) == ('k IS NOT NULL', {})


def test_lex_and_fold():
    """
    The parse-time and path-level hooks apply as they do in get.
    """
    class Names(Host):
        def lex(self, text, position):
            return f'$$({text})'

        def fold(self, segments):
            return [(1, 3, 'age')] if segments[1:3] == ('$a', 'b') else []

    assert where('t[*&k=sel]', Names(), 'table') == ('k = %(_p1)s', {'_p1': 'bob'})
    r = sql('data.$a.b', Names())
    assert r.build(r.select) == ("data #>> '{age}'", {})


def test_process_default_resolver():
    """
    set_resolver() is in force here too; a resolver= of the call wins.
    """
    dotted.set_resolver(Upper(literals=('guards',)))
    assert where('k="a"') == ('k = %(_p1)s', {'_p1': 'A'})
    assert where('k="a"', dotted.ReferenceResolver()) == ('k = %(_p1)s', {'_p1': 'a'})


def test_as_update_takes_answers():
    """
    A write goes to the keys the resolver answers.
    """
    r = sql('data.$$(field)', Host())
    same = sql('data.age')
    assert r.build(r.as_update(1)) == same.build(same.as_update(1))


def test_sparkize_takes_answers():
    """
    sparkize resolves as sqlize does.
    """
    h = Host(literals=True)
    for path in ('amt=$$(lots.taken)', 'amt=$n', 'amt=$$(nope)', 't[*&k!=$$(nope)]'):
        assert dotted.sparkize(path, flavor='pyspark', root='table' if path[0] == 't' else 'column',
                               resolver=h).unbound == {}
    r = dotted.sparkize('t[0:$$(n)]', flavor='pyspark', root='table', resolver=h)
    assert (r.offset, r.limit) == (0, 2)
    with pytest.raises(TranslationError):
        dotted.sparkize('amt=$$(x)', flavor='pyspark',
                        resolver=Reading(lambda settings, node, parents, own: own * 2))
