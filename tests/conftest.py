"""Fixtures."""
import pytest

import custom_components  # noqa: F401  # ours, before the test package puts its own in front

pytest_plugins = "pytest_homeassistant_custom_component"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations."""
    yield
