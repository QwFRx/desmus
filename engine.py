"""Desmus math engine.

Safe symbolic parsing (sympy), vectorised numerical evaluation (numpy),
automatic parameter discovery, symbolic derivatives, and root/extremum/
intersection search.  Only 2D Cartesian expressions are supported.
"""
from __future__ import annotations

import math
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from uuid import uuid4

import numpy as np
import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

X = sp.Symbol("x", real=True)
Y = sp.Symbol("y", real=True)

DEFAULT_COLORS = (
    "#3ddc97", "#59a7ff", "#ff6b9d", "#f7b955",
    "#b58cff", "#4fd1c5", "#ff8a65", "#a3e635",
)

PRESETS: list[tuple[str, str]] = [
    ("preset_trig", "sin(x)"),
    ("preset_poly", "0.25x^3 - x"),
    ("preset_gauss", "exp(-x^2)"),
    ("preset_wave", "exp(-0.2x) * sin(3x)"),
    ("preset_rational", "(x^2 - 1)/(x^2 + 1)"),
    ("preset_param", "a * sin(b * x)"),
    ("preset_ineq", "y < 0.5x^2 - 2"),
    ("preset_point", "(1.5, 1.8)"),
]

_INVERSE = {"<": ">", ">": "<", "<=": ">=", ">=": "<="}
_RELATION = re.compile(r"(<=|>=|==|!=|<|>)")
_IDENT = re.compile(r"(?<![A-Za-z0-9_])e(?![A-Za-z0-9_])")

_BASE_FUNCTIONS = (
    "sin", "cos", "tan", "asin", "acos", "atan", "atan2", "sinh", "cosh",
    "tanh", "asinh", "acosh", "atanh", "sqrt", "exp", "Abs", "sign",
    "floor", "ceiling", "Min", "Max", "Mod", "gamma", "factorial",
    "Piecewise", "erf", "log",
)

_LOCAL_DICT: dict[str, object] = {name: getattr(sp, name) for name in _BASE_FUNCTIONS}
_LOCAL_DICT.update(
    {
        "x": X,
        "y": Y,
        "abs": sp.Abs,
        "ceil": sp.ceiling,
        "arcsin": sp.asin,
        "arccos": sp.acos,
        "arctan": sp.atan,
        "log10": lambda v: sp.log(v, 10),
        "log2": lambda v: sp.log(v, 2),
        "lg": lambda v: sp.log(v, 10),
        "sec": lambda v: 1 / sp.cos(v),
        "csc": lambda v: 1 / sp.sin(v),
        "cot": lambda v: 1 / sp.tan(v),
        "tau": 2 * sp.pi,
    }
)

_SAFE_GLOBALS = {
    "__builtins__": {},
    "Symbol": sp.Symbol,
    "Integer": sp.Integer,
    "Float": sp.Float,
    "Rational": sp.Rational,
    "I": sp.I,
    "E": sp.E,
    "pi": sp.pi,
    "oo": sp.oo,
    "nan": sp.nan,
    "factorial": sp.factorial,
    "x": X,
    "y": Y,
}

_TRANSFORMS = standard_transformations + (convert_xor, implicit_multiplication_application)


def _prepare(text: str) -> str:
    s = text.strip()
    s = (
        s.replace("−", "-")
        .replace("–", "-")
        .replace("×", "*")
        .replace("÷", "/")
        .replace("√", "sqrt")
        .replace("π", "pi")
    )
    # Desmos-style logs: log() is base 10, ln() is natural.  Do log first.
    s = re.sub(r"\blog\s*\(", "log10(", s)
    s = re.sub(r"\bln\s*\(", "log(", s)
    # Standalone e is Euler's number, not a parameter.
    s = _IDENT.sub("E", s)
    return s


def _parse(text: str) -> sp.Expr:
    prepared = _prepare(text)
    if not prepared:
        raise ValueError("empty expression")
    if "__" in prepared:
        raise ValueError("invalid expression")
    result = parse_expr(
        prepared,
        local_dict=dict(_LOCAL_DICT),
        global_dict=dict(_SAFE_GLOBALS),
        transformations=_TRANSFORMS,
        evaluate=True,
    )
    if isinstance(result, sp.logic.boolalg.BooleanAtom):
        raise ValueError("expression is not numeric")
    return result


def _symbols_of(expr: sp.Expr) -> list[sp.Symbol]:
    return sorted(
        (s for s in expr.free_symbols if s not in (X, Y)),
        key=lambda s: s.name,
    )


