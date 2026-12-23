'''
Experiment scripts for certain situations that we're
trying to model, currently just bernoulli trials/coin tosses.
'''

from A2_bdd import BDD
from A3_var_ordering_algos import *
import matplotlib.pyplot as plt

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

if __name__ == "__main__": # running guard - only ran when we run experiments
    best, size = exhaustive_search(rule4, 6)
    print(best, size)   # expect [0, 2, 4, 1, 3, 5] and 9