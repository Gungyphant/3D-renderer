from sympy import *
from sympy import simplify
from sympy.abc import a, b, c, D, E, F, g, h, J, K, M, N
init_printing(use_unicode=True)

V_1, V_2, v_3 = symbols("V_1 V_2 v_3")

M = Matrix([
    [-(D-a),     J - g,     M - g],
    [-(E-b),       K-h,       N-h],
    [-(F-c), V_1 - v_3, V_2 - v_3]
])

v = Matrix([
    a - g, b - h, c - v_3
])

expression: Matrix = M ** -1 * v

mu_equation = simplify(factor(expression.row(1)))
omega_equation = simplify(factor(expression.row(2)))

print(mu_equation, omega_equation, sep="\n")

print(latex(mu_equation), latex(omega_equation), sep="\n")
