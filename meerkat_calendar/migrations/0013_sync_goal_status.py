from django.db import migrations


def sync_goal_status(apps, schema_editor):
    goals = apps.get_model('chronocalendar', 'Goal').objects.using(schema_editor.connection.alias)
    goals.filter(progress=0).exclude(status='not_started').update(status='not_started')
    goals.filter(progress__range=(1, 99)).exclude(status='in_progress').update(status='in_progress')
    goals.filter(progress=100).exclude(status='completed').update(status='completed')


class Migration(migrations.Migration):
    dependencies = [('chronocalendar', '0012_surikatstreak_useractivity')]
    operations = [migrations.RunPython(sync_goal_status, migrations.RunPython.noop)]
