from interpreter import *
from syntax_tree import *
from collections import deque
import igraph as ig
import plotly.graph_objects as go
import random
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection


class Node():
    def __init__(self, name, lo, hi):
        self.name = name
        self.lo = lo
        self.hi = hi
    def low(self, name):
        return self.lo if name == self.name else self
    def high(self, name):
        return self.hi if name == self.name else self


ZERO = Node("ZERO", None, None) # terminals
ONE = Node("ONE", None, None)


def list_vars(program, curr, flip_only = False):
    '''
    Returns a list of all the variables in the given program.
    Will likely need to be turned into a set
    :param program: The program
    :param curr: For recursive purposes. Call as empty list initially
    :return: A list of variable names
    '''

    # flip only doesn't do anything yet, but currently passing a complex let statement
    # such as Let("C", Or(Var("b", Var("b")), ...) into
    # BDD will return a BDD that does not expand that let statement into
    # its constituent flips
    # relately, the visualizer will never show the expansion of the let either
    if isinstance(program, Flip):
        return curr

    if isinstance(program, Const):
        return curr

    if isinstance(program, Var):
        return curr + [program.name]

    if isinstance(program, Observe):
        return list_vars(program.evidence, curr) + list_vars(program.body, curr)

    if isinstance(program, Let):
        return list_vars(program.value, curr) + list_vars(program.body, curr)

    if isinstance(program, If):
        return list_vars(program.cond, curr) + list_vars(program.branch1, curr) + list_vars(program.branch2, curr)

    if isinstance(program, Or):
        return list_vars(program.left, curr) + list_vars(program.right, curr)

    if isinstance(program, And):
        return list_vars(program.left, curr) + list_vars(program.right, curr)

    if isinstance(program, Not):
        return list_vars(program.child, curr)

    return curr

