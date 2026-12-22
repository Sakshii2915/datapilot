import re
from typing import Set, Optional
import sqlglot
from sqlglot import exp, errors
from backend.app.schemas.query import ValidationResult
from backend.app.services.schema_service import ALLOWED_TABLES, INTERNAL_SYSTEM_TABLES
from backend.app.core.config import settings

# Single source of truth reused from schema_service
PERMITTED_TABLES: Set[str] = ALLOWED_TABLES

# Strictly forbidden AST expression classes
FORBIDDEN_AST_NODES = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Drop,
    exp.Alter,
    exp.Create,
    exp.Command,
    exp.TruncateTable,
    exp.Transaction,
    exp.Commit,
    exp.Rollback,
    exp.Grant,
    exp.Revoke,
    exp.Into,
    exp.Lock,
    exp.Pragma,
    exp.Attach,
    exp.Copy,
)

FORBIDDEN_IDENTIFIERS = {
    "pg_catalog",
    "information_schema",
    "sqlite_master",
    "sqlite_schema",
    "sqlite_sequence",
    "pg_tables",
    "pg_stat",
    "pg_user",
    "pg_roles",
    "pg_shadow",
    "pg_database",
    "current_user",
    "session_user",
    "query_history",
}

FORBIDDEN_FUNCTIONS = {
    "pg_sleep",
    "pg_read_file",
    "pg_read_binary_file",
    "pg_ls_dir",
    "pg_stat_file",
    "pg_terminate_backend",
    "pg_cancel_backend",
    "pg_reload_conf",
    "pg_advisory_lock",
    "pg_advisory_xact_lock",
    "pg_backend_pid",
    "has_table_privilege",
    "lo_import",
    "lo_export",
    "dblink",
    "dblink_exec",
    "dblink_connect",
    "set_config",
    "current_setting",
    "query_to_xml",
    "inet_server_addr",
    "current_database",
    "current_schemas",
    "version",
    "generate_series",
    "repeat",
}


