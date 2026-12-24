import logging
from datetime import datetime, timezone

import psycopg

logger = logging.getLogger(__name__)

MODIFIABLE_CONTEXTS = {"user", "superuser"}


async def get_all_settings(
    conn: psycopg.AsyncConnection,
    category: str | None = None,
    search: str | None = None,
    context: str | None = None,
    page: int = 1,
    limit: int = 50,
) -> tuple[list[dict], int]:
    """Fetch settings from pg_settings with optional filtering."""
    base_query = """
        SELECT name, setting, unit, category, short_desc, extra_desc,
               context, vartype, source, min_val, max_val, enumvals,
               boot_val, reset_val, pending_restart
        FROM pg_settings
        WHERE 1=1
    """
    count_query = "SELECT count(*) FROM pg_settings WHERE 1=1"
    params: list = []
    filters = ""

    if category:
        filters += " AND category ILIKE %s"
        params.append(f"%{category}%")
    if search:
        filters += " AND (name ILIKE %s OR short_desc ILIKE %s)"
        params.append(f"%{search}%")
        params.append(f"%{search}%")
    if context:
        filters += " AND context = %s"
        params.append(context)

    count_params = list(params)
    base_query += filters + " ORDER BY category, name"
    count_query += filters

    offset = (page - 1) * limit
    base_query += " LIMIT %s OFFSET %s"
    params.extend([limit, offset])

    async with conn.cursor() as cur:
        await cur.execute(count_query, count_params)
        row = await cur.fetchone()
        total = row["count"]

        await cur.execute(base_query, params)
        rows = await cur.fetchall()

    settings = []
    for row in rows:
        enumvals = row["enumvals"]
        # psycopg returns postgres arrays as Python lists already
        if isinstance(enumvals, str):
            enumvals = [v.strip() for v in enumvals.strip("{}").split(",") if v.strip()]

        settings.append({
            "name": row["name"],
            "current_value": row["setting"],
            "unit": row["unit"],
            "category": row["category"],
            "short_desc": row["short_desc"],
            "extra_desc": row["extra_desc"],
            "context": row["context"],
            "vartype": row["vartype"],
            "source": row["source"],
            "min_val": row["min_val"],
            "max_val": row["max_val"],
            "enumvals": enumvals if enumvals else None,
            "boot_val": row["boot_val"],
            "reset_val": row["reset_val"],
            "pending_restart": row["pending_restart"],
            "can_modify": row["context"] in MODIFIABLE_CONTEXTS,
        })

    return settings, total


async def get_setting(conn: psycopg.AsyncConnection, name: str) -> dict | None:
    """Fetch a single setting by name."""
    async with conn.cursor() as cur:
        await cur.execute(
            """SELECT name, setting, unit, category, short_desc, extra_desc,
                      context, vartype, source, min_val, max_val, enumvals,
                      boot_val, reset_val, pending_restart
               FROM pg_settings WHERE name = %s""",
            [name],
        )
        row = await cur.fetchone()

    if not row:
        return None

    enumvals = row["enumvals"]
    if isinstance(enumvals, str):
        enumvals = [v.strip() for v in enumvals.strip("{}").split(",") if v.strip()]

    return {
        "name": row["name"],
        "current_value": row["setting"],
        "unit": row["unit"],
        "category": row["category"],
        "short_desc": row["short_desc"],
        "extra_desc": row["extra_desc"],
        "context": row["context"],
        "vartype": row["vartype"],
        "source": row["source"],
        "min_val": row["min_val"],
        "max_val": row["max_val"],
        "enumvals": enumvals if enumvals else None,
        "boot_val": row["boot_val"],
        "reset_val": row["reset_val"],
        "pending_restart": row["pending_restart"],
        "can_modify": row["context"] in MODIFIABLE_CONTEXTS,
    }


def validate_setting_value(setting: dict, value: str) -> tuple[bool, str | None]:
    """Validate a setting value against its metadata."""
    vartype = setting.get("vartype")

    if vartype == "bool":
        if value.lower() not in ("on", "off", "true", "false", "yes", "no", "1", "0"):
            return False, "Must be a boolean value (on/off, true/false)"

    elif vartype == "integer":
        try:
            num = int(value)
        except ValueError:
            return False, "Must be an integer"
        min_val = setting.get("min_val")
        max_val = setting.get("max_val")
        if min_val is not None and num < int(min_val):
            return False, f"Must be >= {min_val}"
        if max_val is not None and num > int(max_val):
            return False, f"Must be <= {max_val}"

    elif vartype == "real":
        try:
            num = float(value)
        except ValueError:
            return False, "Must be a number"
        min_val = setting.get("min_val")
        max_val = setting.get("max_val")
        if min_val is not None and num < float(min_val):
            return False, f"Must be >= {min_val}"
        if max_val is not None and num > float(max_val):
            return False, f"Must be <= {max_val}"

    elif vartype == "enum":
        enumvals = setting.get("enumvals") or []
        if value not in enumvals:
            return False, f"Must be one of: {', '.join(enumvals)}"

    return True, None


