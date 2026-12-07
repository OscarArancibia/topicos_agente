from django.db import migrations


class Migration(migrations.Migration):
    """Retira el campo de Bonita BPM. Ticket es managed=False: no altera la tabla."""

    dependencies = [
        ('tickets', '0001_initial'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='ticket',
            name='case_id_bonita',
        ),
    ]
