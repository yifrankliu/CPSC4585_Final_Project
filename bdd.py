from interpreter import *
from syntax_tree import *
from collections import deque
import igraph as ig
import plotly.graph_objects as go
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


def list_vars(program, curr):
    '''
    Returns a list of all the variables in the given program.
    Will likely need to be turned into a set
    :param program: The program
    :param curr: For recursive purposes. Call as empty list initially
    :return: A list of variable names
    '''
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

    def _init_rule(self, rule, n):
        # create a BDD that agrees to the given rule function
        # over n flips
        # for example, max 2 heads in a row could be implemented into a rule function,
        # and it could be done over 2 coins.
        self.vars = ["x" + str(i) for i in range(n)]
        self.order = {v : i for i, v in enumerate(self.vars)}
        self.rule = rule
        self.nodes = {}
        self.root = self.create_rule(rule, n)


    def _init_prog(self, program):
        self.vars = list(set(list_vars(program, [])))
        self.order = {v : i for i, v in enumerate(self.vars)}
        # experiment with different ordering sometime
        self.num_vars = len(self.vars)
        self.nodes = {}
        self.root = self.apply(program)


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

    def create_rule(self, rule, n):
        def recurse(curr):
            verify = rule(curr)
            if verify == 1:
                # short circuit true
                return ONE
            elif verify == -1:
                return ZERO
            elif len(curr) == n:
                return ONE
            # try treating the flip as false
            lo = recurse(curr + [False])

            # try the flip as true
            hi = recurse(curr + [True])
            # create a node for the flip
            return self.make(self.vars[len(curr)], lo, hi)

        return recurse([])


    def apply(self, prog):
        # apply of a program should return a node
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
            raise NotImplementedError

    def print(self):
        # for each level, count how many in the level, center around 0 , -level
        # and plot.
        # level counts
        level_cts = []
        q = deque([self.root])
        seen = {ZERO, ONE}
        while q:
            ct = len(q)
            level_cts.append(ct)
            for _ in range(ct):
                node = q.popleft()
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
        level_idx = [-(ct // 2) for ct in level_cts]
        max_depth = len(level_cts)
        # predraw the terminals
        xs.append(-1)
        xs.append(1)
        ys.append(-max_depth)
        ys.append(-max_depth)
        labels.append("ZERO")
        labels.append("ONE")

        # maintain a dict of existing nodes locations
        # node.name : (x, y)
        d = {ZERO : (-1, -max_depth), ONE : (1, -max_depth)}

        def traverse(n):

            y = self.order[n.name]
            x = level_idx[y]
            xs.append(x)
            ys.append(-y)
            labels.append(n.name)
            d[n] = (x, -y)
            level_idx[y] += 1
            if n.lo is not None:
                if n.lo in d:
                    lo_edges.append([(x, -y), d[n.lo]])
                else:
                    ch_y = self.order[n.lo.name]
                    lo_edges.append([(x, -y), (level_idx[ch_y], -ch_y)])
                    traverse(n.lo)

            if n.hi is not None:
                if n.hi in d:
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

        hilc = LineCollection(hi_edges, linewidths=2)
        lolc = LineCollection(lo_edges, linewidths=2, linestyle='dotted')

        ax.add_collection(hilc)
        ax.add_collection(lolc)
        return ax

#
test1 = Or(Or(Var("a"), Var("b")), Or(Var("a"), Var("d")))

test = BDD("Program", test1)
ax = test.print()
plt.show()

# no more than two heads in a row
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


test2 = BDD("Rule",rule1, 5)
ax = test2.print()
plt.show()

