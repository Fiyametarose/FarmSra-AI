from django.db import migrations


def make_legacy_columns_optional(apps, schema_editor):
    AdvisoryResult = apps.get_model("advisory", "AdvisoryResult")
    table = AdvisoryResult._meta.db_table

    current_columns = {
        field.column
        for field in AdvisoryResult._meta.concrete_fields
    }

    with schema_editor.connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = current_schema()
              AND table_name = %s
              AND is_nullable = 'NO'
            """,
            [table],
        )
        legacy_columns = [
            name for (name,) in cursor.fetchall()
            if name not in current_columns
        ]

    for column in legacy_columns:
        schema_editor.execute(
            f"ALTER TABLE {schema_editor.quote_name(table)} "
            f"ALTER COLUMN {schema_editor.quote_name(column)} "
            "DROP NOT NULL"
        )

    print("Legacy columns made optional:", legacy_columns)


class Migration(migrations.Migration):

    dependencies = [
        ("advisory", "0009_make_legacy_reason_optional"),
    ]

    operations = [
        migrations.RunPython(
            make_legacy_columns_optional,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