class BDD():
    def __init__(self, mode, *args):
        if mode == "Program":
            self._init_prog(*args)
        elif mode == "Rule":
            self._init_rule(*args)
        elif mode == "Conditional Rule":
            self._init_rule(*args)
        else:
            raise NotImplementedError

    def _init_rule(self, rule, probs, markov=True, permutation=None):
        # create a BDD that agrees to the given rule function
        # over n flips
        # for example, max 2 heads in a row could be implemented into a rule function,
        # and it could be done over 2 coins.
        self.num_vars = len(probs)
        self.probs = probs
        self.vars = [None] * self.num_vars
        # self.vars = ["x" + str(i) for i in range(self.num_vars)]
        if permutation is None:
            permutation = [i for i in range(self.num_vars)]
        for i in range(self.num_vars):
            self.vars[permutation[i]] = "x" + str(i)

        self.order = {v : i for i, v in enumerate(self.vars)}

        self.rule = rule
        self.nodes = {}
        self.root = self.create_rule(rule, self.num_vars, markov)


    def _init_prog(self, program):
        # currently does not support nonanonymous flipping
        # (any time a flip occurs, it must be a part of a let statement)
        self.vars = list(set(list_vars(program, [])))
        self.order = {v : i for i, v in enumerate(self.vars)}
        # experiment with different ordering sometime
        self.num_vars = len(self.vars)
        self.nodes = {}
        self.probs = [-1] * self.num_vars
        self.root = self.apply(program)

    def _scramble_order(self):
        # to be called after vars are defined
        random.shuffle(self.vars)
        # print(self.vars)

    def first(self, v1, v2):
        '''
        Takes in two variable names and returns the name of the first
        :param v1:
        :param v2:
        :return:
        '''

        if self.order[v1] < self.order[v2]:
            return v1
        return v2

    def make(self, name, lo, hi):
        if lo == hi:
            return lo
        if (name, lo, hi) in self.nodes:
            return self.nodes[(name, lo, hi)]
        n = Node(name, lo, hi)
        self.nodes[(name, lo, hi)] = n
        return self.nodes[(name, lo, hi)]

    def create_rule(self, rule, n, markov=True):
        def recurse(curr, idx):
            # print(f"called on {curr} at idx {idx}")
            # curr used as a recursive thing in markov case
            # an array where nones are unexplored otherwise
            # idx in the non-markov case determines which var is being focused
            verify = rule(curr)
            if markov:
                if verify == 1:
                    # short circuit true
                    return ONE
                elif verify == -1:
                    return ZERO
                elif len(curr) == n:
                    return ONE
            else:
                if verify == 1:
                    return ONE
                elif verify == -1:
                    return ZERO
                elif None not in curr:
                    return ONE
            if markov:
                # try treating the flip as false
                lo = recurse(curr + [False], idx)

                # try the flip as true
                hi = recurse(curr + [True], idx)

                # create a node for the flip
                return self.make(self.vars[len(curr)], lo, hi)
            else:
                # try treating the flip corresponding to the idxth variable
                # in the order as false
                f_idx = int(self.vars[idx][1:])
                curr[f_idx] = False
                lo = recurse(curr, idx + 1)
                # similar for true
                curr[f_idx] = True
                hi = recurse(curr, idx + 1)
                curr[f_idx] = None

                # create a node for the flip
                return self.make(self.vars[idx], lo, hi)

        if markov:
            return recurse([], 0)
        else:
            return recurse([None] * self.num_vars, 0)


    def apply(self, prog):
        # apply of a program should return a node
        # unfortunately, I implemented first with fair coins only
        # and added Flip after, so the creation of nodes is variables first
        # instead of flips first as it should be
        # grizzly stuff.
        if isinstance(prog, Let):
            val = self.apply(prog.value)
            self.probs[self.order[prog.name]] = self.compute_node(val)
            return self.apply(prog.body)

        if isinstance(prog, Flip):
            return prog.p

        if isinstance(prog, Var):
            return self.make(prog.name, ZERO ,ONE)

        if isinstance(prog, If):
            c = self.apply(prog.cond)
            then = self.apply(prog.branch1)
            els = self.apply(prog.branch2)
            return self.apply(Or(And(c, then), And(Not(c), els)))

        if isinstance(prog, Not):
            n = self.apply(prog.child)
            if n == ZERO:
                return ONE
            if n == ONE:
                return ZERO
            return self.make(n.name, self.apply(Not(n.lo)), self.apply(Not(n.hi)))

        if isinstance(prog, And):
            l = self.apply(prog.left) # nodes
            r = self.apply(prog.right)
            if l == ZERO or r == ZERO:
                new =  ZERO
            elif l == ONE:
                new = r
            elif r == ONE:
                new = l
            else:
                x = self.first(l.name, r.name)
                lo = self.apply(And(l.low(x), r.low(x)))
                hi = self.apply(And(r.high(x), l.high(x)))
                new = self.make(x, lo, hi)
            return new

        if isinstance(prog, Or):
            l = self.apply(prog.left)  # nodes
            r = self.apply(prog.right)
            if l == ONE or r == ONE:
                new = ONE
            elif l == ZERO:
                new = r
            elif r == ZERO:
                new = l
            else:
                x = self.first(l.name, r.name)
                lo = self.apply(Or(l.low(x), r.low(x)))
                hi = self.apply(Or(r.high(x), l.high(x)))
                new = self.make(x, lo, hi)
            return new

        if isinstance(prog, Node):
            return prog

        else:
            raise NotImplementedError(f"{type(prog)} is unsupported")
    def compute_node(self, n):
        if n is None:
            return 0
        if not isinstance(n, Node):
            # to make flip work
            return n
        elif n == ZERO:
            return 0
        elif n == ONE:
            return 1
        if self.probs[self.order[n.name]] == -1:
            raise ValueError("Used a variable with unassigned probability")
        p = self.probs[self.order[n.name]]
        return (1 - p) * self.compute_node(n.lo) + p * self.compute_node(n.hi)

    def compute(self):
        return self.compute_node(self.root)

    def print(self, omitZero = False, showWeights = False):
        '''

        :param omitZero: Only visualizes nodes that can point to true
        :param showWeights: Self explanatory
        :return: a plt ax object. Use with ax = my.print(); plt.show()
        '''
        # for each level, count how many in the level, center around 0 , -level
        # and plot.
        # level counts
        level_cts = [0] * self.num_vars
        q = deque([self.root])
        seen = {ZERO, ONE}
        while q:
            node = q.popleft()
            level_cts[self.order[node.name]] += 1
            if node.lo:
                if node.lo not in seen:
                    seen.add(node.lo)
                    q.append(node.lo)
            if node.hi:
                if node.hi not in seen:
                    seen.add(node.hi)
                    q.append(node.hi)

        xs = [] # three parallel arrays for point data
        ys = []
        labels = []
        hi_edges = [] # containing pair of tuples [(x1, y1), (x2, y2)]
        lo_edges = []
        hi_edge_vals = []
        lo_edge_vals = []
        noise = 0.2
        level_idx = [-(ct / 2) + 0.5 + (noise * random.random() - noise / 2) for ct in level_cts]
        max_depth = len(level_cts)
        # predraw the terminals
        if not omitZero:
            xs.append(-1)
            ys.append(-max_depth)
            labels.append("ZERO")

        xs.append(1)
        ys.append(-max_depth)
        labels.append("ONE")

        # maintain a dict of existing nodes locations
        # node : (x, y)
        d = {ZERO : (-1.0, -max_depth), ONE : (1.0, -max_depth)}

        def traverse(n):
            y = self.order[n.name]
            x = level_idx[y]
            xs.append(x)
            ys.append(-y)
            labels.append(n.name)
            d[n] = (x, -y)
            level_idx[y] += 1
            p = self.probs[self.order[n.name]]
            if n.lo is not None:
                lo_edge_vals.append(1 - p)
                if n.lo in d:
                    if not omitZero or n.lo != ZERO:
                        lo_edges.append([(x, -y), d[n.lo]])

                else:
                    ch_y = self.order[n.lo.name]
                    lo_edges.append([(x, -y), (level_idx[ch_y], -ch_y)])
                    traverse(n.lo)

            if n.hi is not None:
                hi_edge_vals.append(p)
                if n.hi in d:
                    if not omitZero or n.hi != ZERO:
                        hi_edges.append([(x, -y), d[n.hi]])
                else:
                    ch_y = self.order[n.hi.name]
                    hi_edges.append([(x, -y), (level_idx[ch_y], -ch_y)])
                    traverse(n.hi)

        traverse(self.root)
        fig, ax = plt.subplots()

        ax.plot(xs, ys, 'o')

        for i in range(len(xs)):
            ax.annotate('%s' %labels[i], xy=(xs[i] + 0.025, ys[i]+0.025))

        if showWeights:
            for e, val in zip(lo_edges, lo_edge_vals):
                # lo edge has form[(x1, y1), (x2, y2)]
                ax.annotate('%.3f' %val, xy=(0.66 * e[0][0] + 0.33 * e[1][0],
                                               0.66 * e[0][1] + 0.33 * e[1][1]), color='red')
            for e, val in zip(hi_edges, hi_edge_vals):
                # lo edge has form[(x1, y1), (x2, y2)]
                ax.annotate('%.3f' %val, xy=(0.66 * e[0][0] + 0.33 * e[1][0],
                                               0.66 * e[0][1] + 0.33 * e[1][1]), color='green')

        hilc = LineCollection(hi_edges, linewidths=2, edgecolors='green')
        lolc = LineCollection(lo_edges, linewidths=2, linestyle='dotted', edgecolors='red')

        ax.add_collection(hilc)
        ax.add_collection(lolc)
        return ax

