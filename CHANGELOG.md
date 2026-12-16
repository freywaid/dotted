# Changelog

All notable changes to `dotted` are recorded here. Versions prior to
the ones listed are omitted — browse git history for earlier entries.

## [Unreleased]

### Changed
- The `copium` extra needs copium 0.1.2 or later. It no longer gets slow
  at small copies after a large one
  ([copium#54](https://github.com/percolab/copium/issues/54)), and no
  longer gets a copy wrong when another starts inside it.
- `build()` copies its leaves with copium again when it is installed.

## [0.58.3]

### Fixed
- `sqlize` quotes a column's or table's name that Postgres wouldn't read
  bare: a reserved word (`order`, `references`), which didn't parse, and
  one with upper case, which was folded to lower. A path that relied on
  the folding, `Status` for a column `status`, must now spell the name
  as it is (#89).
- **Security**: a key with a `'` in it, inside a JSON column
  (`doc."o'x"`), wasn't escaped in `sqlize`'s `#>` paths, so a path built
  from untrusted input could inject SQL. It is escaped now.
- A `%` in a column, table or key name is written `%%` for psycopg2 and
  psycopg, which took it for a placeholder. SQL you add to a fragment,
  and a `Raw`, is left as written.
- A name or key with a brace in it no longer raises, nor does a `Raw`
  with one in `as_update`.
- An empty key, `null`, and one with outer spaces are read as those keys
  inside a JSON column.

## [0.58.2]

### Fixed
- Published. Neither 0.58.0 nor 0.58.1 reached PyPI, as their macOS wheel
  jobs got no runner. Their changes are in this release; the code is
  0.58.1's.

## [0.58.1]

### Added
- `sqlize`'s `r.value` is the path's read as jsonb (`#>`), beside
  `r.select`, its text (`#>>`), so `false` and `"false"`, or `null` and a
  missing key, stay apart. Where `select` is no text, the two are the
  same. It is a key of the resolver's mapping too, so `dict(r)` has one
  more entry (#88).

## [0.58.0]

### Added
- `sqlize` and `sparkize` take `resolver=`, and heed `set_resolver()`: a
  `ReferenceResolver` answers there what it answers in `get`, references,
  `literals`, `lex()` and `fold()` alike. One that needs the data being
  traversed raises `TranslationError` (#87).

### Fixed
- A `sqlize` guard or filter on a column whose binding is `None` at
  sqlize time is `IS NULL` (`IS NOT NULL` for `!=`), as a written `None`
  is. It was `= NULL`, which matches nothing.

## [0.57.7]

### Fixed
- `remove` and `update` through the recursive operator rebuild a tuple,
  bytes or str they reach, as a path without it does, and leave one
  nothing changed in as it was. They raised `TypeError`, even with
  nothing to write (#86).
- `remove` of an index from a str, `s[0]`, gives the str without it.
  It gave the repr of a generator.
- The README keeps strings and bytes out of a recursion with
  `*(*#, [*]):!(str, bytes)`, and says what `*(*#, [*]:!(str, bytes))`
  does since `:type` tests the value yielded: it keeps a str whole, but
  decomposes bytes and drops the strings in a list.

## [0.57.6]

### Fixed
- Published in full. 0.57.5's upload stopped at PyPI's project size
  limit, so it has only the CPython 3.11–3.13 wheels: no 3.14 or 3.15
  wheels, pure wheel or sdist. The code is unchanged.

## [0.57.5]

### Fixed
- The compiled wheels no longer ship debug info. Python's own `CFLAGS`
  carry `-g`, so each Linux wheel held the DWARF of every engine module;
  they are now compiled with `-g0`.

## [0.57.4]

### Added
- `sparkize`'s `r.build(fragment, schema=..., typed=True)` builds the
  Column with its Spark type, a `TypedColumn` that unpacks as
  `column, dtype`: a read's type, an array of a pattern's matches', a
  `where`'s boolean, and for `as_update` a dict of them. `dtype` is
  None where the type can't be told: a path the schema has nothing at,
  concrete or a pattern, or a select of `*`. It binds another build as
  `r.typed(column, dtype)` does, with no session read; a None type reads
  as nulls. `TypedColumn` is now a namedtuple.
- A binding named for one of `build`'s own parameters is spelled with a
  trailing `_`: `schema_=30` binds `$(schema)`, and `schema__` binds
  `$(schema_)`. This covers `fragment`, `schema` and `typed` in
  `sparkize`'s `build`, `df` in its `rows`, and `sql` and `paramstyle`
  in `sqlize`'s `build`.

## [0.57.3]

### Documentation
- The README's comparison with glom, jmespath and pydash is brought up
  to date: glom and jmespath both take dot notation, jmespath has
  wildcards and comparison operators, and glom has filters, comparisons
  and `And`/`Or`/`Not`. Near misses are marked partial with the API
  named. New rows cover immutable updates, streaming over generators,
  SQL and Spark translation, a command-line tool, a language-independent
  spec, compiled wheels, and each library's runtime dependencies.

## [0.57.2]

### Fixed
- A list, set or dict bound to a substitution no longer raises
  `TypeError: unhashable type` when the path is parsed: `a=$(b)`
  compares with the bound list, and `a|in:$(b)=True` tests containment
  in it, or in a bound dict's keys, which need not sort against each
  other.

## [0.57.1]

### Added
- `sparkize` reads a path under a `Column` the caller holds: a
  substitution at a read's head, `$(item).id`, is bound in `build` to a
  Column, which the path then reads from, or to a column's name.
  `r.typed(column, dtype)` (`dotted.translators.spark.typed`) carries
  the type of a Column no session resolves, a higher-order function's
  lambda argument, and works for any Column binding (#83).

### Fixed
- `sparkize`: a `Column` bound at a path's head with `bindings=` is read
  from; it was taken for a column's name and read NULL. A Column where
  a name is needed (a write's column, a table, a filter key) raises
  (#83).

## [0.57.0]

### Added
- Streaming reads: `iget`, `ipluck` and `iexpand` read through a one-shot
  iterator (a generator, a `map`, a cursor). A pattern iterates what it
  reads and yields one match at a time, drawing from the iterator only as
  far as it is asked: `iget({'rows': gen}, 'rows[*&x=1].y')`. A dict-like
  is read through its own `items()`, a sequence or iterator through its
  `__iter__`. A slice of an iterator is an `islice` of it and a slice
  filter of one a generator, read with a following `[*]`. An index, or a
  slice from the end, does not match an iterator and does not draw from
  it. An iterator is read once: a path that reaches it twice finds it
  empty the second time.
- `iget_multi`, `ipluck_multi` and `iexpand_multi`, the streaming forms of
  `get_multi`, `pluck_multi` and `expand_multi`. `iget_multi` is flat:
  every match of every path in one stream.
- `iter` as a type restriction name, a one-shot iterator: `*:!iter`.

### Changed (breaking)
- `unique=False` replaces `duplicates=False` on `pluck`, `expand`, their
  `i` and `_multi` forms: every match is yielded, and
  `unique=True` gives each path once. `pluck` and `expand` no longer
  dedup by default. `duplicates=` is removed.
- `iget`, `ipluck` and `iexpand` read through an iterator, which yielded
  nothing before. `get`, `has`, `pluck`, `expand` and the writes are
  unchanged, and never draw from one.
- `walk` and `walk_multi` are removed: call `ipluck` and `ipluck_multi`.

### Fixed
- An iterator is no longer taken for a set: a set pattern in a value
  guard no longer matches, and so consumes, a generator.
- An OR filter keeps an object that sits at several positions of a
  list at each of them. It tracked matches by identity, so
  `get([d, d], '[*&x=1,x=2]')` gave `d` once, the slice filter
  `[x=1,x=2]` likewise, and `remove` left the repeats behind.

## [0.56.2]

### Added
- `sqlize` and `sparkize` write through groups, as dotted's `update`
  does: `(a, b)` writes each branch where it matches, on the node the
  branches before it wrote, and builds the last concrete one where none
  does; `(a&b)` writes every branch, where each matches or can be built;
  `(a, b)?` writes the first that matches; a cut ends the branches after
  one that matched. So `emails[(*&email="x"#, +)]` writes the email
  that's there, else appends one, and `(name.~first#, name.first)` sets
  `first` only where it's missing. A soft cut in a write, and a group at
  the top of a path, still raise (#75).

## [0.56.1]

### Added
- `sparkize`'s `r.as_update(value)`, the write of `value` at a column
  path's matches as dotted's `update` does it, as `sqlize`'s
  `as_update` writes it: `build` makes it a dict for `df.withColumns`,
  `df.withColumns(r.build(r.as_update('admin'), schema=df.schema))`.
  Each node is written by its Spark type: a struct's field takes the
  written value's type, a map's values and a list's elements share one.
  Where Spark can't hold what dotted writes, as a null struct dotted
  makes a dict of fewer keys, or where dotted's update raises, the job
  fails with a `dotted update: …` message. Groups, `!`, `**` and slices
  in a write raise, and a slot on a str fails the job, as in `sqlize`
  (#75).

### Fixed
- `sqlize`'s `as_update` writes nothing under `~` at a string, and
  nothing for `.*` at an array or a string, as dotted's update does;
  it failed.

## [0.56.0]

### Added
- `sqlize` and `sparkize` translate `,` and `&` groups anywhere in a
  path, and a path that goes on after a group:
  `event.(data, data.components[*]).(amount, reporting_amount)`. A
  group matches as `get` does: each branch's matches, the path after
  the group run on from each; an `&` group only where every branch
  matches, at each node it is at, so `users[*].(age >= 30 & active =
  True)` needs one user who is both. `sqlize` reads each branch's
  matches in turn (`UNION ALL` in `r.lateral`); `sparkize` joins the
  branches' matches with `concat`.
- `sqlize` and `sparkize` translate first-match groups, `(a, b)?`: the
  first match of the first branch to have one, the branch alone, the
  path after it run on from that match, at each node the group is at.
  A guard after the group tests that match: `data.(users[*], user)?.age
  >= 30` is the first user's age, or `user`'s where there are none.
  Both take the first in dotted's order at each node.
- `sqlize` and `sparkize` translate a cut, `#`, at each node the group
  is at: after `(a#, b)`'s `a` reaches something, `b` isn't tried
  there. `sqlize` reads `b` only at the nodes where `a` reaches
  nothing; `sparkize` adds `b`'s matches only where `a` found none.
  A cut in a conjunction leaves the branches after it unneeded.
- `sqlize` and `sparkize` translate a soft cut, `##`: in `(a##, *)`,
  `*` skips what overlaps `a`'s matches, at each node, folded in order
  as dotted does, so `((a.b, a, a.d)##, *)` keeps `a.d`, the `a` it
  overlaps having been dropped. `sqlize` folds the branches' matches,
  read with their paths, with a recursive query; `sparkize` reads them
  as (path, value) structs and folds them with `aggregate`. An aligned
  op under a soft cut raises.
- `sqlize` and `sparkize` read a group at the top of a path,
  `(title, author)`, or after a table search's row step,
  `books[*](.title, .author)`, over the row's columns as one value: a
  `jsonb_build_object` of the columns its branches name in `sqlize`, a
  struct of them in `sparkize`. Every kind of group, cut and soft cut
  matches there as at any node, and `select` is its matches; a group
  of guards keeps its plain `where`. Such a group had a `where` only,
  raised where a branch had no predicate, and raised with a path after
  a first-match group.
- Under `root='table'`, `sqlize` reads a negation over the row's
  columns, `books[*](!.title)`, as the complement among all of them,
  from the table's whole row, `to_jsonb(books)`. It raises in a column
  path and in a search of an unnamed table, which have no row to read
  whole. `sparkize` reads it from the struct of all the columns the
  schema has.
- A group as a table search's row step, `books[(*&a=1, *&b=2)]` or
  `books([*&a=1], [*&b=2])`, in `sqlize` and `sparkize`: each branch's
  rows in turn, a row both reach twice, as dotted yields them, the path
  after the group run on from each. The group reads the table as one
  node: a cut holds over the table, a soft cut skips the rows an
  earlier branch yielded, a first match is the first branch's first
  row, an `&` yields only where every branch reaches a row, and
  `books(![*&a=1])` is the rows `[*&a=1]` doesn't reach. `sqlize`
  gives the rows as a derived table in `r.from_`; `sparkize` reads them
  from the table's DataFrame with `r.rows(df)`. Raises for an unnamed
  table in `sqlize`, a branch past its row step, and a soft cut or
  negation over rows an index picks.
- `r.from_` is set on every `sqlize` table search: the table, quoted
  where it needs it, or a group of row steps' rows. Select from it
  rather than `r.table`. `sparkize`'s `r.rows(df)` is `df` for a
  search without such a group.
- `sparkize` reads `**`, `**+`, `.*` and `[*]` over a struct's fields,
  and slices, `[1:3]`, `[::-1]`, which need the schema `build` now
  takes. A `**` with depths or accessors still raises.
- `sqlize`'s `r.as_update(value)`: the write of `value` at a column
  path's matches, as `update` does it, for an `UPDATE ... SET`:
  `'UPDATE items SET ' + r.as_update('admin')`. `value` goes at each
  match; along literal keys and slots the nodes the path lacks are
  built, a null one replaced, as `update` builds them, and a slot past
  the end appends; a pattern, filter or guard writes only what is
  there and passes; `~` holds a segment back; `[+]` appends, and
  `[+?]` where the array doesn't hold the value, as Python's `in`
  tells. A value is a literal, sent as a parameter, or a `Raw` / `Col`
  expression; a transform at the end of the path applies to a literal.
  Where `update` raises, the query fails with a `dotted update: …`
  message. Groups, `!`, `**` and slices in a write raise, as does a
  table search's write; `sparkize` has no `as_update` yet.
- Cuts in a conjunction, by `get`, `update` and `remove` alike, at
  each node: in `(a#&b)`, once `a` matches, `b` isn't tried; in
  `(a##&*)`, `*` skips what overlaps `a`'s matches, a branch the soft
  cut covers whole adding nothing but still matching.

### Changed
- `sparkize` reads as dotted reads, each node by its Spark type, a
  struct and a map as a dict and an array as a list, as
  `row.asDict(recursive=True)` hands them to Python; it read every node
  as Spark's own extraction and comparisons do. `build` takes the
  DataFrame's schema, which says what each node is, and raises without
  it: `r.build(r.where, schema=df.schema)`.
  - a key reads a struct's field or a map's value, `.0` an array's
    element, a string's character or a map's value at the int key 0;
    a key on an array of structs no longer reads every element's
    field. A struct's null field is there, a None, and a map's missing
    key isn't: `= None` matches the one, not the other.
  - a comparison goes as Python's does, by the values' types, exactly:
    `True == 1`, an int never equal to `0.1`, a `DECIMAL` `0.1` not the
    float `0.1`, a string and a number unequal and unordered where
    Spark cast, a NaN ordered nowhere; `!=` holds for a null, and
    `< None` is false where it raised.
  - a regex fullmatches `str()` of the value, written in Java's syntax
    as Python reads it; `rlike` searched, so `/^act/` no longer finds
    `'active'`. `|int`, `|float` and `|str` run as dotted's, where they
    were casts; `|bool` and the rest raise.
  - `[*]` reads a map's values, a struct's fields and a string's
    characters; `.*` a struct's fields; a slice filter,
    `users[active = False]`, the filtered list as one value; `*?` its
    first match, None included.
  - a `Column` binding compares by its type, read in the active
    session; a Python one as Python compares it.
  - a path with no pattern in it, `data.a|int`, selects its one value,
    not an array.
  - where dotted raises, or its answer is a Python repr, the job fails
    with a `dotted: …` message. A `select` whose matches can be of
    more than one type raises at `build`: a Spark array holds one.
- `sqlize` reads a JSONB column a step at a time, as dotted's walk
  does, and compares as dotted compares; it read it with JSONPath,
  whose lax mode and casts gave other answers:
  - a guard compares by the value's type: a number with a number or a
    boolean (`True == 1`), a string with a string in code-point order,
    any other pairing unequal and unordered, so `'30' >= 30` is false
    where a cast raised; `!=` is `=`'s negation, and `< None` is false;
  - a guard tests a value that's there: a missing key is neither
    `= None` nor `!= 1`;
  - a regex fullmatches `str()` of the value, so `/^a/` no longer
    finds `'active'`; on a SQL column too, `~ '^(?:…)$'`, where `!=`
    now holds for a NULL, `IS DISTINCT FROM`;
  - a key reads an object's member, an int an array's element or a
    string's character, never a member; `[*]` reads an object's values
    and a string's characters too; `*?` reads its first match alone;
  - a slice filter, `users[age >= 30]`, reads the filtered list as one
    value, there even when empty;
  - a filter keeps a node that is an object whose key compares, so
    `[*&x!=1]` keeps one with no `x`; a `!` filter holds for a NULL;
  - a guard's `int`, `float` and `str` transforms run as dotted's;
    other transforms, and any with arguments, raise where they were
    ignored;
  - a substitution compared inside JSONB is sent as its JSON text,
    cast to `jsonb`, and compares by its bound type; a list or dict
    bound there raises in `build`, as dotted raises;
  - where dotted's answer is a Python repr, `str()` of an array or
    object, the query fails with a `dotted: …` message;
  - `r.where` is an `EXISTS` over the walk and `r.lateral` its
    matches, with no `jsonb_path_*` call; numbers and booleans are
    inline, and no parameter is cast. A `**` with depths or accessors,
    `**:2`, raises.
- A one-branch group's cut is on the group it's in, as parentheses
  alone don't make a group: `((a#)&b)` is `(a#&b)`, and `((a#), b)` is
  `(a#, b)`, which gave `(1, 2)` on `{a: 1, b: 2}` and gives `(1,)`. A
  trailing comma, `(a#,)`, keeps the group and its cut.

### Fixed
- `update` with a key on a str, list or tuple, `a.b`, raises
  `TypeError: Cannot update str by key 'b'`, as on an int; it built
  `'<itertools.chain object …>'` or a list of pairs. A slot past the
  end of a str appends, `'xyz'` to `'xyzV'`, where it appended a
  generator's repr. A key wildcard on a list, `a.*`, writes nothing, as
  a read there matches nothing, where it raised `IndexError`. The rest
  of the fallbacks for immutable nodes is #72.
- A first-match group's cut assembles: `(a#, b)?` assembled as
  `(a,b)?`, which parses without the cut.
- A cut, `#`, ends only its group's later branches, at each node the
  group is at, as `update` and `remove` already read it (#71). `get`,
  `pluck` and the other walks ended the whole walk at the first cut,
  so `x[*].(a#, b)` over `[{a: 1}, {a: 2, b: 9}, {b: 3}]` was `(1,)`;
  it is `(1, 2, 3)`, each element's `a`, or its `b` where it has none.
- A group of guards, `data.(a = 1, b = 2)`, selects its matches, as
  `get` gives them, not the node the group is at. Its `where` is
  unchanged.
- `!` groups translated to SQL `NOT` and Spark `~`, which is not what
  they mean: `!` is the complement of what its path matches, so
  `data.(!(status = "banned"))` matches `x` in `{"status": "banned",
  "x": 1}`. `sqlize` and `sparkize` now yield that complement, the
  largest subtrees that hold no match, as dotted does: `sqlize` with a
  recursive query over the children the matches run through, and
  `sparkize` level by level to the depth the negated path reads, over
  a struct's fields, a map's entries and an array's elements. A
  negation reaching any depth raises in `sparkize`.
- `sqlize` reads a bare wildcard filter key, `[*=1]`, as any member;
  it read a key named `*`.
- `sqlize` and `sparkize` raise `TranslationError` on inputs they
  translated to something else: an append (`[+]`) or a concatenation
  as a path segment, a wildcard guard value (`a=*` compared `a` with
  the string `"*"`), and an unresolved substitution in a filter key
  (`[$(k)=1]` read the key `k`).

### Changed
- Ops, matchers and filters reach the translators through hooks: each
  class names its own with `translated(translation, *args)`, and a
  translation reads each kind it supports in a `translators.core.Hooks`
  subclass, a kind it doesn't raising in that subclass's `other`.

## [0.55.5]

### Fixed
- `match` and `match_multi` honor `strict=True`, which they took and
  ignored: a key pattern matches only a key, a slot pattern only a
  slot, an attr pattern only an attr, as strict mode does for `get`.
  `match('[*]', 'table', strict=True)` and `match('*', '[0]',
  strict=True)` are `None`. `**` reads keys, so under strict it
  consumes only key segments; `*(.*,[*])` reads both.

## [0.55.4]

### Changed
- A `match(..., groups=...)` capture is the path's segment as the path
  writes it, accessor, filters, value guard and transforms included:
  `match('*[*].*', 'lots[*&a=1].d', groups=True)` captures
  `('lots', '[*&a=1]', 'd')`, and `[3]` captures `'[3]'`, not `3`.
  A filtered pattern segment, `*&id=*`, captures once, the whole
  segment, and a negation, `(!a.b)`, captures the segments it consumed
  as one.
- `translate`: a `$N` that is a whole segment, `.$0` or `[$0]`, becomes
  the captured segment, its accessor included:
  `translate('bye[3]', {'bye[*]': 'gone.$0'})` is `'gone[3]'`.

### Fixed
- Under partial matching, a pattern with `**` (or a group on either
  side) drops no part of the path: the last capture runs to its end,
  `match('**.b', 'a.b.c', groups=True)` captures `('a', 'b.c')`.
- A value-guarded path segment, `a=1` or `a.b!=1`, matches an
  unguarded pattern, as a filtered one does.
- A whole-list slice, `a[]` or `a[:]`, matches a slice filter,
  `a[x=1]`: the filter only narrows the list. A partial slice, `a[1:]`,
  still does not.
- `a&x=1.b` parses as `(a&x=1, b)`: a dot in a number needs a digit
  or an exponent after it (`1.5`, `1.e5`), so the dot starts the next
  segment instead of ending the float `1.`. `a&x=1.` and `[1.]` no
  longer parse.

## [0.55.3]

### Added
- Table search in `sqlize` and `sparkize`: `root='table'` reads a
  path's leading keys as a table's name, a row step (`[*]`, `[*&…]`,
  `[n]`, `[a:b]`, a slice filter `[…]`) as WHERE / offset / limit, and
  the rest as a column path under each row.
  `sqlize('books[*&author="kafka"].title', driver=..., root='table')`
  gives `select='title'`, `where='author = $1'`, `r.table='books'`.
  `r.table`, `r.offset` and `r.limit` are plain values on both
  resolvers, outside the Mapping; the caller assembles the query.
- A path that starts with a row step (`[*&author="kafka"]`, `[0]`)
  searches an unnamed table under either root.

### Fixed
- A leading index, `[0]`, no longer translates as the column `"0"`.

## [0.55.2]

### Added
- `dotted.set_type_cache(False)` disables the per-type cache behind the
  `get` fast path. Returns the previous setting.

### Performance
- The `get` fast path decides how a node is read once per type, by its
  interface (`keys()`, then its `get()`; lists and tuples by index), and
  calls the type's own `get()` directly, so a dict-like costs one cache
  lookup and one call per step.

## [0.55.1]

### Changed
- The `get` fast path takes any dict-like (`ChainMap`, dict subclasses,
  `Mapping`s), duck-typed as the full traversal does, and no longer
  falls back to it for them.

## [0.55.0]

### Added
- `iget`, `iexpand` and `ipluck`: `get`, `expand` and `pluck` as
  generators. A concrete path yields too: `iget` its one value, or the
  default when it is missing, and `ipluck` its one pair, or nothing.
- `duplicates=False` on `expand`, `pluck`, their `i` and `_multi` forms:
  `duplicates=True` keeps a path a pattern reaches more than once.
  `pluck(d, '(a,*)', duplicates=True)` gives `('a', 1)` twice.

### Changed (breaking)
- `walk` is `ipluck` and `walk_multi` is `pluck_multi`, so they dedup;
  `duplicates=True` gives the old behavior.

## [0.54.0]

### Added
- `+` after a pattern aligns it to the input: each match yields at least
  one result, the default where the rest of the path finds nothing.
  `get([{'hello': 'there'}, {}], '[*+].hello')` is `('there', None)`.
  Works on `[*+]`, `*+`, `/re/+`, `**+` and `*key+`; `get`, `getter`,
  `pluck` and `expand` fill, with `pluck` and `expand` reporting the
  match's path followed by the rest of the path as written. `update` and
  `remove` treat it as the plain pattern. `sqlize` runs the rest of the
  path under each match in a `LEFT JOIN LATERAL ... ON TRUE`, and
  `sparkize` fills each match's empty result with a null, so the fill
  is NULL there; `where` keeps the rows with a match.

## [0.53.0]

### Changed (breaking)
- `!` negates the whole path: `!P` yields the largest subtrees that
  hold no match of `P`. On `{'metadata': {'modfin': {...}}, 'stuff': 7}`,
  `!(metadata.*)` is `stuff`, where it was nothing; `!(a.x)` splits `a`
  and yields its other keys. `!a.b` is `!(a.b)`, so it no longer negates
  `a` and continues into `b` — that reading is written `(!a).b`.
- The complement is of what `P` actually matches, so `!(a#,b)`,
  `!(a,b)?` and `!(a&b)` exclude only the branches the cut, first-match
  or conjunction lets through.
- A guard, filter, type or transform after a negation applies to what
  it yields: `!a.b=5` is `(!a.b)=5`, where it was `(!a).(b=5)`.
- `update` and `remove` through `!P` write each subtree of the
  complement; `remove(obj, '!P')` keeps `P` and the containers on the way
  to it, and `remove(obj, '!P', val)` removes only values equal to `val`.
- A `?` group picks its first match, then what follows acts on it, as
  with `*?`: `(a,b)?.c` is `.c` of the first of `a`, `b`, and
  `(a,b)?=5` is that match if it equals 5, so `(*)?=5` is `*?=5`. They
  were the first of `a.c`, `b.c` and of `a=5`, `b=5`; write those
  `(a.c,b.c)?` and `((a,b)=5)?`. `assemble` keeps the postfix outside
  the group.
- A group with one branch and no pattern in it is not a pattern:
  `(a)`, `(a.b)` and `(a).b` are the same as `a`, `a.b` and `a.b`, so
  `get` returns the value where it returned a 1-tuple. Groups with more
  than one branch, a pattern inside, or `!` are patterns as before.
- `~` on a group applies to every segment in it and to nothing after
  it. `update` through `~(a.b).c` now writes `.c`, as `~a.b.c` does; it
  wrote nothing.

### Added
- A trailing comma makes a one-branch group a pattern, as in a Python
  tuple: `get(d, '(a.b,)')` is `(value,)`.

### Fixed
- `remove` through `~(a.b)` removed `a.b`; it now leaves it, as `update`
  does. A soft-cut branch under `~` is held back on `remove` as on
  `update`.
- A missing `&` branch with a filter anywhere in it is no longer created
  on `update`; only a filter on a leading key was checked.

## [0.52.0]

### Added
- `sparkize(path, *, flavor, bindings=None)` — *under development*:
  the Spark counterpart of `sqlize`, translating a path into PySpark
  `Column` expressions over native struct, array and map columns.
  `r.where` / `r.select` are `ColumnFragment`s (composable with `&`,
  `|`, `~`); `r.build(fragment, **bindings)` makes the Column, so
  `$(name)` substitutions bind late as in sqlize. Pattern paths
  (`[*]`, a map's `*`, bracket filters) use `exists` / `transform` /
  `filter`; `**` and `*` over struct fields raise `TranslationError`.
  `'pyspark'` is the only flavor. New `spark` extra (`pyspark>=3.4`);
  translation itself never imports pyspark.

### Changed (breaking)
- Package `dotted.sql` → `dotted.translators` (`dotted.sqlize` and the
  top-level re-exports are unchanged). `dotted.sql.pg` is now
  `dotted.translators.sql_pg`; `Raw`, `Col`, `driver` and `drivers`
  import from `dotted.translators`.

### Internal
- The walk over a path's ops moved out of `PostgresMixin` into a
  target-neutral `Translator` (`dotted.translators.core`), which
  `PostgresMixin` now subclasses, supplying hooks. SQL output is
  unchanged.

## [0.51.2]

### Added
- `getter(path, ...)`: a read of `path` as a callable `obj -> value`,
  returning what `get(obj, path, ...)` would, with the parse, the
  resolver's `lex`, `fold` and `literals` and the fast-path decision
  settled once when it is made, so repeated reads skip `get`'s setup.

### Fixed
- On `get`'s fast path, a resolver answering a reference in a trailing
  transform's argument saw `settings.strict` as `False` whatever the
  call's `strict`.

## [0.51.1]

### Added
- `ReferenceResolver.lex` is offered a bare transform argument too,
  `|sub:taken`, in the position `'transforms'`. Answering `None` leaves
  it the plain string it was.

## [0.51.0]

### Added
- `ReferenceResolver.lex(text, position)`, a parse-time hook for the
  tokens dotted's grammar cannot read: a slot, `merged[k]`, a slice
  bound, `items[:n]`, a filter value, `[*&cur=lot.cur]`, or a guard
  value, `a=k`. A dotted name is one token. It answers with dotted text
  read in the token's place (`'$$(k)'`), `None` to leave the
  `ParseError`, or raises to fail the parse at the token. Tokens dotted
  reads are never offered; `literals` remaps those at run time. `parse`
  takes `resolver=`, and the calls taking one parse with it (#66).

## [0.50.0]

### Changed
- **Breaking**: `[+]` and `[+?]` are the slot past the end, so nothing
  is ever there to read. `get` through them is the default, not the
  last item (use `[-1]`); `has` is `False`; `setdefault` always appends,
  `[+?]` only when the value is absent, and returns the value it set;
  `remove`, `pluck` and `expand` through them find nothing; a guard on
  them, `[+]=2`, never passes.
- In an update, a group branch holding `[+]` always applies, since a
  write to it always does. `[(*&k=1, +)]` updates the match and appends,
  as before, and `(a, b[+])` now appends to `b` when it is empty too;
  with a cut, `[(*&k=1#, +)]`, the append is still the fallback.

### Fixed
- `update` through a softcut group with an append branch,
  `[(*&k=1##, +)]`, raised `AttributeError` once the filter matched.

## [0.49.4]

### Fixed
- `update` through `~` around a filtered or recursive op,
  `[(~*&k=v#, +)]` or `~*a.x`, raised `TypeError` once something
  matched (#65). It now keeps what the `~` matches as it is and, as
  elsewhere, still updates the path after it: `[(~*&k=1#, +)].x`
  updates `x` in the matching items.

## [0.49.3]

### Added
- A slice bound may be a reference or a substitution: `b[:$$(i)]`,
  `b[$(n):]`, `b[$0:$1]`, `b[::$$(step)]`. It resolves as a slot's does,
  so `b[:$$(i)]|sum` is a running total with `i` bound per element
  (#64). A reference that does not resolve matches nothing.
- A reference may hold parentheses of its own: `$$()` runs to the `)`
  that closes it, so a group or a pack works inside, `$$(a.(b,c))`,
  `$$((a[*];))`. A `)` inside quotes does not count.
- A reference inside a container value, `=[1, $$(x)]`, `={"k": $$(x)}`,
  `="ab"...$$(x)`, `=(1, $$(x))`, resolves as a whole guard or filter
  value does. One whose path is a pattern branches the container, once
  per value; pack it, `$$((x[*];))`, to compare with the tuple instead.
  In a string or bytes glob it must resolve to `str` or `bytes`, else
  `TypeError`; `$$(x|str)` coerces.
- A reference in a filter key part, `[*&$$(field)="bob"]`,
  `[*&tags[$$(^^i)]="b"]`, `[*&xs[:$$(^^n)]=[1]]`, resolves against the
  node that part is looked up in, as `^`; in the first part that is the
  item. A pattern reference tries each key it resolves to.

### Fixed
- An unresolved substitution inside a container value, `=[1, $(x)]`,
  makes the path an unresolved template, so `get` and the rest raise
  `TypeError` as for any other unresolved `$N`, rather than matching
  nothing.
- Resolving a recursive op's substitutions, `**&x=$(v)` or
  `*($(k), [*])&x=1`, now resolves those in its filters, keeps the
  filters, and keeps `*?`/`**?` first-match. `is_template` and
  `is_reference` see a recursive op's accessors and filters, so an
  unresolved `$N` there raises and a `$$(^^…)` gets its parents.
- Resolving `$N` in a string or bytes glob no longer turns a `$$(path)`
  part into the literal text of its path.
- A slice's repr shows its step, `[1:5:2]`, rather than repeating its
  stop.
- `make native` on macOS, and on Linux from Python 3.14: `setup.py`
  runs `setup()` under a `__main__` guard, since Cython's spawned
  workers import it again.

## [0.49.2]

### Added
- `ReferenceResolver.literals` may name the positions a resolver is
  offered plain tokens in, as a list or tuple of `'segments'`,
  `'transforms'`, `'guards'` and `'filters'`. A host whose variables are
  sigiled arguments, `|add:^fee`, leaves `'segments'` out and no longer
  pays a call per key (#63); `get` then keeps its fast path for a plain
  chain of keys. An unknown name is a `ValueError`. `True` and `False`
  are unchanged.
- `ReferenceResolver(literals=...)` sets `literals` per instance,
  overriding the class's, so a resolver need not be subclassed only to
  change it. A subclass with its own `__init__` passes it on with
  `super().__init__(literals)`.

## [0.49.1]

### Documentation
- The README describes a reference, `$$(expr)`, as an inline evaluation
  expression: the dotted expression inside, transforms included, is
  evaluated during traversal and its value stands where it is written. In a
  transform argument, guard or filter value that is the value itself; in an
  access position it is the key looked up.

## [0.49.0]

### Added
- Packing: a `;` just inside either paren of a group, `(a,b;)` or
  `(;a,b)`, makes the group yield its matches as one tuple instead of
  one by one. The group keeps its kind, `(a&b;)` packs both or nothing,
  `(a#,b;)` what the cut lets through, `(a.*;)` a one-branch group, and
  nothing matched packs to `()`. The tuple is one value, so a packed
  path is not a pattern and a transform after it applies once, which is
  how an aggregate over a pattern is written: `(a.*;)|sum` is one
  number, `items[*].(p[*];)|sum` one per item. Guards compare the
  tuple, `(a.*;)|sum>2`, and the path may continue into it,
  `(a.*;)[0]`. A packed group may lead a filter key, running from each
  item: `items[(p[*];)|sum>2]` filters by an aggregate over the item.
  `update` and `remove` through a pack raise `ValueError`; the SQL
  translator raises `TranslationError`.
- `|sum` and `|mean` transforms, on any container value.

### Changed
- **Breaking**: `;` is a reserved character. Quote a key that contains
  one: `"a;b"`.

### Fixed
- On the compiled engine, groups and filters compared by identity, so
  `parse('(a,b)') == parse('(a, b)')` was `False` there and `True` on
  the Python engine. A compiled class that defines `__hash__` alone
  does not inherit `__eq__`; `OpGroup` and the filter classes now
  spell theirs out.

## [0.48.1]

### Fixed
- A sigil token in a transform argument, guard value or filter value may
  carry a dotted path: `|min:$amount.value`, `=^lots.taken`. It is one
  string, offered whole to a resolver with `literals = True`, and the
  literal string without one. `$amount.value` was a `ParseError` there
  and `^lots.taken` a raw string no resolver saw, so the transform
  failed silently (#60). In a segment the dot still separates segments.

## [0.48.0]

### Added
- `dotted.ReferenceResolver`: what a reference means at run time, as a
  class a host subclasses. `resolve(ref, settings, node, parents)` is
  called for every `$$(path)` a traversal meets, in an access position,
  a transform argument, a guard or a filter value; `super().resolve` is
  dotted's own reading. With `literals = True` it is offered every plain
  token in those positions too, so a host sigil such as `$sel` can be a
  variable. `fold(segments)` is called once per path with its segment
  strings and folds runs of them into pre-resolved keys, so a
  multi-segment host variable, `$amount.value`, is one name. Pass a
  resolver as `resolver=` to `get`, `update`, `remove` and the other
  traversal calls, or install one for the process with
  `dotted.set_resolver(r)`; `get_resolver()` reads it back.
  `UnresolvedReference` is exported for resolvers to raise.
- `Dotted.segments()`, each segment's plain value with its wrappers
  aside, and slicing a parsed path, `ops[1:]`, gives a path.

## [0.47.2]

### Added
- `$str`, a `$` before a word, is a plain string wherever a key, guard
  value or transform argument may stand, as `^str` already was. It was a
  `ParseError`. `$0`, `$(name)` and `$$(path)` are unchanged.

## [0.47.1]

### Added
- The `coalesce` transform: `n|coalesce:0` is `n`, or 0 when `n` is
  `None`. Several fallbacks take the first that is not `None`, so a
  reference may stand in first: `n|coalesce:$$(defaults.n):0`.

## [0.47.0]

### Added
- References resolve in transform arguments, guard values and filter
  values: `n|add:$$(config.offset)`, `*>$$(limit)`,
  `users[*&name=$$(selected)]`. `$$(path)` is the root as before;
  `$$(^path)` is the value being transformed or compared, `$$(^^path)`
  the node holding it, and so on up. A reference that does not resolve
  matches nothing, as in an access position.

### Fixed
- A `$(name)` substitution in a transform argument resolved through
  `bindings=` is handed to the transform as its value; it was handed as
  the parsed wrapper, so the transform failed and returned the value
  unchanged. `null`, `true` and `false` arguments are likewise unwrapped.
- A reference as a guard or filter value raised `AttributeError`.
- A value guard after an attribute access, `o@name=5`, or after a group,
  `(a,b)=5`, raised `ValueError` when parsed.
- A value guard under `~` did not hold for writes: `~a=1` raised
  `TypeError` on `update` and `remove`, and `[~0]=1` mutated.
- `!a.b` yielded the complement of `a` and dropped the `.b`; it now
  continues into `b` from each key other than `a`.

### Changed
- Precedence, tightest first: access ops and `:type`; `!`; then guards,
  filters and transforms; then `&`; then `,`. A guard, filter or
  transform applies to the whole expression on its left. After a
  parenthesized `,`, `&` or `?` group it is shorthand for writing it on
  every branch: `(a,b)=5` is `(a=5,b=5)`, `(first&last)>5` is
  `(first>5&last>5)`, `(a,b)|int` is `(a|int,b|int)`, which is also how
  `assemble` writes them. After `!` it applies to what the negation
  yields: `!a=5` is `(!a)=5`, the non-`a` values equal to 5, where it was
  `!(a=5)`; that reading now needs the parentheses. `a,b|int` transforms
  only `b`. `@attr=value` is a value guard like `key=value`, honored by
  `update` and `remove`.
- `:type` tests the value a path yields, not the node it is applied to:
  `x:int` is `x`, when its value is an `int`, a type guard beside `=value`
  at the same level, so `(a|int):int` types a transformed value and
  `*:dict` is the values that are dicts. It tested the container, so
  `x:int` on `{'x': 3}` was `None`. A restriction on the container moves
  one segment earlier: old `a.b:dict` is new `a:dict.b`, and
  `*[*]:!(str, bytes)` is `*:!(str, bytes)[*]`.
- Every op owns its transforms: `a.b|int` carries `int` on `b`, so a
  transform can sit inside a group and `expand`, `pluck` and `unpack`
  write it back on each concrete path. `Dotted.transforms` is the
  trailing op's, read-only. The match-only transforms of a guard or
  filter, `a|int=5`, are its `guard_transforms`.
- For development: the `.pxd` files cimport `dotted.base` by its full
  name, which the compiler's dependency scanner follows, so a change to
  `base.pxd` rebuilds every compiled module that depends on it. Written
  as `from . cimport base`, the dependency went unseen and stale modules
  warned about a changed `DepthStack` size.

## [0.46.1]

### Changed
- Each compiled wheel is built and tested in its own CI job, so a
  release takes minutes rather than the better part of an hour. The CLI
  tests write their input files under pytest's `tmp_path`, which
  Windows accepts.

## [0.46.0]

### Added
- The engine compiles to C. Wheels for CPython 3.11-3.14 on Linux
  (glibc and musl, x86_64 and aarch64), macOS (Apple Silicon) and
  Windows carry the compiled engine; every other Python installs the
  same code as pure Python from the universal wheel. `DOTTED_NATIVE=0`
  in the environment runs the Python engine regardless;
  `dotted.native.active()` says which is loaded. Wildcard reads are
  about 2.9x faster than 0.45.1 compiled and writes about 3.5x; pure
  Python is faster too, writes by about a third.
- For development: `make test` and `make bench` run both engines,
  `test.python`/`test.native` and `bench.python`/`bench.native` one;
  `make test.wheel` runs the suite against a wheel built from the
  source distribution.

### Changed
- The `all` extra now means all of them: `formats` and `copium`. It was
  an alias for `formats`, deprecated since 0.44.9.
- A concrete key present in a node is no longer looked for among the
  node's keys to return the node's own key object: it matches as
  written. Concrete writes and `expand`, `pluck` and `unpack` on a
  concrete key cost the same wherever the key sits in a large dict
  (`update` of the 996th key of 1000: 11.5us to 3.3us compiled). The
  one visible difference: a rendered path shows the key as written
  where the node spells it differently but equal, `users.1` for a key
  `1.0`, `RED` for a `StrEnum` member.

## [0.45.1]

### Changed
- The extras no longer carry environment markers of their own. A marker
  ahead of the extra condition made pypistats list `copium` and `tomli`
  as hard requirements; only `pyparsing` is one. Two consequences:
  `pip install dotted-notation[copium]` now fails where copium cannot be
  installed (below CPython 3.10) instead of skipping it, and the `toml`,
  `formats` and `all` extras install `tomli` on Python 3.11+ as well,
  where it goes unused in favor of the standard library's `tomllib`.

## [0.45.0]

A performance release. Figures compare against 0.44.11 on a document of
1000 records, using `python -m benchmarks`.

### Performance
- `unpack()` no longer grows with the square of the leaf count. A soft
  cut compared every new path against every path already yielded; those
  paths are now indexed by their leading keys. A recursive op with a
  negative depth also recomputed each node's depth-to-leaf for every
  ancestor; a traversal now remembers it. 16,000 leaves: 382s to 0.21s.
- `unpack(project=...)` matches projections against the paths the walk
  already has instead of parsing each leaf path it generated.
- A concrete key is no longer found by comparing it against every key
  of the node: an absent key matches without a scan and a present one
  stops at the first match. `update()` looks each level up once, not
  twice. Concrete `update` and `remove` into a 1000-key dict take about
  70% less time.
- Writing paths out is cheaper: quoting no longer imports per call,
  tests for an integer by catching an exception, or scans characters in
  a Python loop. `pluck()` and `expand()` take about 40% less time.
- `setdefault`, `update` and `remove` with `AUTO`, `pluck`, `translate`,
  `match_multi` and `unpack` compile each path once per call.
- Pattern reads shed per-match layers that did nothing without filters
  or transforms: wildcard and recursive `get` take 15-21% less time,
  pattern `update` 30-40%.
- `build()` takes about 60% less time, `match_multi` 40%.
- Imports that ran inside hot functions are now at module level.

### Added
- `compile()`, an alias for `parse()`. Every API that takes a path also
  takes the compiled result.
- Benchmark cases for `unpack`, `translate`, `match_multi`,
  `setdefault`, filters, a late key and an absent key.

### Fixed
- A top-level key starting with `-` was written out bare, so it read
  back as an inverted path and `pack(unpack(obj))` lost it. Such a key
  is now quoted when it leads a path: `'-n'` with quotes, `#'-1'` for a
  negative number.

### Changed
- Paths returned by `pluck`, `expand`, `unpack` and `walk` quote a
  leading `-` key as above, and so do `match()` captures that begin
  with one. Keys elsewhere in a path are unchanged.
- A dict-like whose `in` disagrees with its `keys()` can see a present
  key reported as absent, since a concrete key is now tested for
  membership before the keys are scanned.
- `match()` without `groups` no longer assembles the unmatched tail of
  a partial match, so a hand-built path containing an op that cannot be
  written as text no longer raises there.

## [0.44.11]

### Changed
- `build()` copies its leaves with the standard library's
  `copy.deepcopy` even when copium is installed. copium 0.1.0 gets slow
  at small copies once it has copied something large in the same
  process ([copium#54](https://github.com/percolab/copium/issues/54)),
  which made `build` slower with the extra than without it. copium is
  still used for the whole-object copy made by `mutable=False`.

## [0.44.10]

### Performance
- `build()` and `build_multi()` keep the parsed paths they expand
  instead of assembling each one to a string and parsing it again. A
  pattern matching more paths than the parse cache holds (300) used to
  miss on every one; `build` over 1000 matches is about 35x faster.

### Changed
- Three edge cases of `build()` change with the string round trip gone:
  with `strict=True`, a trailing `[]` or `[:]` now creates the empty
  list where it was a no-op, and raises `TypeError` on a list root; a
  wildcard over keys that cannot be written as a path, such as `None` or
  `True`, now succeeds where it raised `AttributeError`.

### Added
- Benchmark suite: `python -m benchmarks` or `make bench`. Times reads
  and writes at two data sizes, and the copying cases under both
  `copy.deepcopy` and copium. Results can be saved and compared.

### Fixed
- `make` targets failed because the install rule depended on
  `setup.py`, removed in the move to `pyproject.toml`.

### Documentation
- README caveat for the `copium` extra: copium 0.1.0 gets slower at
  copying small objects once it has copied a large one in the same
  process. Reported upstream as
  [copium#54](https://github.com/percolab/copium/issues/54).

## [0.44.9]

### Performance
- Optional [copium](https://github.com/Bobronium/copium) support: a C
  implementation of `copy.deepcopy` with the same semantics. When
  installed, the copies made by `mutable=False` updates and removes and
  by `build()` use it (roughly 5-20x faster on plain nested data);
  otherwise dotted falls back to `copy.deepcopy`. Install with
  `pip install dotted-notation[copium]` (CPython 3.10+).

### Added
- `copium` extra, and a `formats` extra bundling YAML and TOML support.

### Deprecated
- The `all` extra. It is an alias for `formats` and will be removed in
  a future release.

### Changed
- When copium is installed the test suite runs every test function
  under both deepcopy implementations.

## [0.44.8]

### Added
- `match()` supports variadic ops on the *path* side. A group or
  recursive op in the path used to fall through to `None` (or match by
  accident, as `**` did); the path is now treated as the set of paths it
  denotes, and the pattern must *subsume* it — cover every expansion.
  Every branch of a path-side group must match, so
  `match('references.*', 'references.(a,b)')` matches while
  `match('*.*', '(a.b,c)')` does not (branch `c` is a segment short).
  Groups on both sides compose the two rules: some pattern branch must
  cover every path branch. A path-side recursive is covered only by a
  recursive pattern that subsumes it — `match('**', '*b')` matches,
  `match('*', '**')` does not. Conjunctions match on any branch (their
  expansions are the intersection); negations, denoting an open set,
  only by an identical negation or a bare wildcard.

### Changed
- A path-side group captures as one segment: itself, e.g.
  `match('references.*', 'references.(a,b)', groups=True)` gives
  `('references.(a,b)', ('references', '(a,b)'))`. When a variadic
  pattern consumes across the group boundary the group folds into that
  segment's capture, as nested patterns already do.
- Match dispatch is now per-op on both sides: variadic path ops
  implement `do_match_path` (the mirror of `do_match`), and segment
  coverage moved onto ops as `covered_by`, replacing the ad-hoc value
  extraction `Recursive.do_match` used to do.

## [0.44.7]

### Fixed
- `groups='patterns'` capture positions for variadic patterns: literals
  are now correctly excluded when the pattern contains a group or
  recursive op, so `translate`'s `$N` numbering counts pattern segments
  only, as documented. Previously `a.(x,y).*` numbered `$0='a'` (a
  literal), and `**.c` captured the literal `c`.

### Changed
- A group is one pattern segment: it captures the path segments its
  matching branch consumed as a single group, keeping `$N` positions
  stable across branches of different lengths. `x.(a.b,c)` matching
  `x.a.b` now captures `('x', 'a.b')` instead of `('x', 'a', 'b')`.
  Parentheses thereby act as a regex-like capture group: `x.(a.b)`
  captures `'a.b'` as one group where `x.a.b` captures `'a', 'b'`.
  Nested patterns inside a branch fold into the group's capture, as
  with `**`.

## [0.44.6]

### Added
- `match()` supports op groups: disjunction `(a,b)`, first-match `(a,b)?`,
  conjunction `(a&b)`, and negation `(!a)` now match paths instead of
  raising `AttributeError`. A path matches a group if it matches any
  branch followed by the rest of the pattern (a concrete path is only
  ever one branch's output, so Or/First/And all reduce to this);
  negation matches one segment its inner pattern does not.
  Multi-segment branches, nested groups, recursive ops inside branches,
  cut markers, and `groups=True` captures all supported.

### Fixed
- Wrapped variadic patterns in `match()`: `~(a,b)` (nop-wrapped group)
  silently matched nothing and `**=7` (value-guarded recursive) raised
  `AttributeError`; both now match.

### Changed
- Path matching is polymorphic: `base.match_ops()` dispatches to each
  op's `do_match`, which decides how many path segments it consumes
  (single-segment default; backtracking on `Recursive`; branch
  expansion on groups; `Wrap` delegates to variadic inners). The api
  layer no longer special-cases op types.

## [0.44.5]

### Performance
- Transforms no longer disqualify the get() fast path: `a.b|int`
  resolves via the direct-lookup chain and applies transforms on the
  hit (~7x faster than walk). Plain paths are unaffected; `is_simple()`
  semantics unchanged (still requires no transforms).

## [0.44.4]

### Added
- Module-level escape hatches: `dotted.set_simple_fastpath(False)` disables
  the get() fast path (everything goes through walk()), and
  `dotted.set_parse_cache(size)` resizes the LRU cache behind parse()
  (0 disables, None unbounded). Both return the previous setting.

### Performance
- `get()` fast path for simple paths (#58): a plain chain of literal
  Key/Attr/Slot accesses (`a.b`, `a[0].b`, `a@x`) resolves with direct
  dict/list/attr lookups, skipping the walk() machinery entirely. The
  chain is computed once at parse time and cached on the `Dotted`
  (`simple_chain`); unusual containers (dict subclasses, custom
  mappings) fall back to the full traversal.
- `Const.value`/`Numeric.value` are now computed once and cached on the
  instance instead of recomputed per property access.
- `Dotted.__hash__` is cached, making repeated cache lookups keyed on a
  pre-parsed `Dotted` (e.g. `get(obj, parsed)`) much cheaper.

## [0.44.3]

### Fixed
- Transforms with a dict (or other nested-container) argument, e.g.
  `code|lookup:{"a": 1}`, no longer raise `TypeError: unhashable type: 'dict'`
  when the path is parsed. `Transform.__hash__` now freezes container params
  recursively.

## [0.44.2]

### Added
- `unpack(obj, project=...)` keeps only the leaf paths selected by one or
  more dotted patterns. Selection is directional (a leaf survives if it
  `match`es a pattern), so projecting `a.b` never pulls in a shallower scalar
  `a`. Matching defaults to `partial=True` (trailing segment is greedy); pass
  `partial=False` for exact-depth matching, or override per field with a
  `(pattern, partial)` tuple. `project=`/`partial=` also flow through `keys`,
  `values`, and `items`.

## [0.44.1]

### Added
- GitHub Actions: `tests.yml` runs pytest on push/PR; `publish.yml`
  uses PyPI Trusted Publishing (OIDC) on GitHub Release, gated on
  tests passing. Releases now show "Verified details" on PyPI.

## [0.44.0]

### Changed (breaking)
- Public-API parameter renamed from `key` to `path` across `get`,
  `update`, `update_if`, `remove`, `remove_if`, `has`, `setdefault`,
  `build`, `mutable`, `match`, `parse`, and all `is_*` predicates.
  Positional calls are unaffected; keyword callers must update
  (e.g. `update(obj, key=...)` → `update(obj, path=...)`).
- `build_multi(obj, keys=...)` → `build_multi(obj, paths=...)`.
- `setdefault_multi`, `update_multi`, `pack` rename `keyvalues=` to
  `pathvalues=`.
- `remove_multi` / `remove_if_multi` rename `keys_only=` to
  `paths_only=`.
- `assemble` / `assemble_multi` rename `keys`/`keys_list` to
  `segments`/`segments_list`.
- `remove_if` default pred signature: `lambda key: key is not None` →
  `lambda path: path is not None`.
- `expand_multi`, `pluck_multi`, `assemble_multi` now return a **generator**
  instead of a tuple, aligning with `get_multi`, `match_multi`, `walk_multi`,
  `translate_multi`, `setdefault_multi`. Callers that consumed the return as a
  tuple (indexing, `len()`, equality) must wrap with `tuple(...)` /
  `list(...)`. Singular forms (`expand`, `pluck`, `assemble`) unchanged.

### Added
- `is_mutable` — preferred alias for `mutable`, parallels
  `is_pattern`, `is_template`, etc. `mutable` remains as an alias.

### Rationale
- The library distinguishes a *path* (the whole dotted expression)
  from a *path segment* or *field* (one component), with *key field*
  referring specifically to the dot-notation kind (vs bracket or
  attr fields). Using bare `key` as a parameter name for the whole
  path conflated those. Docs and API now use precise terminology.

## [0.43.16]

### Added
- PyPI metadata: `keywords`, expanded `classifiers` (license,
  audience, topic, per-Python-version 3.6–3.13). Package now surfaces
  under PyPI's Python-version filter.
- `MANIFEST.in` — includes `CHANGELOG.md` in sdist, excludes `tests/`
  (previously pulled in incidentally via auto-discovery).

### Changed
- Packaging migrated from `setup.py` to `pyproject.toml` ([PEP 621]
  `[project]` table with setuptools as the build backend).
  Install-time behavior unchanged; source builds now require pip >=19.

[PEP 621]: https://peps.python.org/pep-0621/

## [0.43.15]

### Changed
- `enum.StrEnum` replaced with plain `enum.Enum` for `ParamStyle`,
  `Attrs`, `GroupMode`. Entry-point normalization preserves the
  "member or string" API — `Resolver.build(paramstyle=...)`,
  `match(groups=...)`, `unpack(attrs=...)` all accept either form.
- `dataclasses` usage routed through `utils.is_dataclass` /
  `utils.dataclass_replace` wrappers that degrade gracefully on
  interpreters without the module.

### Fixed
- `python_requires='>=3.6'` is now actually honest. Previously the
  declaration promised 3.6+ but the code used `StrEnum` (3.11+) and
  unconditional `import dataclasses` (3.7+), so installs on older
  Python succeeded but failed at import time. Both sources of
  breakage removed.

## [0.43.14]

### Added
- `psycopg3` driver alias — dispatches to the same `PsycopgResolver`
  as `psycopg`. Use whichever reads better.

### Fixed
- Casts under `named` / `pyformat` / `qmark` / `format` paramstyles.
  The `:cast` marker spec was only honored by numeric / dollar-numeric
  renderers; every paramstyle now respects it when the driver's
  `cast_fn` is active. The `psycopg` driver (cast=True) now emits
  `::bigint` / `::text` casts inside `jsonb_build_object(...)`
  polymorphic contexts as intended — previously was indistinguishable
  from `psycopg2` output.

## [0.43.13]

### Added
- `Resolver.lateral` — new fragment: `LATERAL jsonb_path_query(...) AS
  _patN(value)` for pattern paths. Compose `r.select` + `r.lateral`
  into a FROM for row-per-match extraction; `r.where` still filters
  rows via `jsonb_path_exists`. Same Resolver carries both shapes.
- `ParamPool.alloc_pattern_alias()` — shared `_pat1`, `_pat2`, …
  counter so pattern paths sharing a pool don't alias-collide.
- `Resolver` implements the `collections.abc.Mapping` protocol over
  its fragment attributes: `r['where']`, `list(r.keys())`, `dict(r)`,
  `**r` splat, `isinstance(r, Mapping)`.

### Changed
- Pattern paths: `r.select` is now `_patN.value` (was a bare column
  reference). The bare form was effectively meaningless; the new
  value composes with `r.lateral` for extract-style queries.

## [0.43.12]

### Added
- `Raw` and `Col` substitution-value wrappers for emitting SQL
  expressions in place of a bind parameter. `Raw('matched.customer')`
  renders verbatim (low-level escape hatch); `Col('matched.customer')`
  validates each identifier segment before wrapping. Exposes the
  CTE-composition use case: same Resolver serves N+1 orchestration
  (bind runtime value) and single-SQL composition (bind a column ref
  via `Raw` / `Col`).

## [0.43.11]

### Added
- `ParamPool` — shared bind-parameter pool passed as `pool=` to
  multiple `sqlize()` calls so composed fragments don't have marker
  collisions. Substitutions by the same original name dedup across
  Resolvers sharing a pool. Single-Resolver behavior unchanged.

## [0.43.10]

### Added
- `project_urls` in `setup.py` so PyPI shows a "Changelog" sidebar
  link pointing at `CHANGELOG.md` on GitHub.

## [0.43.9]

### Changed (breaking)
- `sqlize(path)` now requires `driver=` (`'asyncpg'`, `'psycopg2'`,
  `'psycopg'`). `flavor=` argument removed; implied by driver.
- Primary render call is `r.build(sql, **bindings)` (instance method).
  `Resolver.build(sql, paramstyle=..., **bindings)` classmethod kept
  as a low-level escape hatch.
- Package `dotted.sqlize` → `dotted.sql` (function `dotted.sqlize`
  unchanged; only the package path moves).

### Added
- Driver-class architecture: `Resolver` + per-driver subclasses via
  `@dotted.sql.driver('<name>')`, mixing in a flavor (Postgres today).
  Built-in drivers: `asyncpg`, `psycopg2`, `psycopg` (v3).
- `dotted.sql.drivers()` — list registered drivers at runtime.
- Integration test suite against live Postgres (`make test.integration`),
  parametrized over `asyncpg` + `psycopg2` drivers.

## [0.43.8]
- Add `pyformat` / `qmark` / `format` / `numeric` paramstyles to
  `Resolver.build`, covering PEP 249 styles beyond `named` / `dollar-numeric`.

## [0.43.7]
- Replace `sqlize`'s dict return with a `Resolver` carrying
  `SQLFragment` objects; paramstyle moves from sqlize time to
  `Resolver.build` time.

## [0.43.6]
- Support pattern paths (`*`, `[*]`, `**`, bracket filters) in
  `sqlize` via Postgres `jsonb_path_exists`.

## [0.43.5]
- Replace `mangle`/`demangle` with hash-based bind names in `sqlize`.
- Add `is_reference`, `is_indeterminate`, `is_simple` path classifiers.

## [0.43.4]
- Fix `is_pattern` / `is_template` classification of substitutions.

## [0.43.3]
- Parse floats on guard RHS; make value guards terminal in `op_seq`.

## [0.43.2]
- Support JSON-style sentinels (`true` / `false` / `null`) on guard RHS.

## [0.43.1]
- Support dotted notation inside substitution names (`$(user.min_age)`).

## [0.43.0]
- Add `sqlize`: translate dotted paths into SQL clause components.

## [0.42.9]
- Add concrete access fallback and `__slots__` support for attr/key
  fields.

## [0.42.8]
- Fix thread-safety in the parser with a lock around `parse_string`.

## [0.42.7]
- Mark package as Beta in classifiers.

## [0.42.6]
- Replace isinstance dispatch with polymorphism and declarative
  `_match_from`; extract shared helpers.

## [0.42.5]
- Fix `unpack` dropping leaves in mixed-depth trees.

## [0.42.4]
- Fix default generation for `FilterWrap`-ed slot groups.

## [0.42.3]
- Support multi-doc Python literals in `py` / `pyl` input formats.

## [0.42.2]
- `dq` CLI: add `py` / `pyl` input and output formats.

## [0.42.1]
- Fix type-erasing `str()` in `Subst.resolve()`; add var support in
  containers and globs.

## [0.42.0]
- Add template bindings and a resolution guard to `parse()` and the
  traversal APIs.
- Add `+` concat operator for key construction.

## [0.41.2]
- Unify substitution classes with transform support.

## [0.41.1]
- Move `most_inner` to the `TraversalOp` base; add it to `Wrap` for
  deep unwrapping; delegate `is_reference()` through `Wrap`.

## [0.41.0]
- Add relative references: `$$(^path)`, `$$(^^path)`,
  `$$(^^^path)`.

## [0.40.0]
- **Breaking**: `unpack()` now returns a dict instead of a tuple of
  pairs.
- Add `$$(path)` internal references (absolute-root) with pattern
  support.

## [0.39.1]
- Add `$(name)` named substitutions.

## [0.39.0]
- Make `quote()` idempotent; rename `match.py` → `matchers.py`.
- Add `\$` escaping for literal dollar-sign keys; add `is_template`
  API.

## [0.38.1]
- Enable pyparsing packrat mode (~40% parse speedup).

## [0.38.0]
- Add comparison operators (`<`, `>`, `<=`, `>=`) for filters and
  value guards.
- Add `translate_multi()` yielding `(original, translated)` tuples.

## [0.37.0]
- Add `GroupMode.patterns` and `translate()`.
- Fix mid-path `**` parsing.

## [0.36.1]
- Add universal `$N` resolution via tree-level `resolve()`.
- Extract filters from `AccessOp` into a dedicated `FilterWrap`
  wrapper.

## [0.36.0]
- Add `$N` template substitution grammar, `replace()`, and `pack()`.

## [0.35.6]
- Fix recursive `remove` ignoring `val` parameter; add cycle
  detection tests.

## [0.35.5]
- Add `keys()`, `values()`, `items()` APIs returning dict-view types.

## [0.35.4]
- Add transform support for value guards and filters.

## [0.35.3]
- Add `walk` / `walk_multi` API for lazy `(path, value)` iteration.

## [0.35.2]
- Extract `Dotted` / `assemble` into `results.py`; move transform
  decorator to `transforms.py`; split `elements.py` into `access`,
  `filters`, `recursive`, `wrappers`, `engine`, `groups` modules.

## [0.35.1]
- Add type restrictions on `OpGroup`s and recursive operators.

## [0.35.0]
- Add path segment type restrictions; remove `_RECURSIVE_TERMINALS`.

## [0.34.4]
- Cache concrete op construction for ~20% `pluck` speedup.

## [0.34.3]
- Rename `--attrs` to `--unpack-attrs`; document the `Attrs` enum.

## [0.34.2]
- Optimize stack-based traversal by eliminating `Frame` kwargs
  copying.

## [0.34.1]
- Add `Attrs` enum for `unpack` attr filtering and `--attrs` CLI
  flag.

## [0.34.0]
- Add `strict=True` mode for type-separated accessor matching.
- Refactor the recursive operator: `**` is dict-only; add `*(expr)`
  accessor groups.

## [0.33.0]
- Stack-based traversal, unified grammar, single `AccessOp`.

## [0.32.2]
- Split Projection and Unpack into separate README sections.

## [0.32.1]
- Improve `dq` intro phrasing; add explicit anchors for PyPI README
  navigation.

## [0.32.0]
- Add key quoting, `normalize()`, and extended numeric literals.

## [0.31.1]
- Unify string and bytes glob grammar; README updates.

## [0.31.0]
- Add math, comparison, and membership transforms.
- Add string glob, bytes glob, bytes literal, and value group
  patterns; add container filter values.
