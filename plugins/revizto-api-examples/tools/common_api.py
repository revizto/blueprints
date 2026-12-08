"""API calls every tool needs: the account / license / project pickers and a project's lists, status and stamps."""
from core import hierarchy, issues, project_data
from core.revizto_api import ApiError
from core.server import connection_of, route


def _project(req):
    p = str(req.query.get("project", ""))
    if len(p) != 36:
        raise ApiError("Choose a project first.")
    return p


@route("GET", "/api/accounts")
def api_accounts(req):
    return hierarchy.list_accounts(connection_of(req))


@route("GET", "/api/licenses")
def api_licenses(req):
    return hierarchy.list_licenses(connection_of(req), str(req.query.get("account", "")))


@route("GET", "/api/license-projects")
def api_license_projects(req):
    """The account's licenses with their projects under them (what the Project dropdown shows)."""
    return hierarchy.license_projects(connection_of(req), str(req.query.get("account", "")))


@route("GET", "/api/projects")
def api_projects(req):
    return hierarchy.list_projects(connection_of(req), str(req.query.get("license", "")))


@route("GET", "/api/project")
def api_project(req):
    return project_data.project_bundle(connection_of(req), _project(req))


@route("GET", "/api/status")
def api_status(req):
    return project_data.properties_status(connection_of(req), _project(req))


@route("GET", "/api/stamps")
def api_stamps(req):
    return issues.stamp_templates(connection_of(req), _project(req))
