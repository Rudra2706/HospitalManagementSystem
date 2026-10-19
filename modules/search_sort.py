from modules.database import get_connection


SEARCHABLE_FIELDS = {
    "patients": {
        "patient_id",
        "full_name",
        "phone",
        "gender",
        "blood_group",
    },
    "doctors": {
        "doctor_id",
        "full_name",
        "specialization",
        "phone",
        "email",
    },
}

SORTABLE_FIELDS = {
    "patients": {
        "patient_id",
        "full_name",
        "age",
        "gender",
        "created_at",
    },
    "doctors": {
        "doctor_id",
        "full_name",
        "specialization",
        "consultation_fee",
        "available",
        "created_at",
    },
}


def _validate_table(table):
    """Validate the requested database table."""

    if table not in SEARCHABLE_FIELDS:
        raise ValueError("Table must be 'patients' or 'doctors'.")


def _validate_sort_field(table, sort_by):
    """Validate a sort field against the allowed fields."""

    _validate_table(table)

    if sort_by not in SORTABLE_FIELDS[table]:
        raise ValueError(
            f"Invalid sort field for {table}: {sort_by}"
        )


def search_records(table, field, search_term):
    """Search patients or doctors using an allowed field."""

    _validate_table(table)

    if field not in SEARCHABLE_FIELDS[table]:
        raise ValueError(f"Invalid search field for {table}: {field}")

    if not isinstance(search_term, str) or not search_term.strip():
        raise ValueError("Search term cannot be empty.")

    query = (
        f"SELECT * FROM {table} "
        f"WHERE CAST({field} AS CHAR) LIKE %s "
        f"ORDER BY {table[:-1] + '_id' if table != 'patients' else 'patient_id'}"
    )

    connection = get_connection()

    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, (f"%{search_term.strip()}%",))
        return cursor.fetchall()

    finally:
        if cursor is not None:
            cursor.close()
        if connection.is_connected():
            connection.close()


def sort_records(table, sort_by, descending=False):
    """Return all records sorted by an allowed field."""

    _validate_sort_field(table, sort_by)

    if not isinstance(descending, bool):
        raise ValueError("descending must be True or False.")

    direction = "DESC" if descending else "ASC"

    query = f"SELECT * FROM {table} ORDER BY {sort_by} {direction}"

    connection = get_connection()

    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query)
        return cursor.fetchall()

    finally:
        if cursor is not None:
            cursor.close()
        if connection.is_connected():
            connection.close()