class SQLValidator:
    def __init__(
        self,
        permitted_tables: Optional[Set[str]] = None,
        max_limit: int = 100,
        dialect: Optional[str] = None,
    ):
        self.permitted_tables = {t.lower() for t in (permitted_tables or PERMITTED_TABLES)}
        self.max_limit = max_limit or settings.MAX_RESULT_ROWS
        ro_url = ""
        try:
            ro_url = settings.effective_readonly_db_url
        except Exception:
            ro_url = settings.DATABASE_URL
        self.dialect = dialect or ("sqlite" if "sqlite" in ro_url.lower() else "postgres")

    def validate_and_sanitize(self, sql_query: str) -> ValidationResult:
        """Performs strict AST-based SQL security validation using SQLGlot."""
        if not sql_query or not isinstance(sql_query, str) or not sql_query.strip():
            return ValidationResult(is_valid=False, error="Empty SQL query provided.")

        raw_sql = sql_query.strip()
        if raw_sql.startswith("```"):
            lines = raw_sql.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            raw_sql = "\n".join(lines).strip()

        # Step 1: Parse strictly with target dialect (no generic fallback mismatch)
        try:
            parsed_expressions = sqlglot.parse(raw_sql, read=self.dialect)
        except errors.ParseError as e:
            return ValidationResult(
                is_valid=False,
                error=f"SQL syntax error: Unable to parse query AST ({str(e)})",
            )

        parsed_expressions = [e for e in parsed_expressions if e is not None]
        if not parsed_expressions:
            return ValidationResult(is_valid=False, error="No executable SQL statements found.")
        if len(parsed_expressions) > 1:
            return ValidationResult(
                is_valid=False,
                error="Security rejection: Multiple SQL statements are strictly prohibited.",
            )

        root_expr = parsed_expressions[0]

        # Step 2: Only allow SELECT / UNION / INTERSECT / EXCEPT roots
        if not isinstance(root_expr, (exp.Select, exp.Union)):
            return ValidationResult(
                is_valid=False,
                error=(
                    "Security rejection: Only read-only SELECT queries are permitted "
                    f"(received {root_expr.__class__.__name__})."
                ),
            )

        # Step 3: Block forbidden AST nodes anywhere in the tree
        for node in root_expr.walk():
            if isinstance(node, FORBIDDEN_AST_NODES):
                return ValidationResult(
                    is_valid=False,
                    error=f"Security rejection: Restricted construct '{node.__class__.__name__}' is prohibited.",
                )

            # Block dangerous functions via AST inspection (Anonymous and typed Func nodes)
            if isinstance(node, exp.Anonymous):
                fn_name = (node.name or "").lower()
                if fn_name in FORBIDDEN_FUNCTIONS or fn_name.startswith("pg_"):
                    return ValidationResult(
                        is_valid=False,
                        error=f"Security rejection: Restricted function '{fn_name}' is prohibited.",
                    )
            elif isinstance(node, exp.Func):
                fn_sql_name = node.sql_name().lower() if hasattr(node, "sql_name") else ""
                if fn_sql_name in FORBIDDEN_FUNCTIONS or fn_sql_name.startswith("pg_"):
                    return ValidationResult(
                        is_valid=False,
                        error=f"Security rejection: Restricted function '{fn_sql_name}' is prohibited.",
                    )

        # Step 4: Word-boundary check for restricted system catalogs, internal tables & functions
        sql_lower = root_expr.sql(dialect=self.dialect).lower()
        for forbidden in FORBIDDEN_IDENTIFIERS:
            if re.search(rf"\b{re.escape(forbidden)}\b", sql_lower):
                return ValidationResult(
                    is_valid=False,
                    error=(
                        "Security rejection: Access to system catalog or restricted construct "
                        f"'{forbidden}' is prohibited."
                    ),
                )
        for fn in FORBIDDEN_FUNCTIONS:
            if re.search(rf"\b{re.escape(fn)}\s*\(", sql_lower):
                return ValidationResult(
                    is_valid=False,
                    error=f"Security rejection: Restricted function '{fn}' is prohibited.",
                )

        # Step 5: Collect CTE aliases & reject any alias shadowing internal/unauthorized tables
        cte_aliases: Set[str] = set()
        for with_node in root_expr.find_all(exp.With):
            for cte in with_node.expressions:
                if isinstance(cte, exp.CTE) and cte.alias:
                    alias = cte.alias.lower()
                    if alias in INTERNAL_SYSTEM_TABLES or alias in FORBIDDEN_IDENTIFIERS:
                        return ValidationResult(
                            is_valid=False,
                            error=f"Security rejection: CTE alias '{alias}' is prohibited.",
                        )
                    cte_aliases.add(alias)

        # Validate every referenced table strictly
        tables_accessed: Set[str] = set()
        for table_node in root_expr.find_all(exp.Table):
            t_name = (table_node.name or "").lower()
            t_db = (table_node.db or "").lower()
            t_catalog = (table_node.catalog or "").lower()

            if not t_name:
                continue

            if t_catalog:
                return ValidationResult(
                    is_valid=False,
                    error=f"Security rejection: Unauthorized catalog '{table_node.catalog}' access.",
                )

            if t_db and t_db not in ("public", ""):
                return ValidationResult(
                    is_valid=False,
                    error=f"Security rejection: Unauthorized schema '{table_node.db}' access.",
                )

            # Only treat an UNQUALIFIED reference as a CTE alias (never skip public.<cte_name>)
            if not t_db and t_name in cte_aliases:
                continue

            if t_name not in self.permitted_tables:
                return ValidationResult(
                    is_valid=False,
                    error=f"Security rejection: Access to unauthorized table '{t_name}' is forbidden.",
                )

            tables_accessed.add(t_name)

        if not tables_accessed:
            return ValidationResult(
                is_valid=False,
                error="Security rejection: Query does not reference any authorized tables.",
            )

        # Step 6: Enforce LIMIT strictly on the ROOT statement (never trust subquery LIMIT)
        sanitized_expr = root_expr.copy()
        root_limit = sanitized_expr.args.get("limit")

        if isinstance(root_limit, exp.Limit) and root_limit.expression is not None:
            try:
                limit_val = int(root_limit.expression.sql())
                if limit_val <= 0 or limit_val > self.max_limit:
                    root_limit.set("expression", exp.Literal.number(self.max_limit))
            except Exception:
                root_limit.set("expression", exp.Literal.number(self.max_limit))
        else:
            sanitized_expr = sanitized_expr.limit(self.max_limit)

        sanitized_sql = sanitized_expr.sql(dialect=self.dialect)

        return ValidationResult(
            is_valid=True,
            sanitized_sql=sanitized_sql,
            tables_accessed=sorted(list(tables_accessed)),
        )
