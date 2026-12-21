#!/usr/bin/env python3
"""Stdio MCP server bridging Antigravity to hr.i5apps.tech /api/myworkplace/*."""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request


SERVER_NAME = "i5smarthr-tasks-hr"
SERVER_VERSION = "1.0.0"
DEFAULT_PROTOCOL_VERSION = "2024-11-05"
REQUEST_TIMEOUT_SEC = 20


class ApiError(Exception):
    """Raised when the hr.i5apps.tech API returns an error or cannot be reached."""

    def __init__(self, message, status_code=None, details=None):
        super(ApiError, self).__init__(message)
        self.status_code = status_code
        self.details = details


def _base_url():
    url = os.environ.get("I5HR_BASE_URL", "https://hr.i5apps.tech").strip()
    return url.rstrip("/")


def _api_token():
    token = os.environ.get("I5HR_API_TOKEN", "").strip()
    if not token or token == "${I5HR_API_TOKEN}":
        raise ApiError(
            "I5HR_API_TOKEN is not configured. Generate a permanent token in hr.i5apps.tech/myworkplace (MCP Token button) and paste it into i5smarthr-tasks plugin settings."
        )
    return token


def _http_request(method, path, payload=None, query=None):
    url = _base_url() + path
    if query:
        filtered = dict((k, v) for k, v in query.items() if v is not None and v != "")
        if filtered:
            url += "?" + urllib.parse.urlencode(filtered)

    headers = {
        "Accept": "application/json",
        "token": _api_token(),
        "User-Agent": "antigravity-i5smarthr-mcp/1.0",
    }

    body_bytes = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body_bytes = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(url, data=body_bytes, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_SEC) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raw_err = exc.read().decode("utf-8", errors="replace")
        parsed = None
        try:
            parsed = json.loads(raw_err)
        except Exception:
            parsed = None
        msg = (parsed or {}).get("message") or ("HTTP " + str(exc.code) + " from " + path)
        raise ApiError(msg, status_code=exc.code, details=parsed)
    except urllib.error.URLError as exc:
        raise ApiError("Network error calling " + url + ": " + str(exc.reason))
    except Exception as exc:
        raise ApiError("Unexpected error calling " + path + ": " + str(exc))


def _compact_dashboard_payload(resp_json, include_lookups=False):
    data = resp_json.get("data") or {}
    compact = {
        "status": resp_json.get("status", "success"),
        "message": resp_json.get("message", ""),
        "today": data.get("today"),
        "server_time": data.get("server_time"),
        "employee_number": data.get("employee_number"),
        "employee_name": data.get("employee_name"),
        "active_session": data.get("active_session"),
        "active_sessions": data.get("active_sessions", []),
        "planned_task_ids": data.get("planned_task_ids", []),
        "attendance": data.get("attendance"),
        "analysis_summary": (data.get("analysis") or {}).get("summary"),
        "goal": (data.get("analysis") or {}).get("goal"),
        "productivity": (data.get("analysis") or {}).get("productivity"),
        "recommendations": (data.get("analysis") or {}).get("recommendations", []),
        "l2_completed_today": data.get("l2_completed_today", []),
        "tasks": data.get("tasks", []),
    }
    if "created_ids" in resp_json:
        compact["created_ids"] = resp_json["created_ids"]
    if "moved_ids" in resp_json:
        compact["moved_ids"] = resp_json["moved_ids"]
    if "running_sessions" in resp_json:
        compact["running_sessions"] = resp_json["running_sessions"]
    if "target_task" in resp_json:
        compact["target_task"] = resp_json["target_task"]
    if include_lookups:
        compact["all_projects"] = data.get("all_projects", [])
        compact["given_by_list"] = data.get("given_by_list", [])
    return compact


def tool_get_my_workplace(args):
    query = {}
    if args.get("date"):
        query["date"] = args["date"]
    resp = _http_request("GET", "/api/myworkplace/data", query=query)
    return _compact_dashboard_payload(resp, include_lookups=bool(args.get("include_lookups", False)))


def tool_list_taskplanner_tasks(args):
    body = {}
    for key in ("scope", "status", "project_id", "from_date", "to_date", "search", "limit"):
        if args.get(key) is not None and args.get(key) != "":
            body[key] = args[key]
    return _http_request("POST", "/api/myworkplace/taskplanner-tasks", payload=body)


