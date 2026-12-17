"""Keep optional real-browser checks explicit and out of normal course execution."""
def pytest_addoption(parser):
    parser.addoption("--ui", action="store_true", help="Run the installed-browser viewer workflows")
    parser.addoption("--viewer-url", help="Use an existing Panel app server; its lifecycle remains caller-owned")
    parser.addoption("--native-gpu", action="store_true", help="Use the browser GPU backend instead of forcing SwiftShader")


def pytest_ignore_collect(collection_path, config):
    return collection_path.name == "browser" and not config.getoption("--ui")