async def update_setting(
    conn: psycopg.AsyncConnection,
    name: str,
    value: str,
    changed_by: str,
    notes: str | None = None,
    apply_immediately: bool = True,
    *,
    permissions: set[str],
) -> dict:
    """Update a PostgreSQL setting and record the change.

    `permissions` are the caller's: changing a setting needs `write:<context>`.
    """
    setting = await get_setting(conn, name)
    if not setting:
        return {"success": False, "message": f"Setting '{name}' not found"}

    if not setting["can_modify"]:
        return {
            "success": False,
            "message": f"Setting '{name}' cannot be modified at runtime (context: {setting['context']})",
        }

    if f"write:{setting['context']}" not in permissions:
        return {
            "success": False,
            "forbidden": True,
            "message": f"Your role cannot change {setting['context']} settings",
        }

    valid, error = validate_setting_value(setting, value)
    if not valid:
        return {"success": False, "message": f"Validation failed: {error}"}

    old_value = setting["current_value"]
    applied = False

    if apply_immediately:
        try:
            # A nested transaction, so a value the server rejects does not abort
            # the outer one and take the rest of a batch down with it.
            async with conn.transaction(), conn.cursor() as cur:
                await cur.execute("SELECT set_config(%s, %s, false)", [name, value])
            applied = True
        except Exception as e:
            logger.error("Failed to apply setting %s: %s", name, e)
            return {"success": False, "message": f"Failed to apply: {e}"}

    # Record the change
    async with conn.cursor() as cur:
        await cur.execute(
            """INSERT INTO config_change_history
               (parameter_name, old_value, new_value, changed_by, change_context, applied, applied_at, notes)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
               RETURNING id""",
            [
                name,
                old_value,
                value,
                changed_by,
                setting["context"],
                applied,
                datetime.now(timezone.utc) if applied else None,
                notes,
            ],
        )
        row = await cur.fetchone()
        change_id = row["id"]

    return {
        "success": True,
        "change_id": change_id,
        "requires_restart": setting["pending_restart"] or False,
        "applied": applied,
        "message": "Setting updated successfully" if applied else "Change recorded (not yet applied)",
    }


async def get_change_history(
    conn: psycopg.AsyncConnection,
    parameter_name: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    changed_by: str | None = None,
    limit: int = 50,
) -> list[dict]:
    """Fetch change history with optional filters."""
    query = "SELECT * FROM config_change_history WHERE 1=1"
    params: list = []

    if parameter_name:
        query += " AND parameter_name = %s"
        params.append(parameter_name)
    if start_date:
        query += " AND changed_at >= %s"
        params.append(start_date)
    if end_date:
        query += " AND changed_at <= %s"
        params.append(end_date)
    if changed_by:
        query += " AND changed_by = %s"
        params.append(changed_by)

    query += " ORDER BY changed_at DESC LIMIT %s"
    params.append(limit)

    async with conn.cursor() as cur:
        await cur.execute(query, params)
        rows = await cur.fetchall()

    return [dict(row) for row in rows]


async def rollback_change(
    conn: psycopg.AsyncConnection,
    change_id: int,
    rolled_back_by: str,
    *,
    permissions: set[str],
) -> dict:
    """Rollback a specific change by restoring the old value."""
    async with conn.cursor() as cur:
        await cur.execute("SELECT * FROM config_change_history WHERE id = %s", [change_id])
        change = await cur.fetchone()

    if not change:
        return {"success": False, "message": "Change not found"}

    name = change["parameter_name"]
    old_value = change["old_value"]

    if old_value is None:
        return {"success": False, "message": "No previous value to rollback to"}

    result = await update_setting(
        conn,
        name,
        old_value,
        rolled_back_by,
        notes=f"Rollback of change #{change_id}",
        permissions=permissions,
    )

    if result["success"]:
        # Link the rollback to the original change
        async with conn.cursor() as cur:
            await cur.execute(
                "UPDATE config_change_history SET rollback_id = %s WHERE id = %s",
                [change_id, result["change_id"]],
            )

    return {
        "success": result["success"],
        "new_change_id": result.get("change_id"),
        "message": result["message"],
    }


async def ensure_audit_schema(conn: psycopg.AsyncConnection):
    """Create audit tables if they don't exist."""
    async with conn.cursor() as cur:
        await cur.execute("""
            CREATE TABLE IF NOT EXISTS config_change_history (
                id SERIAL PRIMARY KEY,
                parameter_name VARCHAR(255) NOT NULL,
                old_value TEXT,
                new_value TEXT,
                changed_by VARCHAR(255) NOT NULL,
                changed_at TIMESTAMPTZ DEFAULT NOW(),
                change_context VARCHAR(50),
                applied BOOLEAN DEFAULT FALSE,
                applied_at TIMESTAMPTZ,
                rollback_id INTEGER REFERENCES config_change_history(id),
                notes TEXT,
                session_id VARCHAR(255)
            )
        """)
        await cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_change_history_param
            ON config_change_history(parameter_name)
        """)
        await cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_change_history_time
            ON config_change_history(changed_at)
        """)
        await cur.execute("""
            CREATE TABLE IF NOT EXISTS saved_configurations (
                id SERIAL PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                description TEXT,
                configuration JSONB NOT NULL,
                created_by VARCHAR(255) NOT NULL,
                created_at TIMESTAMPTZ DEFAULT NOW(),
                tags TEXT[]
            )
        """)
    await conn.commit()