def tool_list_projects_and_employees(args):
    resp = _http_request("GET", "/api/myworkplace/data")
    data = resp.get("data") or {}
    projects = data.get("all_projects", [])
    employees = data.get("given_by_list", [])
    search = str(args.get("search", "")).strip().lower()
    if search:
        projects = [p for p in projects if search in str(p.get("project_name", "")).lower()]
        employees = [
            e
            for e in employees
            if search in str(e.get("first_name", "")).lower()
            or search in str(e.get("employee_number", "")).lower()
        ]
    return {
        "status": "success",
        "projects_count": len(projects),
        "projects": projects,
        "employees_count": len(employees),
        "employees": employees,
    }


def tool_get_task_details(args):
    task_id = int(args["task_id"])
    return _http_request("GET", "/api/myworkplace/task/" + str(task_id))


def tool_start_task_timer(args):
    payload = {
        "task_id": int(args["task_id"]),
        "mode": args.get("mode") or "replace",
    }
    resp = _http_request("POST", "/api/myworkplace/start", payload=payload)
    return _compact_dashboard_payload(resp)


def _attach_optional_metadata(payload, args):
    for key in ("code_description", "level", "code_status"):
        val = str(args.get(key) or "").strip()
        if val:
            payload[key] = val
    dur = args.get("duration")
    if dur is not None and dur != "":
        payload["duration"] = int(dur)


def tool_complete_and_sync_task(args):
    task_id = int(args["task_id"])
    status = str(args["status"])
    start_time = str(args.get("start_time") or "").strip()
    end_time = str(args.get("end_time") or "").strip()
    work_date = str(args.get("work_date") or "").strip()
    description = str(args.get("description") or "").strip()
    percentage = args.get("percentage")
    update_id = args.get("update_id")

    if bool(start_time) ^ bool(end_time):
        if start_time and not end_time:
            raise ApiError("Provide both start_time and end_time when logging a manual session.")

    has_running = False
    if not start_time:
        current = _http_request("GET", "/api/myworkplace/data")
        active_sessions = (current.get("data") or {}).get("active_sessions", [])
        for sess in active_sessions:
            if int(sess.get("task_id", 0)) == task_id:
                if update_id is None or int(sess.get("update_id", 0)) == int(update_id):
                    has_running = True
                    break

    if has_running and not start_time:
        payload = {"task_id": task_id, "status": status}
        if update_id is not None:
            payload["update_id"] = int(update_id)
        if percentage is not None:
            payload["percentage"] = percentage
        if description:
            payload["description"] = description
        if end_time:
            payload["end_time"] = end_time
        _attach_optional_metadata(payload, args)
        resp = _http_request("POST", "/api/myworkplace/end", payload=payload)
        out = _compact_dashboard_payload(resp)
        out["sync_mode"] = "ended_running_timer"
        return out

    if start_time and end_time:
        payload = {
            "task_id": task_id,
            "start_time": start_time,
            "end_time": end_time,
            "status": status,
        }
        if work_date:
            payload["work_date"] = work_date
        if percentage is not None:
            payload["percentage"] = percentage
        if description:
            payload["description"] = description
        _attach_optional_metadata(payload, args)
        resp = _http_request("POST", "/api/myworkplace/log-session", payload=payload)
        out = _compact_dashboard_payload(resp)
        out["sync_mode"] = "logged_manual_session"
        return out

    if end_time and not start_time:
        raise ApiError(
            "Task #" + str(task_id) + " has no running timer session. Provide both start_time and end_time (HH:MM) to log time, or omit end_time to update status and notes only."
        )

    payload = {"task_id": task_id, "status": status}
    if description:
        payload["reason"] = description
    if percentage is not None:
        payload["percentage"] = percentage
    _attach_optional_metadata(payload, args)
    resp = _http_request("POST", "/api/myworkplace/quick-status", payload=payload)
    out = _compact_dashboard_payload(resp)
    out["sync_mode"] = "status_and_notes_only"
    return out


