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

## 1. Starting or Inspecting Tasks
1. Call `get_my_workplace` to inspect active queue tasks, running timers,
   today's planned tasks (`planned_task_ids`), and completed-today items.
2. To look up older, `Hold`, `Testing L2`, or `Delivery Completed` tasks shown
   in `/taskplannernew11`, call `list_taskplanner_tasks`.
3. When the user starts working on a specific task here, call `start_task_timer`
   with `task_id` (use `mode: "ask"` if unsure whether another timer is active).
4. If the work done in Antigravity does not exist in HRMS yet, call
   `list_projects_and_employees` first to get the exact `project_id`, then
   confirm project/title/type before calling `create_tasks`.

## 2. Syncing Finished Work (Hybrid Auto-Sync + Confirm)

Follow these two rules when a task is completed or updated in Antigravity:

- **Auto-Sync When Unambiguous:**
  If the user finishes a task or asks to sync/complete it AND:
  1. The target `taskplanner_id` is clear (for example, started via
     `start_task_timer` in this session, uniquely matched by ID/title, or the
     sole running timer in `active_sessions`), AND
  2. The target status is clear (default `Testing L1` for developer completion
     unless the user specifies `Delivery Completed`, `Testing L2`, or
     `In Progress`),
  immediately call `complete_and_sync_task` with:
  - `task_id`
  - `status` (`Testing L1` by default on dev completion)
  - `description` (concise summary of verified changes/checks)
  - `code_description` (technical details/files changed for `/taskplannernew11`)
  - `start_time` / `end_time` only if explicitly provided by the user and no
    live timer is running.

- **Confirm Before Syncing When Ambiguous:**
  Ask the user first if:
  1. Multiple candidate tasks exist or no `taskplanner_id` is identified,
  2. It is unclear whether the task should move to `Testing L1`, `Testing L2`,
     `Delivery Completed`, or remain `In Progress`, or
  3. No timer was running and the user wants time hours logged without having
     stated `start_time` and `end_time`.

## 3. Verification
After `complete_and_sync_task` or `create_tasks`, verify the returned
`status: "success"`, `sync_mode`, updated task status, and logged duration,
then report the synced `taskplanner_id`, new status, and logged time concisely.
