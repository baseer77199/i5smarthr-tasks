# i5 SmartHR Task Sync Guardrails (IFT082)

- Always check existing `In Progress`, `Pending`, and `Rework` tasks via `get_my_workplace` or `list_taskplanner_tasks` before creating any new task: if a related open task exists, inform the user with its `#taskplanner_id` and status instead of creating a duplicate; if none exists, ask confirmation before creating a new task.
- Always verify the exact `taskplanner_id` via `get_my_workplace`, `list_taskplanner_tasks`, or `get_task_details` before updating any task in `hr.i5apps.tech`.
- Auto-sync via `complete_and_sync_task` only when the user indicates the work is done/ready to sync and both `taskplanner_id` and target status (`Testing L1`, `Testing L2`, `Delivery Completed`, or `In Progress`) are unambiguous; otherwise confirm with the user first.
- Include `level` (`L1`..`L6`), `duration` (minutes), `code_status` (`Normal` or `Critical`), and `code_description` when creating or syncing tasks so `/taskplannernew11` columns stay complete.
- Never mark a task as `Testing L1`, `Testing L2`, or `Delivery Completed` unless the work and relevant verification in Antigravity are actually finished or the user explicitly instructs that status.
- Never fabricate `start_time`, `end_time`, or work duration minutes: rely on an active `Running` timer session or explicit user-provided `HH:MM` times; if neither exists, update status and notes without inventing hours.
- Never store or echo `I5HR_API_TOKEN`, `m_token`, passwords, or `.env` secrets inside task descriptions, `code_description`, quick notes, or workspace files.