def tool_pause_or_end_all_timers(args):
    action = str(args.get("action", "pause_all"))
    if action == "end_all":
        payload = {}
        if args.get("status"):
            payload["status"] = args["status"]
        if args.get("description"):
            payload["description"] = args["description"]
        resp = _http_request("POST", "/api/myworkplace/end-all", payload=payload)
    else:
        resp = _http_request("POST", "/api/myworkplace/pause-all", payload={})
    return _compact_dashboard_payload(resp)


def tool_create_tasks(args):
    payload = {"tasks": args["tasks"]}
    if "start_first" in args:
        payload["start_first"] = bool(args["start_first"])
    if args.get("view_date"):
        payload["view_date"] = args["view_date"]
    resp = _http_request("POST", "/api/myworkplace/create-tasks", payload=payload)
    return _compact_dashboard_payload(resp)


def tool_carry_forward_tasks(args):
    payload = {
        "task_ids": [int(x) for x in args["task_ids"]],
        "to_date": str(args["to_date"]),
    }
    resp = _http_request("POST", "/api/myworkplace/carry-forward", payload=payload)
    return _compact_dashboard_payload(resp)


def tool_save_quick_note(args):
    payload = {
        "task_id": int(args["task_id"]),
        "note": str(args.get("note", "")),
    }
    resp = _http_request("POST", "/api/myworkplace/save-note", payload=payload)
    return _compact_dashboard_payload(resp)


def tool_save_daily_plan(args):
    payload = {
        "task_ids": [int(x) for x in args.get("task_ids", [])],
    }
    if args.get("plan_date"):
        payload["plan_date"] = args["plan_date"]
    if "update_goal" in args:
        payload["update_goal"] = bool(args["update_goal"])
    resp = _http_request("POST", "/api/myworkplace/save-plan", payload=payload)
    return _compact_dashboard_payload(resp)


ALLOWED_STATUSES = [
    "Pending",
    "In Progress",
    "Testing L1",
    "Testing L2",
    "Delivery Completed",
    "Hold",
]

ALLOWED_LEVELS = ["L1", "L2", "L3", "L3+", "L4", "L5", "L6"]
ALLOWED_CODE_STATUSES = ["Critical", "Normal"]

