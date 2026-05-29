from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0006_delete_project_farmer_address_farmer_city_and_more'),
    ]

    operations = [
        migrations.RenameField(
            model_name='eggproduction',
            old_name='quality',
            new_name='egg_sizes',
        ),
        migrations.AlterField(
            model_name='eggproduction',
            name='egg_sizes',
            field=models.CharField(
                choices=[
                    ('below_pewee', 'Below Pewee'),
                    ('pewee', 'Pewee'),
                    ('small', 'Small'),
                    ('medium', 'Medium'),
                    ('large', 'Large'),
                    ('extra_large', 'Extra Large'),
                    ('jumbo', 'Jumbo'),
                    ('reject', 'Reject'),
                ],
                default='medium',
                max_length=20,
            ),
        ),
    ]