def _lambdify(expr: sp.Expr, symbols: list[sp.Symbol]) -> Callable:
    return sp.lambdify((X, *symbols), expr, modules="numpy")


def _lambdify_point(expr: sp.Expr, symbols: list[sp.Symbol]) -> Callable:
    """Point coordinates have no x argument, only parameters."""
    return sp.lambdify(tuple(symbols), expr, modules="numpy")


def _scalar(func: Callable | None, x: float, values: list[float]) -> float | None:
    if func is None:
        return None
    try:
        with np.errstate(all="ignore"):
            raw = func(float(x), *values)
        arr = np.asarray(raw)
        if arr.ndim:
            raw = arr.flat[0]
        value = complex(raw)
        if abs(value.imag) > 1e-8:
            return None
        value = float(value.real)
        return value if math.isfinite(value) else None
    except Exception:
        return None


def _dedupe(values: list[float], tolerance: float) -> list[float]:
    result: list[float] = []
    for value in sorted(values):
        if not result or abs(value - result[-1]) > tolerance:
            result.append(value)
    return result


def _bisect(func: Callable, a: float, b: float, fa: float) -> float | None:
    for _ in range(64):
        mid = 0.5 * (a + b)
        fm = _scalar(func, mid, [])
        if fm is None:
            return None
        if abs(fm) < 1e-12:
            return mid
        if (fa < 0) == (fm < 0):
            a, fa = mid, fm
        else:
            b = mid
    root = 0.5 * (a + b)
    residual = _scalar(func, root, [])
    if residual is None or abs(residual) > 1e-5:
        return None  # a sign change across a pole, not a true root
    return root


def roots_of(func: Callable, xmin: float, xmax: float, samples: int = 900) -> list[float]:
    """Roots of a callable accepting a numpy array, via sign changes."""
    if not (math.isfinite(xmin) and math.isfinite(xmax)) or xmax <= xmin:
        return []
    samples = max(64, min(6000, int(samples)))
    xs = np.linspace(xmin, xmax, samples)
    try:
        with np.errstate(all="ignore"):
            ys = np.asarray(func(xs), dtype=float)
    except Exception:
        return []
    if ys.shape != xs.shape:
        try:
            ys = np.broadcast_to(ys, xs.shape).astype(float)
        except Exception:
            return []
    found: list[float] = []
    # Catch roots that fall exactly on a sample point (only genuine sign changes).
    for i in range(1, len(xs) - 1):
        if (
            ys[i] == 0.0
            and math.isfinite(ys[i - 1])
            and math.isfinite(ys[i + 1])
            and ys[i - 1] * ys[i + 1] < 0
        ):
            found.append(float(xs[i]))
    for i in range(len(xs) - 1):
        y0, y1 = ys[i], ys[i + 1]
        if not (math.isfinite(y0) and math.isfinite(y1)):
            continue
        if y0 * y1 < 0:
            root = _bisect(func, float(xs[i]), float(xs[i + 1]), float(y0))
            if root is not None:
                found.append(root)
    tolerance = (xmax - xmin) / samples * 1.5
    return _dedupe(found, tolerance)


def extrema_of(
    func: Callable,
    derivative: Callable,
    xmin: float,
    xmax: float,
    samples: int = 800,
) -> list[tuple[float, float]]:
    """Local extrema as (x, y) pairs, where the derivative changes sign."""
    samples = max(64, min(6000, int(samples)))
    h = (xmax - xmin) / samples
    result: list[tuple[float, float]] = []
    for root in roots_of(derivative, xmin, xmax, samples):
        left = _scalar(derivative, root - h, [])
        right = _scalar(derivative, root + h, [])
        y = _scalar(func, root, [])
        if left is None or right is None or y is None:
            continue
        if left * right < 0:
            result.append((root, y))
    return result


def intersections_of(
    first: Callable,
    second: Callable,
    xmin: float,
    xmax: float,
    samples: int = 800,
) -> list[tuple[float, float]]:
    def difference(x):
        with np.errstate(all="ignore"):
            return np.asarray(first(x)) - np.asarray(second(x))

    result: list[tuple[float, float]] = []
    for root in roots_of(difference, xmin, xmax, samples):
        y = _scalar(first, root, [])
        if y is not None:
            result.append((root, y))
    return result