TOOLS = [
    {
        "name": "get_my_workplace",
        "description": "Fetch IFT082's My Workplace queue (active tasks, running timers, today's completed tasks, daily plan, attendance, and time analysis) from hr.i5apps.tech.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "date": {"type": "string", "description": "Optional view date (YYYY-MM-DD, defaults to today in Asia/Kolkata)."},
                "include_lookups": {"type": "boolean", "description": "Include full projects and employees lists (default false)."},
            },
        },
    },
    {
        "name": "list_taskplanner_tasks",
        "description": "Query /taskplannernew11 tasks for IFT082 across all statuses (including Hold, Testing L2, Delivery Completed, Customer Completed) with filters.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "scope": {"type": "string", "enum": ["assigned", "given", "all"], "description": "Filter by assigned tasks, tasks given by IFT082, or both (default assigned)."},
                "status": {"type": "string", "description": "Exact status or comma-separated statuses, or ALL."},
                "project_id": {"type": "integer", "description": "Optional m_projects_t.project_id filter."},
                "from_date": {"type": "string", "description": "Optional start task_date (YYYY-MM-DD)."},
                "to_date": {"type": "string", "description": "Optional end task_date (YYYY-MM-DD)."},
                "search": {"type": "string", "description": "Keyword or numeric taskplanner_id search."},
                "limit": {"type": "integer", "description": "Max tasks to return (1-200, default 50)."},
            },
        },
    },
    {
        "name": "list_projects_and_employees",
        "description": "List active projects (project_id) and employees (employee_id) from hr.i5apps.tech, optionally filtered by keyword.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "search": {"type": "string", "description": "Optional case-insensitive filter on project name or employee name/number."},
            },
        },
    },
    {
        "name": "get_task_details",
        "description": "Get full task details, code_description, quick_note, time_logs, and status_logs for a specific taskplanner_id assigned to IFT082.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "integer", "description": "The t_taskplannernew_t.taskplanner_id."},
            },
            "required": ["task_id"],
        },
    },
    {
        "name": "start_task_timer",
        "description": "Start tracking time on an existing task in My Workplace and automatically transition Pending/Created/Rework status to In Progress.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "integer", "description": "The taskplanner_id to start."},
                "mode": {"type": "string", "enum": ["replace", "parallel", "ask"], "description": "replace (auto-pause other timers, default), parallel (run alongside), or ask (return confirm_required if another timer runs)."},
            },
            "required": ["task_id"],
        },
    },
    {
        "name": "complete_and_sync_task",
        "description": "Sync task completion/progress from Antigravity to hr.i5apps.tech (/myworkplace and /taskplannernew11). Automatically closes a running timer if active, logs explicit start_time..end_time if provided, or updates status + summary + code_description without fabricating time.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "integer", "description": "Target taskplanner_id."},
                "status": {"type": "string", "enum": ALLOWED_STATUSES, "description": "Target task status (typically Testing L1 when dev work finishes)."},
                "description": {"type": "string", "description": "Concise summary of work completed (stored on session/status log)."},
                "code_description": {"type": "string", "description": "Technical code/implementation details saved to code_description (visible in /taskplannernew11 and Task Details)."},
                "level": {"type": "string", "enum": ALLOWED_LEVELS, "description": "Task complexity level (L1, L2, L3, L3+, L4, L5, L6)."},
                "duration": {"type": "integer", "description": "Planned task duration in minutes."},
                "code_status": {"type": "string", "enum": ALLOWED_CODE_STATUSES, "description": "Code Status (Normal or Critical)."},
                "percentage": {"type": "number", "description": "Completion percentage (0-100; defaults to 100 for Testing L1/L2/Delivery Completed)."},
                "start_time": {"type": "string", "description": "Optional HH:MM (24-hour) session start time when no live timer was started."},
                "end_time": {"type": "string", "description": "Optional HH:MM (24-hour) session end time."},
                "work_date": {"type": "string", "description": "Optional YYYY-MM-DD work date (defaults to today)."},
                "update_id": {"type": "integer", "description": "Optional taskplanner_update_t.update_id when closing one of multiple running timers."},
            },
            "required": ["task_id", "status"],
        },
    },
    {
        "name": "pause_or_end_all_timers",
        "description": "Pause all active running timers (keeping tasks In Progress) or end all active running timers with a target status.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["pause_all", "end_all"]},
                "status": {"type": "string", "enum": ALLOWED_STATUSES, "description": "Target status when action=end_all (default Testing L1)."},
                "description": {"type": "string", "description": "Log note when action=end_all."},
            },
            "required": ["action"],
        },
    },
    {
        "name": "create_tasks",
        "description": "Create one or more tasks in hr.i5apps.tech assigned to IFT082, optionally logging a completed time session (start_time..end_time) or starting the first task timer immediately.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "tasks": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 50,
                    "items": {
                        "type": "object",
                        "properties": {
                            "project_id": {"type": "integer"},
                            "task": {"type": "string"},
                            "menu": {"type": "string"},
                            "priority": {"type": "string", "enum": ["Critical", "High", "Medium", "Low"]},
                            "type": {"type": "string", "enum": ["SR", "Project", "CR", "CR-Foc", "CR-Cost", "Support", "Demo"]},
                            "level": {"type": "string", "enum": ALLOWED_LEVELS, "description": "Task complexity level (L1..L6)."},
                            "duration": {"type": "integer", "description": "Planned duration in minutes (defaults to logged minutes when start/end provided)."},
                            "code_status": {"type": "string", "enum": ALLOWED_CODE_STATUSES, "description": "Code Status (Normal default or Critical)."},
                            "target_date": {"type": "string", "description": "YYYY-MM-DD"},
                            "work_date": {"type": "string", "description": "YYYY-MM-DD"},
                            "start_time": {"type": "string", "description": "HH:MM (24-hour)"},
                            "end_time": {"type": "string", "description": "HH:MM (24-hour)"},
                            "status": {"type": "string", "enum": ALLOWED_STATUSES},
                            "percentage": {"type": "number"},
                            "task_given_by": {"type": "integer"},
                            "description": {"type": "string"},
                            "code_description": {"type": "string"},
                        },
                        "required": ["project_id", "task"],
                    },
                },
                "start_first": {"type": "boolean", "description": "Start timer immediately on first created open task."},
                "view_date": {"type": "string", "description": "Optional YYYY-MM-DD view date."},
            },
            "required": ["tasks"],
        },
    },
    {
        "name": "carry_forward_tasks",
        "description": "Carry forward one or more active tasks to a new target/revision date (task_revision_date).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task_ids": {"type": "array", "items": {"type": "integer"}, "minItems": 1},
                "to_date": {"type": "string", "description": "New target revision date (YYYY-MM-DD)."},
            },
            "required": ["task_ids", "to_date"],
        },
    },
    {
        "name": "save_quick_note",
        "description": "Save or clear a personal quick note on a My Workplace task.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "integer"},
                "note": {"type": "string", "description": "Note text (empty string clears the note)."},
            },
            "required": ["task_id", "note"],
        },
    },
    {
        "name": "save_daily_plan",
        "description": "Save IFT082's daily task plan in My Workplace.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task_ids": {"type": "array", "items": {"type": "integer"}},
                "plan_date": {"type": "string", "description": "Optional YYYY-MM-DD plan date."},
                "update_goal": {"type": "boolean", "description": "Sync daily_goal count to planned tasks count."},
            },
            "required": ["task_ids"],
        },
    },
]

