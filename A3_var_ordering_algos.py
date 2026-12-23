'''
Algorithms to choose best variable ordering to build BDD from,
includes brute-force build that takes n! time, the sift algorithm,
and a slightly extended sift algorithm.
'''

from A2_bdd import BDD

## an example of brute force searching for an optimal BDD
# note that rule3 is the usual no HH rule
# but coded to fit the permute-compatible format
# that is, using a bunch of None's
# rule 4 is similar
def exhaustive_search(rl, n, findOptimal=True):
    def create_perms(lst):
        # i think this generates duplicates but whatever
        # its exhaustive
        if len(lst) == 1:
            return [lst]
        res = []
        for i in range(len(lst)):
            for item in create_perms(lst[:i] + lst[i+1:]):
                res.append([lst[i]] + item)
        return res

    if findOptimal:
        res = 2 ** n
    else:
        res = 0

    best = []
    for perm in create_perms(list(range(n))):
        bdd = BDD("Rule", rl, [0.5] * n, False, perm)
        l = len(bdd.nodes)
        if findOptimal:
            if l < res:
                best = perm
                res = l
        else:
            if l > res:
                best = perm
                res = l

    if findOptimal:
        print(f"optimal is {res} nodes")
    else:
        print(f"worst is {res} nodes")
    print(best)

    return best, res

# current bdd takes in an array of var ordering where the index
# indicates which variable it is, and the array value represents it's depth/level
# but for sift, a more natural ordering would be to have the array's index
# values represent the level/depth and have the array slots hold which var it is, since
# each level/depth can only hold one variable, sift produces a
# top to bottom ordering, and to hand it to the BDD, we need to turn it
# into a perm:
def order_to_perm(order):
    perm = [0] * len(order)
    for i in range(len(order)):
        perm[order[i]] = i
    return perm

def build_bdd(rl, n, order):
    return BDD("Rule", rl, [0.5] * n, False, order_to_perm(order))

# instead of looking through all possible permutations and choosing the best
# which takes n! time, rudell's takes one node, places it in the best location, 
# and fixes it.
def base_rudell_sifting(rl, n, start_order=None, converge=False, max_growth=2):
    if start_order is None:
        order = list(range(n))
    else:
        order = list(start_order)

    # first build the default bdd and record the size
    bdd = build_bdd(rl, n, order)
    size = len(bdd.nodes)
    builds = 1

    improved = True
    while improved:
        improved = False

        # count # nodes on each var's level
        level_size = [0] * n
        for (name, lo, hi) in bdd.nodes:
            level_size[int(name[1:])] += 1

        # we first look at the vars with the largest level value
        coins = sorted(order, key=lambda c: level_size[c], reverse=True)

        for v in coins:
            start_pos = order.index(v)
            start_size = size
            rest = order[:start_pos] + order[start_pos + 1:]
            best_pos = start_pos
            best_size = size

            down = range(start_pos + 1, n)
            up = range(start_pos - 1, -1, -1)
            for sweep in(down, up):
                for pos in sweep:
                    cand = rest[:pos] + [v] + rest[pos:]
                    s = len(build_bdd(rl, n, cand).nodes)
                    builds += 1
                    if s < best_size:
                        best_size = s
                        best_pos = pos
                    if s > max_growth * start_size:
                        break

            if best_size < size:
                order = rest[:best_pos] + [v] + rest[best_pos:]
                size = best_size
                improved = True

        if not converge:
            break

        bdd = build_bdd(rl, n, order)
        builds += 1

    return order, size, builds

'''
The following is an extension of the sifting algorithm, where
we only explore a node's exact next neighbors
'''

# first a helper function:
def find_interactions(rl, n):
    partners = [set() for i in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            for a in (False, True):
                for b in (False, True):
                    flips = [None] * n
                    flips[i] = a
                    flips[j] = b
                    if rl(flips) != 0:
                        partners[i].add(j)
                        partners[j].add(i)
    return partners

# rudell's sifting, applied only to neighbors:
def neighbor_rudell_sifting(rl, n, partners, start_order=None, converge=False):
    if start_order is None:
        order = list(range(n))
    else:
        order = list(start_order)

    bdd = build_bdd(rl, n, order)
    size = len(bdd.nodes)
    builds = 1

    improved = True
    while improved:
        improved = False

        level_size = [0] * n
        for (name, lo, hi) in bdd.nodes:
            level_size[int(name[1:])] += 1

        coins = sorted(order, key=lambda c: level_size[c], reverse=True)

        for v in coins:
            start_pos = order.index(v)
            rest = order[:start_pos] + order[start_pos + 1:]

            positions = set()
            for u in partners[v]:
                i = rest.index(u)
                positions.add(i)        
                positions.add(i + 1)    
            positions.discard(start_pos)  

            best_pos = start_pos
            best_size = size

            for pos in sorted(positions):
                cand = rest[:pos] + [v] + rest[pos:]
                s = len(build_bdd(rl, n, cand).nodes)
                builds += 1
                if s < best_size:
                    best_size = s
                    best_pos = pos

            if best_size < size:
                order = rest[:best_pos] + [v] + rest[best_pos:]
                size = best_size
                improved = True

        if not converge:
            break

        bdd = build_bdd(rl, n, order)
        builds += 1

    return order, size, builds