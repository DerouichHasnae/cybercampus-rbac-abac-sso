# import pytest

# from app import create_app
# from config import TestingConfig
# from extensions import db
# from security.authentication import reset_failures
# from seed import DEMO_PASSWORD, seed


# @pytest.fixture()
# def app():
#     app = create_app(TestingConfig)
#     with app.app_context():
#         seed()
#         reset_failures()
#         yield app
#         db.session.remove()


# @pytest.fixture()
# def client(app):
#     return app.test_client()


# @pytest.fixture()
# def login(app):
#     """login(client, 'student01') -> réponse"""
#     def _login(client, username, password=DEMO_PASSWORD):
#         return client.post("/login", data={"username": username, "password": password})
#     return _login
import pytest
from _pytest.terminal import TerminalReporter
from flask.testing import FlaskClient

from app import create_app
from config import TestingConfig
from extensions import db
from security.authentication import reset_failures
from seed import DEMO_PASSWORD, seed

# =====================================================================
#  1. Classement des tests par catégorie (ordre d'affichage)
# =====================================================================
GROUPS = [
    ("scenarios", "SCÉNARIOS T1 à T10 (énoncé du projet)"),
    ("auth", "AUTHENTIFICATION"),
    ("rbac", "RBAC - contrôle par rôle"),
    ("abac", "ABAC - contrôle par attributs"),
    ("access_control", "RBAC + ABAC combinés, sécurité"),
]


def _group_index(nodeid):
    low = nodeid.lower().split("::")[0]
    for i, (key, _) in enumerate(GROUPS):
        if key in low:
            return i
    return len(GROUPS)


def pytest_collection_modifyitems(items):
    items.sort(key=lambda it: _group_index(it.nodeid))   # tri stable


# =====================================================================
#  2. Mémorisation du code HTTP reçu pendant chaque test
# =====================================================================
_codes = []


class RecordingClient(FlaskClient):
    def open(self, *args, **kwargs):
        response = super().open(*args, **kwargs)
        _codes.append(response.status_code)
        return response


@pytest.fixture(autouse=True)
def _reset_codes():
    _codes.clear()
    yield


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when == "call":
        report.http_code = _codes[-1] if _codes else None


def pytest_report_teststatus(report, config):
    # On masque l'affichage par défaut (chemin, point, pourcentage) :
    # le résultat est affiché par CyberReporter, tout en gardant les statistiques.
    if report.when == "call":
        return report.outcome, "", ""


# =====================================================================
#  3. Afficheur personnalisé : sans chemin, sans pourcentage, avec couleurs
# =====================================================================
def _code_markup(code):
    if code == 403:
        return {"red": True, "bold": True}      # 403 en rouge
    if code is None:
        return {}
    if 200 <= code < 300:
        return {"green": True}
    if 300 <= code < 400:
        return {"cyan": True}
    return {"yellow": True}                     # 400, 401, 404, 405...


class CyberReporter(TerminalReporter):
    _current_group = None

    def pytest_runtest_logstart(self, nodeid, location):
        pass                                    # n'écrit plus "tests/test_x.py::"

    def pytest_runtest_logreport(self, report):
        super().pytest_runtest_logreport(report)   # met à jour les statistiques
        if report.when != "call":
            return

        idx = _group_index(report.nodeid)
        if idx != self._current_group:
            self._current_group = idx
            title = GROUPS[idx][1] if idx < len(GROUPS) else "AUTRES"
            self.write_line("")
            self.write_sep("-", title, bold=True, cyan=True)

        status_markup = {"passed": {"green": True, "bold": True},
                         "failed": {"red": True, "bold": True}}.get(report.outcome, {"yellow": True})
        code = getattr(report, "http_code", None)
        name = report.nodeid.split("::")[-1]
        if name.startswith("test_"):
            name = name[5:]

        self.write("  ")
        self.write(f"{report.outcome.upper():<7}", **status_markup)
        self.write(f"  HTTP {code}" if code is not None else "         ", **_code_markup(code))
        self.write("  " + name.replace("_", " "))
        self.write_line("")


@pytest.hookimpl(trylast=True)
def pytest_configure(config):
    standard = config.pluginmanager.getplugin("terminalreporter")
    if standard is not None:
        config.pluginmanager.unregister(standard)
        config.pluginmanager.register(CyberReporter(config), "terminalreporter")


# =====================================================================
#  4. Fixtures
# =====================================================================
@pytest.fixture()
def app():
    app = create_app(TestingConfig)
    app.test_client_class = RecordingClient
    with app.app_context():
        seed()
        reset_failures()
        yield app
        db.session.remove()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def login(app):
    def _login(client, username, password=DEMO_PASSWORD):
        return client.post("/login", data={"username": username, "password": password})
    return _login