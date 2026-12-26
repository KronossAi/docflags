"""Resolve literal command hierarchies with attested inherited and prefix-local options.

Routing is opt-in via the structured shell mode, and currently supplied only
by versioned built-in catalogs. Unknown options before a subcommand stop
routing: neither their arity nor their owning command can be inferred.
"""


class RoutedCatalog(dict):
    def __init__(self, *args, routes=None, owners=None, drop_routes=None, **kwargs):
        super().__init__(*args, **kwargs)
        # command -> {position in prefix -> {option: (canonical, consumes)}}
        self.routes = routes or {}
        self.drop_routes = drop_routes or {}
        self.owners = owners or {}


def consume(words, i, allowed):
    token = words[i]
    name, separator, value = token.partition('=')
    if name not in allowed:
        # A known value-taking short alias may have its value attached.
        if token.startswith('-') and not token.startswith('--') and len(token) > 2:
            if allowed.get(token[:2], ('', False))[1]:
                return i + 1
        return None
    if not allowed[name][1] or separator:
        return i + 1
    if i + 1 >= len(words) or words[i + 1].startswith('-'):
        return None
    return i + 2


class RouteIndex(dict):
    """Index identical sibling scopes once, retaining the precise fallback."""
    def __init__(self):
        super().__init__()
        self.uniform = {}


def route_index(specs):
    groups = RouteIndex()
    routes=getattr(specs,'routes',{});drops=getattr(specs,'drop_routes',{})
    for key in sorted(routes.keys()|drops.keys()):
        for i in range(1,len(key)):
            groups.setdefault(key[:i],[]).append((key,routes.get(key,{}),drops.get(key,{})))
    # Large service catalogs have thousands of leaves with the same global
    # options. Prove equality of the entire scope before using a single parse;
    # heterogeneous scopes continue through the existing per-leaf resolver.
    for prefix, rows in groups.items():
        key, positions, drops = rows[0]
        if len(rows) > 1 and all(len(k) == len(key) and p == positions and d == drops
                                 for k, p, d in rows[1:]):
            groups.uniform[prefix] = (len(key), positions, drops, {k for k, _, _ in rows})
    return groups


def _route_uniform(words, exact, group):
    length, positions, drops, keys = group
    if exact and len(exact) >= length:
        return words, exact
    i, moved, parts, routed = 1, [], [words[0]], False
    for position in range(1, length):
        while i < len(words) and words[i].startswith('-') and words[i] != '--':
            drop_end = consume(words, i, drops.get(position, {}))
            if drop_end is not None:
                i = drop_end
                routed = True
                continue
            end = consume(words, i, positions.get(position, {}))
            if end is None:
                break
            moved.extend(words[i:end])
            i = end
            routed = True
        if i >= len(words):
            return words, exact
        parts.append(words[i])
        i += 1
    key = tuple(parts)
    if routed and key in keys:
        return list(key) + moved + words[i:], key
    return words, exact


def route_words(words, index, exact):
    """Return normalized words + deepest uniquely supported prefix.

    Move only explicitly attested route options, with their values, behind the
    matched leaf while preserving relative order (including a known parent-local
    flag that the leaf parser rejects). Drop independently proven
    prefix-local options instead of misclassifying them as leaf flags. No
    command is executed and no option present only on a sibling is moved.
    """
    if not words or (words[0],) not in index:
        return words, exact
    # Most commands match exactly. For nonmatches, a route can work only
    # when an option interrupts an otherwise known literal parent prefix.
    if exact and exact not in index:
        return words, exact
    prefix = (words[0],)
    for word in words[1:]:
        if word.startswith('-'):
            break
        prefix += (word,)
        if prefix not in index:
            return words, exact
    else:
        return words, exact
    group = getattr(index, "uniform", {}).get(prefix)
    if group is not None:
        return _route_uniform(words, exact, group)
    matches = []
    for key, positions, drops in index.get(prefix, []):
        if exact and len(key) <= len(exact):
            continue
        i, moved, routed = 1, [], False
        for position, part in enumerate(key[1:], 1):
            while i < len(words) and words[i].startswith('-') and words[i] != '--':
                # Prefix-local options are accepted only before the leaf.
                # Drop their literal tokens rather than treating them as leaf flags.
                drop_end=consume(words,i,drops.get(position,{}))
                if drop_end is not None:
                    i=drop_end;routed=True;continue
                end = consume(words, i, positions.get(position, {}))
                if end is None:
                    break
                moved.extend(words[i:end]); i = end;routed=True
            if i == len(words) or words[i] != part:
                break
            i += 1
        else:
            if routed:
                matches.append((list(key) + moved + words[i:], key))
    if matches:
        deepest = max(len(key) for _, key in matches)
        best = [(tokens, key) for tokens, key in matches if len(key) == deepest]
        if len(best) == 1:
            return best[0]
    return words, exact


def scope_rows(specs):
    return [[list(key), [[position, sorted(options.items())]
                         for position, options in sorted(positions.items())]]
            for key, positions in sorted(getattr(specs, 'routes', {}).items())]


def drop_scope_rows(specs):
    return [[list(key),[[position,sorted(options.items())] for position,options in sorted(positions.items())]]
            for key,positions in sorted(getattr(specs,'drop_routes',{}).items())]
