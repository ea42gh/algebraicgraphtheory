"""Keep optional real-browser checks explicit and out of normal course execution."""
def pytest_addoption(parser):
    parser.addoption("--ui", action="store_true", help="Run the installed-browser viewer workflows")


def pytest_ignore_collect(collection_path, config):
    return collection_path.name == "browser" and not config.getoption("--ui")
