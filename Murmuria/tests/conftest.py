import json
import random

import pytest

from engine.config import cargar_config
from engine.modelos import crear_pueblo, crear_estado


@pytest.fixture
def cfg():
    return cargar_config()


@pytest.fixture
def pueblo():
    return crear_pueblo(random.Random(1))


@pytest.fixture
def estado(cfg):
    return crear_estado(cfg)