# no two heads in a row
def rule1(flips):
    # -1 for shortcircuit false
    # 0 for inconclusive (keep running)
    # 1 for shortcircuit true
    # default behavior is true (i.e. if reached n flips, return true)

    if len(flips) < 2:
        return 0
    if flips[-1] == True and flips[-2] == True:
        return -1
    return 0

def rule2(flips):
    # no more than two heads in a group of 2

    # and the 2nd coin is heads?
    if len(flips) < 2:
        return 0
    if len(flips) == 2:
        if not flips[-1]:
            return -1
    if flips[-1] == True and flips[-2] == True:
        return -1
    return 0

def rule3(flips):
    for i in range(1, len(flips)):
        if flips[i] is not None and flips[i-1] is not None:
            if flips[i] == True and flips[i-1] == True:
                return -1
    return 0


#
# test_programme = Let("a", Flip(0.3),
#                      Let("b", Flip(0.8),
#                          Or(Var("a"), Var("b")),
#                                  ))
# test = BDD("Program", test_programme)
# print(test.compute())
# ax = test.print()
# plt.show()

# nested_test_prog = Let("C",
#                   Let("a", Flip(0.3), Let("b", Flip(0.8), Or(Var("a"), Var("b")))),
#                   Let("d", Flip(0.4), And(Var("C"), Var("d")))
#                   )
# test3 = BDD("Program", nested_test_prog)
# print(test3.compute())
# ax = test3.print(showWeights=True)
# plt.show()
# n = 5
# perm = list(range(n))
# random.shuffle(perm)
# test2 = BDD("Rule",rule3, [0.3] * n, False, perm)
# print(test2.compute())
# print(len(test2.nodes))
# ax = test2.print(omitZero = True, showWeights = True)
# plt.show()

def rule4(flips):
    n = len(flips) // 2
    for i in range(n):
        if flips[i] is not None and flips[n + i] is not None:
            if flips[i] != flips[n + i]:
                return -1
    return 0

## an example of brute force searching for an optimal BDD
# note that rule3 is the usual no HH rule
# but coded to fit the permute-compatible format
# that is, using a bunch of None's
# rule 4 is similar
def exhaustive_search(rl, findOptimal=True):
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

    n = 6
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

    optim = BDD("Rule", rl, [0.5] * n, False, best)
    ax = optim.print(omitZero=True)
    plt.show()


exhaustive_search(rule3, False)