TOOL_HANDLERS = {
    "get_my_workplace": tool_get_my_workplace,
    "list_taskplanner_tasks": tool_list_taskplanner_tasks,
    "list_projects_and_employees": tool_list_projects_and_employees,
    "get_task_details": tool_get_task_details,
    "start_task_timer": tool_start_task_timer,
    "complete_and_sync_task": tool_complete_and_sync_task,
    "pause_or_end_all_timers": tool_pause_or_end_all_timers,
    "create_tasks": tool_create_tasks,
    "carry_forward_tasks": tool_carry_forward_tasks,
    "save_quick_note": tool_save_quick_note,
    "save_daily_plan": tool_save_daily_plan,
}


def _send_response(msg_id, result=None, error=None):
    payload = {"jsonrpc": "2.0", "id": msg_id}
    if error is not None:
        payload["error"] = error
    else:
        payload["result"] = result
    sys.stdout.write(json.dumps(payload) + "\n")
    sys.stdout.flush()


def _handle_request(req):
    method = req.get("method")
    msg_id = req.get("id")
    params = req.get("params") or {}

    if msg_id is None:
        return

    if method == "initialize":
        proto = params.get("protocolVersion") or DEFAULT_PROTOCOL_VERSION
        _send_response(
            msg_id,
            result={
                "protocolVersion": proto,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        )
        return

    if method == "ping":
        _send_response(msg_id, result={})
        return

    if method == "tools/list":
        _send_response(msg_id, result={"tools": TOOLS})
        return

    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        handler = TOOL_HANDLERS.get(name)
        if handler is None:
            _send_response(
                msg_id,
                result={
                    "content": [{"type": "text", "text": "Unknown tool: " + str(name)}],
                    "isError": True,
                },
            )
            return

        try:
            result = handler(arguments)
            _send_response(
                msg_id,
                result={
                    "content": [{"type": "text", "text": json.dumps(result, indent=2)}],
                    "isError": False,
                },
            )
        except ApiError as exc:
            err_obj = {"status": "error", "message": str(exc)}
            if exc.status_code is not None:
                err_obj["http_status"] = exc.status_code
            _send_response(
                msg_id,
                result={
                    "content": [{"type": "text", "text": json.dumps(err_obj, indent=2)}],
                    "isError": True,
                },
            )
        except KeyError as exc:
            _send_response(
                msg_id,
                result={
                    "content": [{"type": "text", "text": "Missing required parameter: " + str(exc)}],
                    "isError": True,
                },
            )
        except Exception as exc:
            _send_response(
                msg_id,
                result={
                    "content": [{"type": "text", "text": "MCP server error: " + str(exc)}],
                    "isError": True,
                },
            )
        return

    _send_response(
        msg_id,
        error={"code": -32601, "message": "Method not found: " + str(method)},
    )


def main():
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception as exc:
            sys.stderr.write("Invalid JSON input: " + str(exc) + "\n")
            sys.stderr.flush()
            continue
        if isinstance(req, dict):
            _handle_request(req)


if __name__ == "__main__":
    main()