@dataclass
class Parameter:
    name: str
    value: float = 1.0
    min: float = -10.0
    max: float = 10.0
    step: float = 0.1
    playing: bool = False
    direction: int = 1

    def clamp(self) -> None:
        if self.max < self.min:
            self.min, self.max = self.max, self.min
        self.step = max(1e-6, abs(self.step))
        self.value = min(max(self.value, self.min), self.max)

    def to_dict(self) -> dict:
        return {
            "value": self.value,
            "min": self.min,
            "max": self.max,
            "step": self.step,
            "playing": self.playing,
        }

    @classmethod
    def from_dict(cls, name: str, data: dict) -> Parameter:
        try:
            param = cls(
                name=name,
                value=float(data.get("value", 1.0)),
                min=float(data.get("min", -10.0)),
                max=float(data.get("max", 10.0)),
                step=float(data.get("step", 0.1)),
                playing=bool(data.get("playing", False)),
            )
        except (TypeError, ValueError):
            param = cls(name=name)
        param.clamp()
        return param


@dataclass
class Expression:
    raw: str = ""
    color: str = DEFAULT_COLORS[0]
    style: str = "solid"
    visible: bool = True
    show_deriv: bool = False
    id: str = field(default_factory=lambda: uuid4().hex[:10])

    kind: str = "function"       # function | ineq | point
    relation: str = ""            # normalized: y < g, y > g, ...
    error: str = ""
    expr: sp.Expr | None = None
    dexpr: sp.Expr | None = None
    func: Callable | None = None
    dfunc: Callable | None = None
    pfx: Callable | None = None
    pfy: Callable | None = None
    point_expr: tuple[sp.Expr, sp.Expr] | None = None
    params: list[str] = field(default_factory=list)

    # ------------------------------------------------------------------ parse
    def compile(self) -> Expression:
        self.error = ""
        self.kind = "function"
        self.relation = ""
        self.expr = self.dexpr = None
        self.func = self.dfunc = self.pfx = self.pfy = None
        self.point_expr = None
        self.params = []
        raw = self.raw.strip()
        if not raw:
            return self

        try:
            point = re.fullmatch(r"\(\s*(.+?)\s*,\s*(.+?)\s*\)", raw)
            if point:
                px = _parse(point.group(1))
                py = _parse(point.group(2))
                symbols = sorted(
                    {*_symbols_of(px), *_symbols_of(py)}, key=lambda s: s.name
                )
                self.kind = "point"
                self.point_expr = (px, py)
                self.params = [s.name for s in symbols]
                self.pfx = _lambdify_point(px, symbols)
                self.pfy = _lambdify_point(py, symbols)
                self.expr = px
                return self

            body, relation_info = self._analyse(raw)
            if relation_info is not None:
                op, lhs, rhs = relation_info
                left = _parse(lhs)
                right = _parse(rhs)
                if left == Y:
                    body_expr, relation = right, op
                elif right == Y:
                    body_expr, relation = left, _INVERSE[op]
                else:
                    raise ValueError("inequality must isolate y (e.g. y < sin(x))")
                self.kind = "ineq"
                self.relation = relation
                self.expr = body_expr
            else:
                self.expr = _parse(body)

            if self.expr is None:
                raise ValueError("empty expression")
            if Y in self.expr.free_symbols:
                raise ValueError("only y = f(x) expressions are supported")

            symbols = _symbols_of(self.expr)
            self.params = [s.name for s in symbols]
            self.func = _lambdify(self.expr, symbols)
            try:
                self.dexpr = sp.diff(self.expr, X)
                self.dfunc = _lambdify(self.dexpr, symbols)
            except Exception:
                self.dexpr = self.dfunc = None
        except Exception as exc:
            self.error = _friendly_error(exc)
            self.expr = self.dexpr = None
            self.func = self.dfunc = self.pfx = self.pfy = None
        return self

    @staticmethod
    def _analyse(raw: str):
        text = raw.strip()
        assignment = re.fullmatch(r"[yY]\s*=\s*(.+)", text)
        if assignment:
            return assignment.group(1), None
        match = _RELATION.search(text)
        if match:
            op = match.group(1)
            lhs = text[: match.start()].strip()
            rhs = text[match.end():].strip()
            if not lhs or not rhs:
                raise ValueError("incomplete inequality")
            if _RELATION.search(lhs) or _RELATION.search(rhs):
                raise ValueError("nested comparisons are not supported")
            if op in ("==", "!="):
                raise ValueError("use <, >, <= or >= for inequalities")
            return None, (op, lhs, rhs)
        if "=" in text:
            raise ValueError("use the form y = f(x)")
        return text, None

    # -------------------------------------------------------------- evaluation
    def _values(self, values: dict[str, float]) -> list[float]:
        return [float(values.get(name, 0.0)) for name in self.params]

    def eval_array(self, xs, values: dict[str, float]) -> np.ndarray:
        return _eval_array(self.func, self.params, xs, values)

    def eval_derivative(self, xs, values: dict[str, float]) -> np.ndarray:
        return _eval_array(self.dfunc, self.params, xs, values)

    def value_at(self, x: float, values: dict[str, float]) -> float | None:
        return _scalar(self.func, x, self._values(values))

    def derivative_at(self, x: float, values: dict[str, float]) -> float | None:
        return _scalar(self.dfunc, x, self._values(values))

    def point_xy(self, values: dict[str, float]) -> tuple[float, float] | None:
        if self.kind != "point":
            return None
        args = self._values(values)
        x = _point_scalar(self.pfx, args)
        y = _point_scalar(self.pfy, args)
        if x is None or y is None:
            return None
        return x, y

    @property
    def valid(self) -> bool:
        if self.error or not self.raw.strip():
            return False
        return self.kind == "point" or self.func is not None

    # ----------------------------------------------------------- point queries
    def roots(self, values: dict[str, float], xmin: float, xmax: float, samples: int = 900):
        if self.func is None:
            return []
        return roots_of(lambda x: self.eval_array(x, values), xmin, xmax, samples)

    def extrema(self, values: dict[str, float], xmin: float, xmax: float, samples: int = 800):
        if self.func is None or self.dfunc is None:
            return []
        return extrema_of(
            lambda x: self.eval_array(x, values),
            lambda x: self.eval_derivative(x, values),
            xmin,
            xmax,
            samples,
        )

    def intersections(self, other: Expression, values, xmin, xmax, samples: int = 800):
        if self.func is None or other.func is None:
            return []
        return intersections_of(
            lambda x: self.eval_array(x, values),
            lambda x: other.eval_array(x, values),
            xmin,
            xmax,
            samples,
        )

    # ------------------------------------------------------------ serialisation
    def to_dict(self) -> dict:
        return {
            "raw": self.raw,
            "color": self.color,
            "style": self.style,
            "visible": bool(self.visible),
            "show_derivative": bool(self.show_deriv),
        }

    @classmethod
    def from_dict(cls, data: dict) -> Expression:
        expression = cls(
            raw=str(data.get("raw", "")),
            color=str(data.get("color", DEFAULT_COLORS[0])),
            style="dashed" if data.get("style") == "dashed" else "solid",
            visible=bool(data.get("visible", True)),
            show_deriv=bool(data.get("show_derivative", False)),
        )
        expression.compile()
        return expression


