# Migration: replace PatientGivenService.reception_id CharField with
# a ForeignKey(PatientReception).
#
# Steps:
#   1. Rename old CharField column to reception_id_old
#   2. Add new FK column (Django default name: reception_id)
#   3. Backfill FK from reception_id_old values
#   4. Drop reception_id_old column

from django.db import migrations, models
import django.db.models.deletion


def backfill_reception_fk(apps, schema_editor):
    """Populate the new reception FK from the old reception_id_old values."""
    PatientGivenService = apps.get_model('his_sync', 'PatientGivenService')
    PatientReception = apps.get_model('his_sync', 'PatientReception')

    # Build lookup: reception_id (CharField) -> PatientReception.pk
    reception_map = {
        r.reception_id: r.pk
        for r in PatientReception.objects.all().only('pk', 'reception_id')
    }

    to_update = []
    for svc in PatientGivenService.objects.all():
        old_rid = svc.reception_id_old
        if old_rid and old_rid in reception_map:
            svc.reception_id = reception_map[old_rid]
            to_update.append(svc)

    if to_update:
        PatientGivenService.objects.bulk_update(to_update, ['reception_id'])


class Migration(migrations.Migration):

    dependencies = [
        ('his_sync', '0003_hismodels_user_fk'),
    ]

    operations = [
        # Step 1: Rename old CharField column out of the way
        migrations.RenameField(
            model_name='patientgivenservice',
            old_name='reception_id',
            new_name='reception_id_old',
        ),
        # Step 2: Add the new FK column (Django creates reception_id in DB)
        migrations.AddField(
            model_name='patientgivenservice',
            name='reception',
            field=models.ForeignKey(
                blank=True,
                db_index=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='given_services',
                to='his_sync.patientreception',
            ),
        ),
        # Step 3: Backfill the FK from old values
        migrations.RunPython(backfill_reception_fk, migrations.RunPython.noop),
        # Step 4: Drop the old CharField column
        migrations.RemoveField(
            model_name='patientgivenservice',
            name='reception_id_old',
        ),
    ]
