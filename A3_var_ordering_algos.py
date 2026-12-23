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
def exhaustive_search(rl, n, findOptimal=True,):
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
