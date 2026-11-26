from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("advisory", "0008_knowledge_prototype_scope"),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
                DO $$
                BEGIN
                    IF EXISTS (
                        SELECT 1
                        FROM information_schema.columns
                        WHERE table_schema = current_schema()
                          AND table_name = 'advisory_advisoryresult'
                          AND column_name = 'reason'
                    ) THEN
                        ALTER TABLE advisory_advisoryresult
                        ALTER COLUMN reason DROP NOT NULL;
                    END IF;
                END
                $$;
            """,
            reverse_sql=migrations.RunSQL.noop,
        ),
    ]
