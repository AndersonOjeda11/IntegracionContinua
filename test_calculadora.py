import pytest

from calculadora import dividir, multiplicar, potencia, restar, sumar,modulo


def test_sumar():
    assert sumar(2, 3) == 5


def test_restar():
    assert restar(5, 3) == 2


def test_potencia():
    assert potencia(2, 3) == 8


def test_multiplicar():
    assert multiplicar(4, 5) == 20


def test_dividir():
    assert dividir(10, 4) == 2.5


def test_dividir_entre_cero():
    with pytest.raises(ZeroDivisionError):
        dividir(1, 0)

def test_modulo():
    assert modulo(10, 3) == 1