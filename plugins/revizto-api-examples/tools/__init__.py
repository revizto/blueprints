"""The tools. Each tool is a module here plus a page in web/. To add a tool:

1. write tools/<name>.py: register its API calls with `route()` and call `register_tool()` for the home page,
2. add web/<name>.html (and its script and style in web/assets/) and register it with `page("/<name>", "<name>")`,
3. import the module in `load_all()` below.
"""
from core.server import page, route

TOOLS = []


def register_tool(tool_id, title, path, summary):
    """Put a tool's card on the home page. (Settings is not a tool: it is reached from the Menu.)"""
    TOOLS.append({"id": tool_id, "title": title, "path": path, "summary": summary})


page("/", "home")


@route("GET", "/api/tools", public=True)
def api_tools(req):
    return TOOLS


def load_all():
    from . import common_api, settings, object_data_checker, issue_creator_from_photos, issue_creator_from_csv  # noqa: F401  (importing registers their pages and API calls)
