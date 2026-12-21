---
name: i5smarthr-task-sync
description: >-
  Syncs IFT082 development tasks, live work timers, code implementation notes,
  and completion statuses between Antigravity and hr.i5apps.tech (/myworkplace
  and /taskplannernew11) using the i5smarthr-tasks MCP server (hr). Use when
  viewing tasks, starting work on an HRMS task, or syncing finished Antigravity
  work back to i5 SmartHR.
---

# i5 SmartHR Task Sync (`IFT082`)

Use the `i5smarthr-tasks` (`hr`) MCP tools to keep Antigravity work
synchronized with both `hr.i5apps.tech/myworkplace` and
`hr.i5apps.tech/taskplannernew11` (both share `t_taskplannernew_t`,
`taskplanner_update_t`, and `tb_taskplanner_logs`).

## 1. Check Existing Open Tasks First (Before Creating Anything)

Whenever the user invokes `/i5smarthr-task-sync`, starts working on a task, or
asks to sync completed work:

1. Call `get_my_workplace` (and `list_taskplanner_tasks` if needed for `Pending`,
   `In Progress`, `Rework`, `Hold`, or `Testing L2` items) to inspect all
   existing open tasks assigned to the user.
2. **Match against existing `In Progress`, `Pending`, or `Rework` tasks first:**
   - **If a related task ALREADY exists in `In Progress`, `Pending`, or `Rework`:**
     - **Inform the user immediately** with its `#<taskplanner_id>`, project,
       title, and current status (e.g., *"Already `#12345` (`In Progress` /
       `Pending`) irukku — indha task-la timer start / sync pannattuma?"*).
     - Do **not** create a duplicate task. Once confirmed (or if the user
       already started/referenced that `#<taskplanner_id>` unambiguously), use
       `start_task_timer` or `complete_and_sync_task`.
   - **If NO related `In Progress` / `Pending` / `Rework` task exists:**
     - Call `list_projects_and_employees` to look up the exact `project_id`.
     - **Show the proposed task list / details first and ask confirmation
       before calling `create_tasks`** (unless the user explicitly approved
       creating it in advance).

## 2. Task Planner Fields (`level`, `duration`, `code_status`, `code_description`)

Whenever creating (`create_tasks`) or syncing (`complete_and_sync_task`) a task,
include all relevant `/taskplannernew11` fields:
- `level`: `L1` | `L2` | `L3` | `L3+` | `L4` | `L5` | `L6`
- `duration`: planned duration in minutes (defaults to logged minutes when
  `start_time`–`end_time` are provided)
- `code_status`: `Normal` (default) or `Critical`
- `description`: concise summary of verified work completed
- `code_description`: technical implementation notes / files / tests

## 3. Syncing Finished Work (Hybrid Auto-Sync + Confirm)

- **Auto-Sync When Unambiguous:**
  If the user finishes a task or asks to sync/complete it AND:
  1. The target `#<taskplanner_id>` is unambiguous (for example, its timer was
     started via `start_task_timer` in this session, or only one matching open
     task exists and the user named it), AND
  2. The target status (`Testing L1`, `Testing L2`, `Delivery Completed`, or
     `In Progress`) is clear,
  call `complete_and_sync_task` with `task_id`, `status`, `description`,
  `code_description`, `level`, `duration`, `code_status`, and `start_time` /
  `end_time` only if explicitly provided by the user and no timer is running.

- **Confirm First When Ambiguous or Creating New:**
  Always show the matched existing task or proposed new task list first and wait
  for user OK if:
  1. Multiple matching `In Progress` / `Pending` tasks exist,
  2. No matching open task exists (creating a new task),
  3. Target status or unrecorded `start_time`/`end_time` is unclear.

## 4. Verification
After `complete_and_sync_task` or `create_tasks`, verify `status: "success"`,
`sync_mode` / `created_ids`, updated status, `level`, `duration`, `code_status`,
and logged duration, then report concisely.