def _point_scalar(func: Callable | None, values: list[float]) -> float | None:
    if func is None:
        return None
    try:
        with np.errstate(all="ignore"):
            raw = np.asarray(func(*values)).flat[0]
        value = complex(raw)
        if abs(value.imag) > 1e-8:
            return None
        value = float(value.real)
        return value if math.isfinite(value) else None
    except Exception:
        return None


def _eval_array(func, params: list[str], xs, values: dict[str, float]) -> np.ndarray:
    xs = np.asarray(xs, dtype=float)
    if func is None:
        return np.full(xs.shape, np.nan)
    args = [float(values.get(name, 0.0)) for name in params]
    try:
        with np.errstate(all="ignore"):
            out = func(xs, *args)
    except Exception:
        flat = []
        for value in xs.ravel():
            scalar = _scalar(func, float(value), args)
            flat.append(np.nan if scalar is None else scalar)
        out = np.asarray(flat, dtype=float).reshape(xs.shape)
    out = np.asarray(out)
    if out.ndim == 0:
        out = np.full(xs.shape, out.item())
    if np.iscomplexobj(out):
        out = np.where(np.abs(out.imag) < 1e-9, out.real, np.nan)
    out = np.asarray(out, dtype=float)
    out[~np.isfinite(out)] = np.nan
    return out


def _friendly_error(exc: Exception) -> str:
    message = str(exc).strip()
    if "Invalid limits" in message:
        return "invalid interval"
    if "not a valid function" in message:
        return "unknown function"
    if message.startswith("invalid syntax") or "unexpected" in message:
        return "syntax error"
    return message or exc.__class__.__name__


def collect_parameters(
    expressions: list[Expression],
    existing: dict[str, Parameter] | None = None,
) -> dict[str, Parameter]:
    existing = existing or {}
    result: dict[str, Parameter] = {}
    for expression in expressions:
        for name in expression.params:
            if name in result:
                continue
            parameter = existing.get(name)
            if parameter is None or parameter.name != name:
                parameter = Parameter(name=name)
            result[name] = parameter
    return result
